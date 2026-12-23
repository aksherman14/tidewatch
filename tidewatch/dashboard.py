"""Builds the dashboard: one self-contained page with no network requests."""
from __future__ import annotations

import json
import pathlib

from . import report
from .checks import normal_level
from .incidents import fact
from .sim import CLUSTERS, CONSUMERS, DISK_LIMIT, when

RULE = {"lag": "Backlog", "traffic": "Low traffic", "silent": "No readings", "disk": "Disk filling"}


def _series(r: dict, a: dict) -> dict:
    hours, end = r["readings"]["hours"], a["ended"] or r["readings"]["hours"]
    lo, hi = max(0, a["started"] - 36), min(hours, end + 24)
    kind = {"lag": "lag", "disk": "disk"}.get(a["rule"], "traffic")
    s = r["readings"][kind][a["subject"]]
    normal = [None] * (hi - lo) if kind == "disk" else [normal_level(s, h) for h in range(lo, hi)]
    return {"from": lo, "v": s[lo:hi], "n": [None if x is None else round(x) for x in normal], "a": a["started"] - lo, "b": end - lo,
            "unit": {"lag": "messages waiting", "disk": "% full", "traffic": "messages a second"}[kind],
            "limit": DISK_LIMIT if kind == "disk" else None}


def _lane(r: dict, c: str) -> list:
    """The worst backlog on the cluster each hour, as a multiple of normal. -1 means no readings."""
    lags = [r["readings"]["lag"][n] for n, (cl, _) in CONSUMERS.items() if cl == c]
    out = []
    for h in range(r["readings"]["hours"]):
        if r["readings"]["traffic"][c][h] is None:
            out.append(-1)
            continue
        x = [s[h] / n for s in lags if s[h] is not None and (n := normal_level(s, h))]
        out.append(round(max(x), 1) if x else 0)
    return out


def data(r: dict) -> dict:
    hours = r["readings"]["hours"]
    summaries = pathlib.Path(__file__).resolve().parents[1] / "examples"
    inc = []
    for i in r["incidents"]:
        f = summaries / f"incident-{i['id']}.md"
        inc.append({**{k: i[k] for k in ("id", "cluster", "started", "ended", "open", "evidence")},
                    "summary": f.read_text(encoding="utf-8") if f.exists() and r["readings"]["seed"] == report.DEMO_SEED else None,
                    "alerts": [{"id": a["id"], "rule": a["rule"], "label": RULE[a["rule"]], "subject": a["subject"], "started": a["started"],
                                "ended": a["ended"], "fact": fact(a), "chart": _series(r, a)} for a in i["alerts"]]})
    return {"company": r["readings"]["company"], "hours": hours, "times": [when(h) for h in range(hours)],
            "clusters": [{"name": c, "lane": _lane(r, c)} for c in CLUSTERS], "incidents": inc,
            "forecast": report.forecasts(r), "limit": DISK_LIMIT}


def render(r: dict) -> str:
    page = pathlib.Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    return page.replace("/*DATA*/null", json.dumps(data(r), separators=(",", ":")).replace("</", "<\\/"))
