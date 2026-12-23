---
name: incident-summary
description: Rules for a summary where every claim can be traced. Use when writing or checking one.
---

# Incident summary

1. Get the evidence: `python -m tidewatch incidents`.
2. Write `examples/incident-<ID>.md`. One claim a line, most serious first:

```
- Disk on heron is 85.2% full, past the 85% limit. [E1]
- Not known: why the disk started growing faster.
```

3. Check it: `python -m tidewatch check-summary <ID> <file>`

The checker returns the summary when:

- a line cites no evidence, or evidence that doesn't exist
- a number or name isn't in the evidence that the line cites
- a cause is stated as fact
- an alert is left out

A clean result means that the facts can be traced. It doesn't mean that the summary is good, so `evidence-checker` still reads it.
