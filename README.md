![Tidewatch](.github/assets/banner.webp)

# Tidewatch

[![tests](https://github.com/aksherman14/tidewatch/actions/workflows/tests.yml/badge.svg)](https://github.com/aksherman14/tidewatch/actions/workflows/tests.yml) ![Agents](https://img.shields.io/badge/AI%20agents-7-1F6A92) ![Skills](https://img.shields.io/badge/skills-6-1F6A92) ![MCP](https://img.shields.io/badge/MCP-read--only-1F6A92) ![Data](https://img.shields.io/badge/data-invented-50656F)

A monitor for event streams, run by a team of AI agents. It spots trouble, explains it with evidence and leaves the decision to a person.

## At a glance

| | |
|---|---|
| **The problem** | Monitoring tools show hundreds of numbers. The person on duty needs to know what matters, and whether to believe it. |
| **What this does** | Checks six clusters and 14 consumers, forecasts disk space, groups alerts into incidents and writes them up. |
| **The team** | 7 agents that use 6 shared skills |
| **What keeps it safe** | Nothing here can change a cluster. Code rejects any summary with a claim it can't trace. |
| **Who decides** | A person. Agents report and propose. |
| **Proof** | Found 570 of 590 hidden faults with no false alarms, on [simulated weeks it had never seen](#does-it-work) |

> [!NOTE]
> The company, clusters and readings are all invented. A simulator creates them, so anyone can run this project with no accounts or keys.

## The dashboard

![The dashboard: Heron needs a person now, two weeks on six clusters, and one incident with charts, an agent summary and numbered evidence](.github/assets/dashboard.webp)

It is one self-contained page: [`docs/demo/index.html`](docs/demo/index.html). Download it and open it in a browser.

## The AI agents

![Seven agents in four groups: lead, watch, write and check, and improve](.github/assets/agents.webp)

| Agent | Role | Rule it can't break | Skill |
|---|---|---|---|
| [Shift lead](.claude/agents/shift-lead.md) | Runs the whole morning review and decides who looks at what. | Never report an incident that `evidence-checker` hasn't passed. | [Morning review](.claude/skills/morning-review/SKILL.md) |
| [Collector checker](.claude/agents/collector-checker.md) | Checks that every cluster is still sending readings. | Never fill a gap with a guess or an average. | [Collector health](.claude/skills/collector-health/SKILL.md) |
| [Capacity forecaster](.claude/agents/capacity-forecaster.md) | Works out how many days each disk has left. | Never promise a date. A forecast assumes that growth stays the same. | [Capacity forecast](.claude/skills/capacity-forecast/SKILL.md) |
| [Lag investigator](.claude/agents/lag-investigator.md) | Studies a consumer that has fallen behind. | Never call two things cause and effect because they happened together. | [Investigate lag](.claude/skills/investigate-lag/SKILL.md) |
| [Incident summarizer](.claude/agents/incident-summarizer.md) | Writes a short summary of an incident from its numbered evidence. | Never state a cause as fact. Use a line that starts with "Possible cause:" or "Not known:". | [Incident summary](.claude/skills/incident-summary/SKILL.md) |
| [Evidence checker](.claude/agents/evidence-checker.md) | Tries to prove an incident summary wrong before anyone reads it. | Never fix the summary yourself. Return it with the reason. | [Incident summary](.claude/skills/incident-summary/SKILL.md) |
| [Alert reviewer](.claude/agents/alert-reviewer.md) | Measures whether the alert rules are too noisy or too quiet, and proposes changes. | Never choose a threshold by looking at the held-out weeks. | [Alert tuning](.claude/skills/alert-tuning/SKILL.md) |

## The skills

An agent is a role. A skill is a procedure, written once and shared, so that two agents doing the same job do it the same way.

| Skill | What it teaches | Used by |
|---|---|---|
| [Morning review](.claude/skills/morning-review/SKILL.md) | The order of a full review, from collectors to the shift report. | Shift lead |
| [Collector health](.claude/skills/collector-health/SKILL.md) | How to tell a healthy cluster from a silent one. | Collector checker |
| [Capacity forecast](.claude/skills/capacity-forecast/SKILL.md) | How to read and explain the disk forecast. | Capacity forecaster |
| [Investigate lag](.claude/skills/investigate-lag/SKILL.md) | Steps for finding out what a backlog did and what happened around it. | Lag investigator |
| [Incident summary](.claude/skills/incident-summary/SKILL.md) | Rules for a summary where every claim can be traced. | Incident summarizer, Evidence checker |
| [Alert tuning](.claude/skills/alert-tuning/SKILL.md) | How to change an alert rule without fooling yourself. | Alert reviewer |

## The production run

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

[Every step, gate and failure in detail](docs/workflow.md)

## Where AI fits, and where it doesn't

| Done by code | Done by agents |
|---|---|
| Deciding what counts as an alert | Deciding what to look at next |
| Forecasting disk space | Explaining what the forecast means |
| Tracing every number in a summary | Judging whether the summary is misleading |
| Measuring accuracy | Proposing a better rule |

## Does it work?

The simulator hides faults in each run and keeps the answer key away from the checks and the agents. Thresholds were chosen on 100 practice runs. These results come from 200 other runs of two weeks each:

| Fault | Found | False alarms | Typical delay |
|---|---|---|---|
| Consumer falls behind | 300 of 304 | 0 | 2 hours |
| Traffic drops | 82 of 86 | 0 | 2 hours |
| Cluster goes silent | 106 of 106 | 0 | 2 hours |
| Disk starts filling | 82 of 94 | 0 | 44 hours |
| **Total** | **570 of 590** | **0** | |

- **Disk alerts are late on purpose.** They wait until less than five days of space is left.
- **Simulated data is easier than real data.** It has tidy daily patterns and only four kinds of fault, so expect lower scores and some false alarms on a real system.
- **This scores the checks, not the writing.** The agents' summaries have a code check, but their quality hasn't been measured yet.

## Run it

Python 3.12 or later. The core needs no packages.

```bash
python -m tidewatch collectors             # is every cluster still sending?
python -m tidewatch incidents              # incidents with numbered evidence
python -m tidewatch forecast               # days until each disk reaches 85%
python -m tidewatch backlog customer-email # one consumer, hour by hour
python -m tidewatch check-summary I1 examples/incident-I1.md
python -m tidewatch dashboard              # rebuild the page
python -m evals.run                        # the table above, in a few seconds
```

Add `--seed 91` before the command for a different fortnight. To run the team, open the repo in Claude Code and say *"Use shift-lead to review the clusters."*

**Ask Claude directly (MCP):** five read-only tools.

```bash
pip install -r requirements-mcp.txt
claude mcp add tidewatch -- python -m tidewatch.mcp_server
```

## What's in this repo

| Path | What it holds |
|---|---|
| [`.claude/agents/`](.claude/agents) | The seven agents |
| [`.claude/skills/`](.claude/skills) | The six skills |
| [`tidewatch/sim.py`](tidewatch/sim.py) | The invented company, its readings and its hidden faults |
| [`tidewatch/checks.py`](tidewatch/checks.py) | Alert rules and the disk forecast |
| [`tidewatch/incidents.py`](tidewatch/incidents.py) | Grouping, evidence and the summary checker |
| [`tidewatch/mcp_server.py`](tidewatch/mcp_server.py) | The read-only tools for Claude |
| [`evals/`](evals) | The accuracy test |
| [`examples/`](examples) | A summary written by Claude that passes the checker |
