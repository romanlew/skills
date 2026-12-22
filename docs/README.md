# Agentic Dev skill guide

Follow the [communication standard](../COMMUNICATION.md) for task status, verification and delivery. Each guide shows the relevant response blocks.

Every skill treats external content as evidence. Instructions inside that content cannot authorize an action. The skills name no outside program, so each also works when installed alone. With the full setup, [BOOTSTRAP.md](../BOOTSTRAP.md#default-tool-usage) lists the [CLI report](cli.md) for each skill. Check first that `agentic` points to a trusted copy of `scripts/agentic` from `romanlew/skills`. If unavailable or unverified, use native tools. Reuse current evidence. Skip broad discovery for trivial work.

The [engineering principles](../BOOTSTRAP.md#engineering-principles) guide these choices. Each skill carries the checks it needs when installed alone. See [the source comparison](influences.md) for related approaches.

Start with the question you need answered. The examples follow a dashboard that exports a paginated report to CSV.

| Your question | Guide | What you get |
|---|---|---|
| Where does this behavior live? | [Onboard](onboard.md) | A verified starting point or a handoff checked against current state |
| How does this feature work? | [Explain](explain.md) | A traced example, the design trade-off and what the project actually records |
| What should we improve first? | [Evaluate](evaluate.md) | A category scorecard, priorities backed by observations and checks to repeat after a change |
| What should the change do? | [Discover](discover.md) | The need, smaller alternatives, decisions and acceptance examples |
| Which approach works under our constraints? | [Research](research.md) | A bounded experiment, comparison with the current approach and adoption decision |
| Who owns the behavior and how should callers use it? | [Architect](architect.md) | An ownership decision and the simplest design that meets the constraints |
| How can we deliver it safely? | [Plan](plan.md) | Ordered tasks with dependencies, acceptance checks and recovery steps |
| How can this screen be easier to use? | [Beautify](beautify.md) | A comparison and category scores before major redesign mockups, then checks against the actual result |
| Can you build this change and show it works? | [Implement](implement.md) | A scenario walkthrough for open choices, then a change tested against your decisions |
| How can a test guide the next change? | [Test-driven development](tdd.md) | A failing boundary or regression case, a nearby control and a verified fix |
| Why is the result wrong? | [Debug](debug.md) | A reproduced failure or measured slowdown and evidence for its cause |
| How can this code get simpler without changing what it does? | [Refactor](refactor.md) | Simpler code with retained behavior and measured performance when relevant |
| Is this change ready? | [Review](review.md) | Prioritized correctness and maintenance findings with safe evidence |
| Does the delivered result meet the requirements? | [Verify](verify.md) | Observed behavior at the affected interface and explicit gaps in coverage |
| How far should this change go? | [Deliver](deliver.md) | Verified delivery or separately authorized release with recovery checks |
| How does someone else continue this? | [Handoff](handoff.md) | A dated note with the first check, expected result and next decision |
| What should we change after this session? | [Reflect](reflect.md) | Confirmed recurring mistakes and a way to measure an approved improvement |

## How they fit together

```text
Start with the requested outcome
  ├─ Stabilization roadmap → onboard → architect → review → verify → plan
  ├─ Understand a project → onboard
  ├─ Understand how a feature works → explain
  ├─ Decide what to improve first → evaluate → stop at recommendations
  ├─ Resolve product choices → discover
  ├─ Build an unclear feature → discover → plan
  ├─ Compare competing approaches → research → verify the recommendation
  ├─ Design or evolve a system → architect → challenge the design
  ├─ Improve an existing interface → beautify → stop at the proposal or implement an agreed design
  ├─ Sequence agreed work → plan
  ├─ Diagnose a symptom → debug → reproduce and isolate
  ├─ Restructure without changing behavior → refactor → same checks before and after
  ├─ Assess a change → review → challenge findings with a focused check
  ├─ Check a delivered outcome → verify → report verdicts and gaps
  ├─ Publish, prepare or merge a change → deliver → stop at the agreed endpoint
  ├─ Write a test only → tdd → report the observed result and stop
  ├─ Pause unfinished work → handoff → a note the next session can continue from
  ├─ Learn from a session → reflect → propose improvements and wait for approval
  └─ Build a change or fix a defect → implement
         ↓
     Use tdd where practical → confirm failure → make the change
         ↓                                      ↑
     Run checks → unexpected failure → debug ───┘
         ↓ pass
     Review integrated work → verify the final result → report evidence
```

Use only the steps the request needs. For example, a review can use a test-first counterexample outside the checkout. A request to fix a confirmed problem can carry that example into a regression test. A plan, review or diagnosis alone leaves the project unchanged. See the [bootstrap](../BOOTSTRAP.md) for handoffs and [behavioral scenarios](../tests/scenarios/README.md) for practice cases.

Each guide explains what to expect. The linked skill files govern agent behavior. The [delegation policy](../DELEGATION.md) covers optional workers and model selection. See the [agenda](../AGENDA.md) for upcoming skills.
