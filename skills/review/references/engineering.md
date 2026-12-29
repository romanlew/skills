# Engineering checks

Compare the change with documented conventions, architectural decisions and neighboring code. Prefer a specific rule or demonstrated cost over taste. Avoid repeating mechanical diagnostics already handled by tooling unless they explain a material failure.

## Design

Treat these patterns as questions. A project may deliberately choose a trade-off.

- **Names and domain types.** Could a misleading name or interchangeable primitive cause a caller to confuse units, identifiers or states?
- **Duplication and repeated branches.** Would one rule need coordinated changes in multiple locations? Similar-looking code can encode separate policies.
- **Data clumps and feature envy.** Do the same fields travel together because logic lives far from the state it governs?
- **Shotgun surgery and divergent change.** Does one decision require scattered edits, or does one module change for unrelated reasons?
- **Message chains and middlemen.** Do callers traverse internal structures or pass through wrappers that hide no meaningful decisions?
- **Speculative generality and refused bequest.** Does an unused extension point add real work today? Can a subtype honor the contract its callers rely on?

Report the affected change scenario and a proportionate correction. Avoid prescribing an abstraction solely to satisfy a heuristic.

## Test quality

Identify a realistic incorrect implementation that would satisfy the new assertions. Derive expected results from the requirement. Challenge count-only checks, tautologies, weakened assertions, unrealistic doubles, timing assumptions and negative tests lacking a positive control. Check that the tests run against the intended revision and interface. When possible, demonstrate the gap with a passing suite and a failing counterexample on that same artifact. A gap alone does not establish a production failure.
