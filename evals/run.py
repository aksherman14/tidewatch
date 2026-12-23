"""Scores the checks against the hidden answer key.

    python -m evals.run            # held-out weeks: the numbers in the README
    python -m evals.run --tune     # compare thresholds on the practice weeks
"""
from __future__ import annotations

import argparse
import json
import pathlib
from statistics import median

from tidewatch.checks import Rules, alerts
from tidewatch.sim import simulate

PRACTICE = range(1, 101)      # used to choose thresholds
HELD_OUT = range(1001, 1201)  # never used to choose anything
RULES = ("lag", "traffic", "silent", "disk")


def score(seeds, rules: Rules = Rules()) -> dict:
    out = {r: {"faults": 0, "found": 0, "false": 0, "delay": []} for r in RULES}
    days_off, missed = [], []
    for seed in seeds:
        readings, truth = simulate(seed)
        found = alerts(readings, rules)
        used = set()
        for f in truth:
            out[f["rule"]]["faults"] += 1
            hit = next((a for a in found if a["rule"] == f["rule"] and a["subject"] == f["subject"]
                        and a["raised"] >= f["start"] and a["started"] < f["end"]), None)
            if not hit:
                missed.append({"seed": seed, **f})
                continue
            used |= {a["id"] for a in found if a["rule"] == f["rule"] and a["subject"] == f["subject"]
                     and a["raised"] >= f["start"] and a["started"] < f["end"]}
            out[f["rule"]]["found"] += 1
            out[f["rule"]]["delay"].append(hit["raised"] - f["start"])
            if f["rule"] == "disk" and hit["ended"] is None and hit["days_left"] is not None:
                real = (f["full_at"] - (readings["hours"] - 1)) / 24
                if real > 0:
                    days_off.append(abs(hit["days_left"] - real))
        for a in found:
            if a["id"] not in used:
                out[a["rule"]]["false"] += 1
    for r in out.values():
        r["delay"] = median(r["delay"]) if r["delay"] else None
    return {"weeks": len(seeds), "rules": out, "found": sum(r["found"] for r in out.values()),
            "faults": sum(r["faults"] for r in out.values()), "false": sum(r["false"] for r in out.values()),
            "forecast_days_off": round(median(days_off), 2) if days_off else None, "missed": missed}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--tune", action="store_true")
    p.add_argument("--write", action="store_true", help="save the held-out result to evals/results.json")
    a = p.parse_args()
    if a.tune:
        print("lag: times normal, hours | found | false alarms   (practice weeks only)")
        for times in (2.0, 2.5, 3.0, 4.0):
            for hours in (2, 3, 4):
                r = score(PRACTICE, Rules(lag_times=times, lag_hours=hours))["rules"]["lag"]
                print(f"{times:>4} {hours} | {r['found']}/{r['faults']} | {r['false']}")
        return
    r = score(HELD_OUT)
    for k, v in r["rules"].items():
        print(f"{k:8} found {v['found']}/{v['faults']}  false alarms {v['false']}  median delay {v['delay']} h")
    print(f"total    found {r['found']}/{r['faults']}  false alarms {r['false']} in {r['weeks']} runs"
          f"  forecast off by {r['forecast_days_off']} days (median)")
    if a.write:
        r["missed"] = len(r["missed"])
        pathlib.Path(__file__).with_name("results.json").write_text(json.dumps(r, indent=1) + "\n")


if __name__ == "__main__":
    main()
