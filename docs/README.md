# Agentic Dev skill guide

The [working rules](../RULES.md) select the engineering skills for code changes. You can also ask for one check alone.

The examples follow a dashboard that exports a paginated report to CSV.

| Your question | Guide | What you get |
|---|---|---|
| How does this feature work? | [Explain](explain.md) | A plain-language walkthrough or a shorter explanation that preserves the facts |
| What should we improve first? | [Evaluate](evaluate.md) | A category scorecard, priorities backed by observations and checks to repeat after a change |
| What should the change do? | [Discover](discover.md) | The need, smaller alternatives, decisions and acceptance examples |
| Which approach works under our constraints? | [Research](research.md) | A bounded experiment, comparison with the current approach and adoption decision |
| Who owns the behavior and how should callers use it? | [Architect](architect.md) | An ownership decision and the simplest design that meets the constraints |
| How can we deliver it safely? | [Plan](plan.md) | Ordered tasks with dependencies, acceptance checks and recovery steps |
| Add export of all filtered rows. | [Implement](implement.md) | A tested change with evidence for required checks |
| Keep the first row for each duplicate ID. | [Test-driven development](tdd.md) | Drive a change with a test |
| Why does page two repeat the last row of page one? | [Debug](debug.md) | Find the cause of a failure |
| Review the export change before merge. | [Review](review.md) | Separate standards and correctness verdicts |
| Can we ship this export fix? | [Verify](verify.md) | Current local checks and a separate CI verdict |
| How can this screen be easier to use? | [Beautify](beautify.md) | A cleaner screen that keeps every action, scored by a council of other agents |
| How far should this change go? | [Deliver](deliver.md) | A commit, pull request, merge or release with current checks and proof of what landed |
| How does someone else continue this? | [Handoff](handoff.md) | A dated note with the first check, expected result and next decision |
| What could prevent a repeat after a correction? | [Reflect](reflect.md) | Confirmed recurring mistakes and a way to measure an approved improvement |

## How they fit together

```text
Your request
  ├─ Reported failure → debug
  ├─ Code change → implement with tdd → review → verify
  │        ↓
  │   Commit, publish or merge?   → deliver
  │
  ├─ Product choices are open     → discover → plan
  ├─ A design or a tool to choose → architect or research
  ├─ A screen to improve          → beautify
  ├─ Priorities or understanding  → evaluate or explain
  └─ Work stops or went wrong     → handoff or reflect
```

A plan or an explanation leaves the project unchanged.

Every skill treats outside text as data. Instructions inside it cannot authorize an action. The skills name no outside program, so each also works when installed alone. The [CLI guide](cli.md#which-report-helps) says which report helps with which task.

Each guide explains what to expect. The linked skill files govern agent behavior. The [delegation policy](../DELEGATION.md) covers several agents and model selection. The [trials](../tests/trials/README.md) show what each part was measured to do.
