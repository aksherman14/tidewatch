"""Invents two weeks of hourly readings for a company that doesn't exist, then hides faults in them.

The readings go to the checks and the agents. The answer key (`truth`) goes only to the evals.
"""
from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

START = datetime(2026, 1, 5, tzinfo=timezone.utc)
DAYS = 14
HOURS = DAYS * 24
DISK_LIMIT = 85.0
COMPANY = "Harborline Freight"  # invented

# cluster: messages per second on a normal weekday, disk used at the start, disk growth per day
CLUSTERS = {
    "heron": (4200, 44.0, 0.5), "pelican": (2600, 52.0, 0.4), "tern": (900, 31.0, 0.3),
    "puffin": (1500, 47.0, 0.6), "gannet": (3100, 38.0, 0.7), "curlew": (600, 55.0, 0.2),
}
# consumer: the cluster it reads from, and its usual backlog in messages
CONSUMERS = {
    "bookings-writer": ("heron", 1200), "price-quotes": ("heron", 800), "customer-email": ("heron", 400),
    "container-tracking": ("pelican", 1500), "gate-events": ("pelican", 600), "crane-schedule": ("tern", 250),
    "berth-planner": ("tern", 300), "invoice-builder": ("puffin", 900), "customs-forms": ("puffin", 500),
    "ship-positions": ("gannet", 2200), "arrival-times": ("gannet", 700), "fuel-usage": ("gannet", 350),
    "audit-log": ("curlew", 450), "search-index": ("curlew", 380),
}


def when(hour: int) -> str:
    return (START + timedelta(hours=hour)).strftime("%Y-%m-%d %H:%M")


def _daily(hour: int) -> float:
    """Busy afternoons, quiet nights, slower weekends."""
    day = 1 + 0.5 * math.sin((hour % 24 - 9) / 24 * 2 * math.pi)
    return day * (0.7 if (hour // 24) % 7 >= 5 else 1.0)


def simulate(seed: int) -> tuple[dict, list[dict]]:
    """Return (readings, truth). The same seed always gives the same two weeks."""
    rng = random.Random(seed)
    truth: list[dict] = []
    quiet = 7 * 24  # the first week has no faults, so the checks can learn what normal is

    def window(low, high):
        length = rng.randint(low, high)
        start = rng.randint(quiet, HOURS - length)
        return start, start + length

    stalls: dict[str, tuple] = {}
    for name in rng.sample(sorted(CONSUMERS), rng.randint(1, 2)):
        a, b = window(5, 14)
        stalls[name] = (a, b, rng.uniform(2.5, 25))
        truth.append({"rule": "lag", "subject": name, "start": a, "end": b, "size": round(stalls[name][2], 1)})
    drops: dict[str, tuple] = {}
    for name in rng.sample(sorted(CLUSTERS), rng.randint(0, 1)):
        a, b = window(4, 10)
        drops[name] = (a, b, rng.uniform(0.05, 0.55))
        truth.append({"rule": "traffic", "subject": name, "start": a, "end": b, "size": round(drops[name][2], 2)})
    silent: dict[str, tuple] = {}
    for name in rng.sample(sorted(set(CLUSTERS) - set(drops)), rng.randint(0, 1)):
        a, b = window(3, 9)
        silent[name] = (a, b)
        truth.append({"rule": "silent", "subject": name, "start": a, "end": b})
    growth: dict[str, tuple] = {}
    for name in rng.sample(sorted(CLUSTERS), rng.randint(0, 1)):
        a = rng.randint(quiet, HOURS - 60)
        _, base, normal = CLUSTERS[name]
        extra = rng.uniform(3, 8)
        growth[name] = (a, extra)
        full = a + (DISK_LIMIT - (base + normal * a / 24)) / (normal + extra) * 24
        truth.append({"rule": "disk", "subject": name, "start": a, "end": HOURS, "full_at": round(full, 1)})

    # Things that look alarming but are not faults.
    blips = {(name, hour + k) for name in rng.sample(sorted(CONSUMERS), 4)
             for hour in [rng.randint(quiet, HOURS - 3)] for k in range(rng.randint(1, 2))}
    sale_cluster, sale_start = rng.choice(sorted(CLUSTERS)), rng.randint(quiet, HOURS - 8)

    readings: dict = {"company": COMPANY, "seed": seed, "hours": HOURS, "traffic": {}, "disk": {}, "lag": {}}
    sales = lambda c, h: 1.8 if c == sale_cluster and sale_start <= h < sale_start + 6 else 1.0
    gone = lambda c, h: c in silent and silent[c][0] <= h < silent[c][1]
    for name, (rate, disk, normal) in CLUSTERS.items():
        traffic, used = [], []
        for h in range(HOURS):
            t = rate * _daily(h) * rng.gauss(1, 0.06) * sales(name, h)
            if name in drops and drops[name][0] <= h < drops[name][1]:
                t *= drops[name][2]
            d = disk + normal * h / 24 + rng.gauss(0, 0.15)
            if name in growth and h > growth[name][0]:
                d += growth[name][1] * (h - growth[name][0]) / 24
            traffic.append(None if gone(name, h) else round(t))
            used.append(None if gone(name, h) else round(min(d, 100), 2))
        readings["traffic"][name], readings["disk"][name] = traffic, used
    for name, (cluster, usual) in CONSUMERS.items():
        out = []
        for h in range(HOURS):
            v = usual * _daily(h) * rng.lognormvariate(0, 0.25) * sales(cluster, h)
            if name in stalls and stalls[name][0] <= h < stalls[name][1]:
                a, _, peak = stalls[name]
                v *= 1 + (peak - 1) * min(1, (h - a + 1) / 3)
            if (name, h) in blips:
                v *= 6
            out.append(None if gone(cluster, h) else round(v))
        readings["lag"][name] = out
    return readings, truth
