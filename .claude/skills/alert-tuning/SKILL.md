---
name: alert-tuning
description: How to change an alert rule without fooling yourself. Use for noisy or missed alerts.
---

# Alert tuning

1. Run `python -m tidewatch noise` to see how each rule behaves.
2. Run `python -m evals.run --tune` to compare thresholds on the practice weeks.
3. Choose one change. Write down what you expect it to do first.
4. Run `python -m evals.run` once on the held-out weeks and report the result, good or bad.
5. Send the proposal to the owner:

```
Rule, old value, new value
Found: before and after
False alarms: before and after
What gets worse
```

Don't try again on the held-out weeks because you didn't like the number. That turns them into practice weeks.
