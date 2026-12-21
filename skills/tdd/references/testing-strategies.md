# Choosing a check

Choose by the failure you need to detect. Start with existing test infrastructure. A regression test can live at any of these boundaries.

| Behavior | First useful check | Watch for |
|---|---|---|
| Calculation or transformation | Public function with worked boundary examples | Duplicating the formula in the assertion |
| Component interaction | User action and rendered result | Assertions on internal state |
| API or client contract | Real request and response shape, including errors | A fake that agrees only with itself |
| Persistence or migration | Representative disposable store with existing data | An in-memory substitute hiding transactions or schema issues |
| End-to-end workflow | Drive the entry point and inspect the delivered artifact | Correct helper output lost during integration |
| Concurrent updates or retries | Controlled interleaving and observable final state | Timing-dependent failures |
| Stable structured output | Small reviewed snapshot of contract fields | Blind regeneration or volatile data |
| Performance budget | Comparable workloads, repeated measurements and an agreed threshold | A single timing sample on shared infrastructure |

Use property-based checks selectively when many inputs share a meaningful invariant. Include edge examples and preserve a failing seed or minimized counterexample. Respect project coverage requirements. A percentage alone cannot show whether a particular defect would be caught.

## Existing behavior

For a refactor, observe representative cases before editing. Confirm which behavior is intentional. Surface suspected defects separately. Run characterization tests against the original code and require them to pass before restructuring. Rerun unchanged after each step. For an already fixed bug, use a safe isolated earlier revision when available or report that the failure was never observed.

## When a faithful test is difficult

Balance setup cost against impact and recurrence. Invest in durable coverage for consequential behavior. Avoid a new dependency or elaborate fake solely to obtain a passing check. If necessary use a reproducible command, temporary probe or controlled manual scenario with explicit input, expected observation and a failure condition.

If a requested automated test cannot run, explain the missing prerequisite and which claim remains open. A weaker substitute cannot clear a required integration check. Do not silently relax an explicit test-first instruction.
