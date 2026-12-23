"""One read-only view of everything, shared by the command line, the dashboard and the MCP server."""
from __future__ import annotations

from .checks import alerts, forecast, normal_level
from .incidents import incidents
from .sim import CLUSTERS, CONSUMERS, simulate, when

DEMO_SEED = 147


def load(seed: int = DEMO_SEED) -> dict:
    readings, _ = simulate(seed)  # the answer key stays out of the report on purpose
    found = alerts(readings)
    return {"readings": readings, "alerts": found, "incidents": incidents(found, readings["hours"])}


def collectors(r: dict) -> list[dict]:
    hours, out = r["readings"]["hours"], []
    for c in CLUSTERS:
        s = r["readings"]["traffic"][c]
        last = max((h for h in range(hours) if s[h] is not None), default=None)
        out.append({"cluster": c, "last_reading": when(last), "hours_old": hours - 1 - last,
                    "missing_last_week": sum(v is None for v in s[-168:])})
    return out


def forecasts(r: dict) -> list[dict]:
    end = r["readings"]["hours"] - 1
    return [{"cluster": c, **(forecast(r["readings"]["disk"][c], end) or {})} for c in CLUSTERS]


def backlog(r: dict, consumer: str) -> dict:
    """The last 24 hours of one consumer against its normal level, for investigating."""
    if consumer not in CONSUMERS:
        raise KeyError(f"unknown consumer {consumer!r}")
    s, hours = r["readings"]["lag"][consumer], r["readings"]["hours"]
    mine = [a for a in r["alerts"] if a["subject"] == consumer]
    end = min(hours, (mine[-1]["ended"] or hours) + 3) if mine else hours
    return {"consumer": consumer, "cluster": CONSUMERS[consumer][0],
            "hours": [{"time": when(h), "backlog": s[h], "normal": normal_level(s, h) and round(normal_level(s, h))}
                      for h in range(max(0, end - 24), end)]}


def noise(r: dict) -> list[dict]:
    """Alerts per rule, how long they lasted, and how many cleared within three hours of being raised."""
    out, hours = [], r["readings"]["hours"]
    for rule in ("lag", "traffic", "silent", "disk"):
        mine = [a for a in r["alerts"] if a["rule"] == rule]
        out.append({"rule": rule, "alerts": len(mine), "open": sum(a["ended"] is None for a in mine),
                    "cleared_within_3h": sum(a["ended"] is not None and a["ended"] - a["raised"] <= 3 for a in mine),
                    "longest_hours": max(((a["ended"] or hours) - a["started"] for a in mine), default=0)})
    return out
