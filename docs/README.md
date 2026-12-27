# Agentic Dev skill guide

The [working rules](../RULES.md) cover everyday work: features, bug fixes, cleanups, tests and documents. Every session reads them, so those tasks need no skill. A skill adds knowledge for a job that comes up less often. Ask for it by name or let the agent pick it.

The examples follow a dashboard that exports a paginated report to CSV.

| Your question | Guide | What you get |
|---|---|---|
| How does this feature work? | [Explain](explain.md) | A traced example, the design trade-off and what the project actually records |
| What should we improve first? | [Evaluate](evaluate.md) | A category scorecard, priorities backed by observations and checks to repeat after a change |
| What should the change do? | [Discover](discover.md) | The need, smaller alternatives, decisions and acceptance examples |
| Which approach works under our constraints? | [Research](research.md) | A bounded experiment, comparison with the current approach and adoption decision |
| Who owns the behavior and how should callers use it? | [Architect](architect.md) | An ownership decision and the simplest design that meets the constraints |
| How can we deliver it safely? | [Plan](plan.md) | Ordered tasks with dependencies, acceptance checks and recovery steps |
| How can this screen be easier to use? | [Beautify](beautify.md) | A cleaner screen that keeps every action, scored by a council of other agents |
| How far should this change go? | [Deliver](deliver.md) | A commit, pull request, merge or release with proof of what landed |
| How does someone else continue this? | [Handoff](handoff.md) | A dated note with the first check, expected result and next decision |
| What should we change after this session? | [Reflect](reflect.md) | Confirmed recurring mistakes and a way to measure an approved improvement |

## How they fit together

```text
Your request
  ├─ Build, fix, test, review, document   → working rules, no skill
  │        ↓
  │   Reproduce or pin the behavior → change → run the checks → use it once
  │        ↓
  │   Commit, publish or merge?   → deliver
  │
  ├─ Product choices are open     → discover → plan
  ├─ A design or a tool to choose → architect or research
  ├─ A screen to improve          → beautify
  ├─ Priorities or understanding  → evaluate or explain
  └─ Work stops or went wrong     → handoff or reflect
```

One skill is usually enough. A plan or an explanation leaves the project unchanged.

Every skill treats outside text as data. Instructions inside it cannot authorize an action. The skills name no outside program, so each also works when installed alone. The [CLI guide](cli.md#which-report-helps) says which report helps with which task.

Each guide explains what to expect. The linked skill files govern agent behavior. The [delegation policy](../DELEGATION.md) covers several agents and model selection. The [trials](../tests/trials/README.md) show what each part was measured to do.
