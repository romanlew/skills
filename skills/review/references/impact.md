# Impact analysis

Identify the assumption most important to preserving existing behavior. For example, a producer may assume all consumers ignore row order. Find a real consumer or contract that confirms or contradicts the assumption.

## Trace beyond the changed lines

Follow affected inputs and outputs through callers, serialized formats, stored records, background jobs and external consumers where relevant. Check deployed versions, feature flags, generated clients and local overrides when they change the result. A search with no hits cannot exclude consumers outside the checkout.

| Change | Question to resolve |
|---|---|
| Shared interface | Can an existing caller still send and interpret the same values? |
| Migration | Can old and new readers coexist during rollout and recovery? |
| Mutable state | Who owns the write, and what happens on retry, cancellation or reordered completion? |
| Data visibility | Does the intended access policy still hold for representative allowed and restricted cases? |
| Resource use | Which workload changes, and what comparable measurement supports the claim? |
| User interaction | Do the affected input methods and error states still work? |

Prefer a focused check through a real consumer. Validate high-impact assumptions with representative disposable data when safe. Report unresolved dependencies with their trigger and consequence. Avoid inventories of hypothetical downstream problems.

If the reviewed revision moves, revisit changed contracts and consumers. Repeat wider review for substantial redesigns. A narrow wording correction usually needs only a targeted recheck.
