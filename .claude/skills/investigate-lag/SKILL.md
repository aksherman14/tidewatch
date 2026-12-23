---
name: investigate-lag
description: Steps for finding out what a backlog did and what happened around it. Use for backlog alerts.
---

# Investigate lag

1. Run `python -m tidewatch backlog <consumer>` for the hours around the alert.
2. Write down four times: last normal hour, alert start, peak, back to normal.
3. Run the same command for the other consumers on that cluster.

| Pattern | Look next at |
|---|---|
| One consumer behind | That consumer: its last release, errors and restarts |
| Every consumer on the cluster behind | The cluster itself, or a jump in traffic |
| Backlog up while traffic is normal | Slower processing |
| Under three hours | Usually a brief spike. No alert is raised. |

4. These are places to look, not answers. Report them as next checks.
