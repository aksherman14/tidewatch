"""The checks. Plain arithmetic, no AI: the same readings always give the same alerts."""
from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from .sim import CLUSTERS, CONSUMERS, DISK_LIMIT


@dataclass(frozen=True)
class Rules:
    lag_times: float = 3.0      # backlog this many times its normal level for that hour
    lag_hours: int = 3          # for this many hours in a row
    traffic_share: float = 0.5  # traffic under this share of normal
    traffic_hours: int = 3
    silent_hours: int = 3       # no readings at all
    disk_days: float = 5.0      # days left before a disk reaches the limit


def normal_level(series: list, hour: int) -> float | None:
    """Median of the same hour on earlier days, up to a week back. None until there are three."""
    past = [series[h] for h in range(hour - 24, max(-1, hour - 24 * 8), -24) if h >= 0 and series[h] is not None]
    return median(past) if len(past) >= 3 else None


def forecast(disk: list, hour: int, window: int = 48) -> dict | None:
    """Straight-line fit over the last `window` hours. Days left is None when the disk isn't filling."""
    pts = [(h, disk[h]) for h in range(max(0, hour - window + 1), hour + 1) if disk[h] is not None]
    if len(pts) < 24:
        return None
    mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    slope = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
    now = my + slope * (hour - mx)
    left = (DISK_LIMIT - now) / (slope * 24) if slope * 24 > 0.05 else None
    return {"used": round(now, 1), "per_day": round(slope * 24, 2),
            "days_left": None if left is None else round(max(0.0, left), 1)}


def _runs(flags: list[bool], need: int):
    """Start and end of every run of at least `need` true hours. The end is None while it is still going."""
    start = None
    for h, on in enumerate([*flags, False]):
        if on and start is None:
            start = h
        elif not on and start is not None:
            if h - start >= need:
                yield start, (None if h == len(flags) else h)
            start = None


def alerts(readings: dict, rules: Rules = Rules()) -> list[dict]:
    """`started` is when the problem began. `raised` is the hour the rule had enough evidence to speak."""
    hours, found = readings["hours"], []

    def add(rule, subject, cluster, start, end, need, **facts):
        found.append({"rule": rule, "subject": subject, "cluster": cluster, "started": start,
                      "raised": start + need - 1, "ended": end, **facts})

    for name, (cluster, _) in CONSUMERS.items():
        s = readings["lag"][name]
        norm = [normal_level(s, h) for h in range(hours)]
        over = [s[h] is not None and norm[h] is not None and s[h] > rules.lag_times * norm[h] for h in range(hours)]
        for a, b in _runs(over, rules.lag_hours):
            top = max(range(a, b or hours), key=lambda h: s[h])
            add("lag", name, cluster, a, b, rules.lag_hours, peak=s[top], normal=round(norm[top]),
                times=round(s[top] / norm[top], 1), peak_hour=top)
    for name in CLUSTERS:
        s = readings["traffic"][name]
        norm = [normal_level(s, h) for h in range(hours)]
        low = [s[h] is not None and norm[h] is not None and s[h] < rules.traffic_share * norm[h] for h in range(hours)]
        for a, b in _runs(low, rules.traffic_hours):
            bottom = min(range(a, b or hours), key=lambda h: s[h])
            add("traffic", name, name, a, b, rules.traffic_hours, lowest=s[bottom], normal=round(norm[bottom]),
                percent=round(100 * s[bottom] / norm[bottom]))
        for a, b in _runs([v is None for v in s], rules.silent_hours):
            add("silent", name, name, a, b, rules.silent_hours, missing_hours=(b or hours) - a)
        fits = [forecast(readings["disk"][name], h) if h >= 47 else None for h in range(hours)]
        soon = [bool(f and f["days_left"] is not None and f["days_left"] < rules.disk_days) for f in fits]
        for a, b in _runs(soon, 6):
            last = fits[(b or hours) - 1]
            add("disk", name, name, a, b, 6, used=last["used"], per_day=last["per_day"], days_left=last["days_left"])
    found.sort(key=lambda x: (x["raised"], x["subject"]))
    for i, x in enumerate(found, 1):
        x["id"] = f"A{i}"
    return found
