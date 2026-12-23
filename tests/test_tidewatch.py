import pathlib
import re

import pytest

from evals.run import HELD_OUT, PRACTICE, score
from tidewatch import report
from tidewatch.checks import alerts, forecast, normal_level
from tidewatch.dashboard import render
from tidewatch.incidents import check_summary, incidents
from tidewatch.sim import CLUSTERS, CONSUMERS, simulate

ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def r():
    return report.load()


def flat(value=100, hours=336):
    return {"hours": hours, "traffic": {c: [value] * hours for c in CLUSTERS}, "disk": {c: [50.0] * hours for c in CLUSTERS},
            "lag": {c: [value] * hours for c in CONSUMERS}}


def test_same_seed_same_weeks():
    assert simulate(5) == simulate(5)
    assert simulate(5) != simulate(6)


def test_quiet_readings_raise_nothing():
    assert alerts(flat()) == []


def test_short_spike_is_ignored_but_a_long_one_is_not():
    x = flat()
    x["lag"]["gate-events"][200:202] = [900, 900]
    assert alerts(x) == []
    x["lag"]["gate-events"][200:204] = [900] * 4
    (a,) = alerts(x)
    assert (a["rule"], a["started"], a["raised"], a["ended"], a["times"]) == ("lag", 200, 202, 204, 9.0)


def test_silence_is_an_alert_not_a_zero():
    x = flat()
    for h in range(200, 205):
        x["traffic"]["tern"][h] = x["disk"]["tern"][h] = None
    assert [(a["rule"], a["missing_hours"]) for a in alerts(x)] == [("silent", 5)]


def test_alert_still_open_at_the_end_has_no_end():
    x = flat()
    x["traffic"]["heron"][330:] = [10] * 6
    assert alerts(x)[0]["ended"] is None


def test_forecast():
    f = forecast([50 + h / 24 * 5 for h in range(72)], 71)
    assert f["per_day"] == 5.0 and f["days_left"] == pytest.approx(4.0, abs=0.1)
    assert forecast([50.0] * 72, 71)["days_left"] is None
    assert forecast([None] * 72, 71) is None


def test_normal_level_needs_history():
    assert normal_level([1] * 72, 48) is None
    assert normal_level([1] * 100, 75) == 1


def test_the_answer_key_never_reaches_a_report(r):
    assert "truth" not in r and "truth" not in r["readings"]
    assert not re.search(r"full_at|blips", render(r))


def test_example_summary_passes(r):
    assert check_summary((ROOT / "examples/incident-I1.md").read_text(), r["incidents"][0]) == []


@pytest.mark.parametrize("line, problem", [
    ("- Disk on heron is 91% full. [E1]", "91 is not in"),
    ("- Disk on heron is 85.2% full.", "no evidence cited"),
    ("- Disk on pelican is 85.2% full. [E1]", "pelican is not in"),
    ("- The full disk caused the customer-email backlog. [E1] [E5]", "states a cause"),
    ("- Disk on heron is 85.2% full. [E99]", "E99 is not in the evidence"),
    ("- Not known: whether 400 orders were lost.", "a number on"),
])
def test_bad_summaries_are_caught(r, line, problem):
    good = (ROOT / "examples/incident-I1.md").read_text()
    assert any(problem in p for p in check_summary(good + line + "\n", r["incidents"][0]))


def test_leaving_out_an_alert_is_caught(r):
    assert "summary leaves out customer-email" in check_summary("- Disk on heron is 85.2% full. [E1]", r["incidents"][0])


def test_alerts_on_one_cluster_group_together():
    x = flat()
    x["traffic"]["tern"][200:205] = [10] * 5
    x["lag"]["berth-planner"][207:212] = [900] * 5
    x["lag"]["audit-log"][207:212] = [900] * 5
    g = incidents(alerts(x), x["hours"])
    assert sorted((i["cluster"], len(i["alerts"])) for i in g) == [("curlew", 1), ("tern", 2)]


def test_accuracy_does_not_slip():
    assert not set(PRACTICE) & set(HELD_OUT)
    s = score(PRACTICE)
    assert s["found"] / s["faults"] >= 0.93 and s["false"] <= 2


def test_page_makes_no_requests(r):
    assert not re.search(r"""(?:src|href)=|https?://|fetch\(""", render(r))


def test_committed_page_is_current(r):
    assert (ROOT / "docs/demo/index.html").read_text(encoding="utf-8") == render(r)


def test_mcp_tools_are_read_only():
    pytest.importorskip("mcp.server")
    import asyncio
    from tidewatch.mcp_server import check_summary as tool, server
    tools = asyncio.run(server.list_tools())
    assert len(tools) == 5 and all(t.annotations.read_only_hint for t in tools)
    assert tool("I9", "x") == ["no incident I9"]
