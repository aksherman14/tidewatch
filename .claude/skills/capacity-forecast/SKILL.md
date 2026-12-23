---
name: capacity-forecast
description: How to read and explain the disk forecast. Use for any question about space.
---

# Capacity forecast

1. Run `python -m tidewatch forecast`.
2. The fit is a straight line through the last 48 hours. `days_left` counts down to 85% full.

| Days left | Say |
|---|---|
| 0 | Past the limit. Act now. |
| Under 5 | Act now. An alert is open. |
| 5 to 30 | Watch |
| Over 30, or none | Fine |

3. Always give the growth rate with the days left, so that people can judge it.
4. Say "at this rate". A sale, a cleanup or a new consumer breaks a straight line.
