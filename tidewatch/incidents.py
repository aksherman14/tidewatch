"""Groups alerts into incidents, prepares numbered evidence, and checks what an agent writes about it."""
from __future__ import annotations

import re

from .sim import CLUSTERS, CONSUMERS, when

GAP = 6  # hours between two alerts on one cluster before they count as separate incidents


def incidents(alert_list: list[dict], hours: int) -> list[dict]:
    groups: list[dict] = []
    for a in sorted(alert_list, key=lambda x: x["started"]):
        end = hours if a["ended"] is None else a["ended"]
        g = next((g for g in groups if g["cluster"] == a["cluster"] and a["started"] <= g["_end"] + GAP), None)
        if g is None:
            g = {"cluster": a["cluster"], "started": a["started"], "_end": end, "alerts": []}
            groups.append(g)
        g["alerts"].append(a)
        g["_end"] = max(g["_end"], end)
    for i, g in enumerate(groups, 1):
        g["id"] = f"I{i}"
        g["open"] = any(a["ended"] is None for a in g["alerts"])
        g["ended"] = None if g["open"] else g.pop("_end")
        g.pop("_end", None)
        g["evidence"] = evidence(g)
    return groups


def fact(a: dict) -> str:
    s = a["subject"]
    return {
        "lag": lambda: f"{s} backlog peaked at {a['peak']:,} messages at {when(a['peak_hour'])}, "
                       f"{a['times']} times its normal {a['normal']:,}.",
        "traffic": lambda: f"Traffic on {s} fell to {a['lowest']:,} messages a second, {a['percent']}% of its normal {a['normal']:,}.",
        "silent": lambda: f"No readings arrived from {s} for {a['missing_hours']} hours.",
        "disk": lambda: f"Disk on {s} is {a['used']}% full and growing {a['per_day']} points a day. "
                        + (f"At that rate it reaches the 85% limit in {a['days_left']} days." if a["days_left"]
                           else "It is past the 85% limit."),
    }[a["rule"]]()


def evidence(g: dict) -> list[dict]:
    rows = []
    for a in g["alerts"]:
        rows.append(fact(a))
        rows.append(f"The {a['subject']} {a['rule']} alert started {when(a['started'])} and "
                    + ("is still open." if a["ended"] is None else f"ended {when(a['ended'])}."))
    return [{"id": f"E{i}", "text": t} for i, t in enumerate(rows, 1)]


CAUSE = re.compile(r"\b(because|caused|causing|due to|root cause|resulted from|led to|triggered by)\b", re.I)
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in NUMBER.findall(text)}


def check_summary(text: str, incident: dict) -> list[str]:
    """Problems in a written summary. An empty list means every claim can be traced.

    Each line that isn't a heading must cite evidence, and every number and name in it must be in what it cites.
    A cause may only be offered on a line that starts with "Possible cause:".
    """
    facts = {e["id"]: e["text"] for e in incident["evidence"]}
    names = set(CLUSTERS) | set(CONSUMERS)
    problems, cited_any = [], set()
    for n, line in enumerate(text.splitlines(), 1):
        body = line.strip().lstrip("-* ").strip()
        if not body or body.startswith("#"):
            continue
        cited = re.findall(r"\[(E\d+)\]", body)
        cited_any.update(cited)
        for c in cited:
            if c not in facts:
                problems.append(f"line {n}: {c} is not in the evidence")
        plain = re.sub(r"\[E\d+\]", "", body)
        guess = plain.lower().startswith("possible cause:")
        if plain.lower().startswith("not known:"):
            if _numbers(plain):
                problems.append(f"line {n}: a number on a 'Not known' line")
            continue
        if not cited:
            problems.append(f"line {n}: no evidence cited")
            continue
        source = " ".join(facts.get(c, "") for c in cited)
        for x in sorted(_numbers(plain) - _numbers(source)):
            problems.append(f"line {n}: {x} is not in the cited evidence")
        for x in sorted(w for w in names if re.search(rf"(?<![\w-]){re.escape(w)}(?![\w-])", plain) and w not in source):
            problems.append(f"line {n}: {x} is not in the cited evidence")
        if CAUSE.search(plain) and not guess:
            problems.append(f"line {n}: states a cause as fact")
    missing = [a["subject"] for a in incident["alerts"] if a["subject"] not in text]
    problems += [f"summary leaves out {m}" for m in dict.fromkeys(missing)]
    if not cited_any and not problems:
        problems.append("summary is empty")
    return problems
