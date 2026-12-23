---
name: collector-health
description: How to tell a healthy cluster from a silent one. Use before any other check.
---

# Collector health

1. Run `python -m tidewatch collectors`.
2. Read `hours_old` and `missing_last_week` for each cluster.

| Result | Meaning |
|---|---|
| `hours_old` is 0 | Healthy |
| 1 or 2 | Late. Check again in an hour. |
| 3 or more | Silent. Tell a person. |
| `missing_last_week` above 0 | There was a gap. Name the hours, and don't judge them. |

A missing reading is never zero. No traffic and no readings are different problems.
