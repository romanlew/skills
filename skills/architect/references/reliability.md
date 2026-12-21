# State, failure and evolution

For each consequential write, identify the authority, allowed writers, readers, persistence, consistency guarantee and visible completion signal. Separate independent facts before coordinating writers. For genuinely shared state, explain how conflicting updates are detected or serialized.

## Walk a failure

Take a concrete operation and interrupt it at the worst boundary. What persisted, what did the caller observe and what can be retried? Include a duplicate request, concurrent update or out-of-order event when relevant. Name who detects and repairs the inconsistency. If using a request key, specify its scope, lifetime and how a retry finds the original result. Check partial external effects separately.

For user-visible reliability or performance claims, name workload limits, resource ownership, cancellation and overload behavior. Identify signals that distinguish successful completion from a queued or partial result.

## Evolve a contract

- Inventory old and new consumers, stored data and mixed-version deployments. Preserve supported callers through a compatible change or an explicit transition.
- Choose one source of truth at each stage. Define how backfills resume, how parity is checked and what stops cutover. Account for writes during migration.
- Specify rollback before and after the first incompatible write. If reverting code cannot restore data, define recovery or forward repair and require a decision before crossing that boundary.
- Retire old behavior only after consumer migration and evidence that the agreed compatibility window has closed. Test an old caller during rollout and rehearse interruption on disposable data when authorized.
