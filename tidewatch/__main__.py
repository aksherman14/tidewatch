"""python -m tidewatch <command>. Every command reads. None of them can change anything they watch."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from . import report
from .incidents import check_summary


def main() -> int:
    p = argparse.ArgumentParser(prog="tidewatch")
    p.add_argument("--seed", type=int, default=report.DEMO_SEED, help="which invented fortnight to look at")
    sub = p.add_subparsers(dest="cmd", required=True)
    for c, h in (("collectors", "is every cluster still sending readings?"), ("incidents", "every incident with its evidence"),
                 ("forecast", "days until each disk is full"), ("noise", "how each alert rule behaves")):
        sub.add_parser(c, help=h)
    b = sub.add_parser("backlog", help="one consumer against its normal level"); b.add_argument("consumer")
    c = sub.add_parser("check-summary", help="trace every claim in a summary to its evidence")
    c.add_argument("incident"); c.add_argument("file")
    d = sub.add_parser("dashboard", help="write the dashboard page"); d.add_argument("out", nargs="?", default="docs/demo/index.html")
    a = p.parse_args()
    r = report.load(a.seed)
    if a.cmd == "dashboard":
        from .dashboard import render
        out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(render(r), encoding="utf-8")
        print(out)
        return 0
    if a.cmd == "check-summary":
        inc = next((i for i in r["incidents"] if i["id"] == a.incident), None)
        if not inc:
            print(f"no incident {a.incident}"); return 2
        bad = check_summary(pathlib.Path(a.file).read_text(encoding="utf-8"), inc)
        print("\n".join(bad) or "every claim is traced to evidence")
        return int(bool(bad))
    try:
        out = {"collectors": lambda: report.collectors(r), "incidents": lambda: r["incidents"], "forecast": lambda: report.forecasts(r),
               "noise": lambda: report.noise(r), "backlog": lambda: report.backlog(r, a.consumer)}[a.cmd]()
    except KeyError as e:
        print(e.args[0]); return 2
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
