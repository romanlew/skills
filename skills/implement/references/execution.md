# Executing dependent work

Use the existing task IDs and acceptance criteria. For a small set of tasks, track their state in the conversation. Preserve completed work when resuming and confirm it still exists in the current revision.

## Decide what is ready

For each requested task, check four kinds of dependency.

| Dependency | Question | Response |
|---|---|---|
| Behavior | Does another result have to work first? | Verify that result before starting the dependent path. |
| Contract | Do workers rely on an unsettled interface or decision? | Agree on an example, error behavior and owner before splitting. |
| Files | Could edits overlap, including generated files? | Use one writer or isolate the changes and assign integration to the lead. |
| Environment | Do checks share mutable data, ports or services? | Isolate resources or serialize those checks. |

A missing prerequisite outside the assignment is a blocker for that branch. Surface the dependency instead of silently expanding scope. If nothing is ready, distinguish completion from missing inputs, failed checks or a dependency cycle. Report the smallest decision or correction needed.

## Assign a bounded slice

Prefer direct execution for small changes and tightly coupled work. Delegate only within the active permissions, provider policy and capacity. Leave independent work queued when capacity is full. For each handoff supply:

- Task ID, objective, acceptance examples and exclusions.
- Starting revision, relevant project rules and accessible references to code, tests and decisions. Include essential excerpts when references are inaccessible. Check whether isolated workspaces include relevant uncommitted changes.
- Write ownership, shared interfaces, permitted checks and explicit stopping conditions.
- Expected return of changed paths or patch, commands, observed outcomes and unresolved dependencies.

Keep credentials and irrelevant history out of the brief. If splitting test design from implementation, share the behavior contract, confirm the failing case and prevent concurrent edits to the same files. A tester's expected failure is evidence for the next step, not completion of the feature.

## Integrate continuously

1. Compare the returned change with the assignment and current working state. Preserve concurrent edits. Resolve conflicts against the agreed behavior. Never reset someone else's checkout to match a worker.
2. Combine one coherent result at a time. In a shared workspace inspect what already landed before applying anything. Verify the affected behavior and adjacent consumers on the combined state.
3. On failure, isolate the responsible change, correct it and repeat the check. Hold affected dependents. Continue unrelated work where possible. If an interface changed, invalidate stale assumptions and recheck earlier consumers.
4. Recompute ready tasks after each verified integration. For example, if T3 needs only T1, it may start while T2 runs once T1 is integrated and verified and no resources conflict. A worker's completion report alone cannot release T3.

Do not create branches, external tickets or additional tracking files just to run this loop. Use the project's existing workflow.
