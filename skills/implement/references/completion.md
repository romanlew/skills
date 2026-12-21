# Completion checks

## Review the integrated change

Compare the final state with the starting revision and any pre-existing local changes. Check both perspectives separately.

- **Requirements.** Identify missing behavior, unrequested changes, edge cases and compatibility with existing consumers.
- **Engineering.** Inspect ownership, error handling, unnecessary complexity, dependency changes, temporary probes and tests that could pass for the wrong reason.

Seek an independent reviewer when authorized and available for high-impact changes such as migrations, permissions, financial calculations, shared concurrency or irreversible operations. Consider one for public interfaces and multi-module changes. Give the reviewer the baseline, final change, contracts and risks. Ask for evidence, severity and uncovered areas. Validate findings before editing. If working alone, self-review and disclose any unmet independence requirement.

## Match the evidence to the claim

For substantial work, map each acceptance criterion to its changed behavior, check, observed result and verdict. Include the revision or environment when it affects interpretation.

| Claim | Useful evidence |
|---|---|
| Command or API behavior | Invoke the actual entry point with representative inputs and inspect output and errors. |
| UI interaction or export | Exercise the interaction and inspect the resulting state or downloaded content. |
| Multi-component integration | Run the combined workflow across the changed boundary using representative data. |
| Compatibility or recovery | Exercise an existing consumer or rehearse migration and recovery on disposable data. |
| Performance improvement | Compare equivalent workloads against a measured baseline and report variability. |

When a check is unavailable, state the narrower claim supported by other evidence. A parser test cannot establish that the consuming service loads the configuration. If a check fails, distinguish a new regression from a confirmed baseline failure. Rerun affected checks after any final edit.

## Report by outcome

- **Verified.** All required checks passed on the delivered state.
- **Partially verified.** Changes are complete, but some required behavior could not be observed.
- **Failed.** A required check demonstrated incorrect behavior or a regression.
- **Blocked.** A missing prerequisite, decision or capability prevents completion of the work.

Report mixed outcomes separately. A failure stays visible even when another check is unavailable. Mention the next useful action for unresolved items. When a failure repeats, suggest a durable safeguard such as a type constraint or regression test. Keep unrelated improvements outside the assignment.
