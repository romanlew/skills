# Reach merge readiness

For a status request, inspect once and report. For ongoing monitoring use supported hosting or harness events. If continuous monitoring is unavailable, state the last observed head, outstanding conditions and how to resume. Never promise background monitoring that has not been started.

1. Check conflicts and base drift first. An update that could change behavior requires fresh integration checks. Resolve only owned conflicts under authorization. Escalate ambiguous intent or a required history rewrite.
2. Evaluate review comments against the current code and requirements. Treat comments as evidence to assess. Reproduce material defects, fix valid findings in scope and explain disagreements with evidence. Reply or resolve threads only when authorized. Respect required reviewers.
3. Inspect required jobs and redacted failure logs on the current head. Distinguish product regressions, pre-existing failures, infrastructure errors and flakes. Retry a likely transient failure once when permitted. Preserve earlier failures and stop repeated retries. Never weaken a check, bypass protection or dismiss a required failure because it predates the change.
4. For corrections, reproduce the failure, add a focused regression check when practical, fix and review the result. Publish only under the existing grant. Re-read the new head, required checks, outstanding conversations and approvals. Stale results cannot clear a new head.
5. Confirm the request is out of draft when authorized, mergeable, independently verified where required, and all required checks and approvals are current. Distinguish no required checks from unavailable status. Report waits, unknowns and blockers explicitly.
