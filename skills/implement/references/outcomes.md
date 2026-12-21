# Walk through outcomes before coding

## Find decisions that belong to the user

Start with the user's goal and previous answers. Check the agreed examples, product rules, tests and actual callers. Resolve technical facts yourself. Distinguish an intentional rule from incidental behavior. Keep the existing contract unless the request changes it. If a proposed answer conflicts with a permission or safety constraint, explain the conflict and offer a viable choice.

Trace one normal example and the cases that could change the result. Consider only relevant cases.

| Situation | What to establish |
|---|---|
| Normal use and boundaries | Who acts, which records change, and what happens for empty, invalid or very large inputs? |
| Failure and recovery | What survives partial success, retry, cancellation or undo? What feedback does the user see? |
| Concurrent changes | What if another user edits the item or a new record arrives mid-action? |
| Permissions | Which records must remain untouched, including hidden or newly restricted items? |
| Persistence and compatibility | What survives refresh or restart? Can existing data and older clients still be used? |
| Performance | At realistic volume, does a delay or timeout change what the user can do? |

For a small, settled change, run this check silently and proceed. For a medium change, show only material choices that remain open. For a large change, group the walkthrough by user task. Briefly state the settled constraints and ask only about unresolved behavior. Size alone never requires a second approval.

## Ask once, then use the answers

Number independent decisions. For each, state the trigger, recommended behavior, alternative and consequence in plain language. Keep numbers stable. If one answer controls another, ask the prerequisite first. Stop before writing dependent code, tests, mockups or worker assignments that assume the answer. An unresolved case in the same function blocks the whole function. Keep unrelated, independently authorized tasks separate.

For example, a user selects 12 reports. A filter hides 5. Existing permissions still apply.

| ID | Situation | Recommended outcome | Trade-off |
|---|---|---|---|
| 1 | User applies a filter | Keep only the 7 visible selections and update the count | Keeping all 12 supports work across filters but can affect hidden rows. |
| 2 | Two updates fail | Preserve successful changes and offer retry for the failed rows | A full rollback avoids a mixed result but discards successful work. |

Offer one short reply such as "Accept all" or "Accept all except 1. Keep all 12 and show the hidden count." Acceptance covers the displayed recommendations only. An explicit override wins for that row. A deferred or unanswered item stays open. Silence, a partial answer or an acknowledgment of a risk does not approve unspecified behavior. Do not add a new feature, such as undo, without approval.

## Make the decisions testable

Carry each decision forward with its number, concrete input, expected effect and unchanged control. If the user keeps hidden selections, check the selected count after filtering and confirm forbidden records never change. On partial failure, verify the successful records and the exact retry set. Reuse these cases in tests, review and final verification. Report the observed result or remaining gap for each. Reopen only a decision that new evidence invalidates.
