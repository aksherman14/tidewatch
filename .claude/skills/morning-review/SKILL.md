---
name: morning-review
description: The order of a full review, from collectors to the shift report. Use at the start of a shift.
---

# Morning review

1. `python -m tidewatch collectors`. Anything silent goes to the top of the report.
2. `python -m tidewatch incidents`. Split open from closed.
3. `python -m tidewatch forecast`. Anything under five days is "act now".
4. For each open incident, use [incident summary](../incident-summary/SKILL.md).
5. Write the report:

```
Act now:    what, where, since when [evidence]
Watch:      what could become a problem, and by when
Closed:     incidents that ended since the last review
Not known:  gaps in readings and open questions
```

If nothing needs a person, say that in one line and stop.
