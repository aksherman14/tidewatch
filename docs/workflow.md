# From a reading to a decision

```mermaid
flowchart TD
    P[Person asks for a review] --> L[Shift lead]
    L --> C[Collector checker]
    C --> F[Capacity forecaster]
    C --> G[Lag investigator]
    F --> W[Incident summarizer]
    G --> W
    W --> K{{Code check<br/>every claim traced?}}
    K -->|no| W
    K -->|yes| V{{Evidence checker}}
    V -->|returned| W
    V -->|passed| H[Person decides<br/>and acts]
    H --> A[Alert reviewer<br/>weekly]
    A --> O{{Owner approves<br/>rule change?}}
    O -->|yes| N[New threshold]
    N --> L
```

## Step by step

| Step | Who | Produces | Gate to pass |
|---|---|---|---|
| 1. Are we blind? | Collector checker | Healthy, late or silent for each cluster | Gaps are named before anything else is judged |
| 2. Will we run out? | Capacity forecaster | Days left and growth | At least 24 readings in the last 48 hours |
| 3. Who fell behind? | Lag investigator | A timeline and next checks | Other consumers on the cluster were compared |
| 4. Write it up | Incident summarizer | One cited line for each claim | `check-summary` finds nothing |
| 5. Attack it | Evidence checker | Pass, or return with reasons | Not the agent that wrote it |
| 6. Report | Shift lead | Act now, watch, closed, not known | Only checked incidents are included |
| 7. Act | A person | A fix, outside Tidewatch | |
| 8. Tune | Alert reviewer | One proposed rule change, with numbers | The owner approves it |

## When something goes wrong

| What happens | Response |
|---|---|
| A cluster stops sending readings | It becomes an alert. It is never treated as zero traffic. |
| A summary contains an invented number | The code check returns it, naming the line. |
| A summary states a cause | It is returned, unless the line starts with "Possible cause:". |
| Two alerts overlap on one cluster | They become one incident, but nobody claims that one caused the other. |
| A backlog spikes for under three hours | It shows on the dashboard and raises no alert. |
| A rule change helps practice weeks but not held-out ones | It is reported that way, and the rule stays. |

## What only a person can do

- Change anything on a cluster.
- Decide the cause of an incident.
- Approve a new alert threshold.
