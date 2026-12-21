# Field test 04 · Choosing what to improve in search

This was the first use of [evaluate](../../docs/evaluate.md) on a real project in this series. The application was private. This report paraphrases the request and findings. The checks used synthetic records.

> How well does search work today? What should we improve first and why?

## What happened

The agent first announced evaluate and verify. After reading the project instructions it corrected the route to evaluate alone. It inspected the search screen's filtering logic, exercised the service and checked individual results from a relevance benchmark. It reported no project edits.

| Priority | Observed behavior | How to check an improvement |
|---|---|---|
| 1. Find matching records | The only record of the requested type fell outside the first page. Filtering that page gave an empty result. Sending the filter to the service returned the record. | Put the only match beyond the first page. Filtering should find it. A filter with no match should still return nothing. |
| 2. Search the archive | A record appeared in the archive list. Searching for its exact term there returned nothing. The service excluded archived records by design. | Decide whether to support archive search or explain the limit. Keep archived records out of ordinary results. |
| 3. Find a record by meaning | Exact identifiers worked well in the sample. A more permissive threshold found more paraphrases and returned more unrelated records. | Repeat both query sets and count unrelated results alongside successful matches. |
| 4. Explain a match | A result could hide the matching passage or show unrelated text. | Check whether a reader can identify why a result matched before opening it. |

**Why completeness came first.** The service could already find the record. The screen narrowed the first page after the service limited the results. Repeating the check with keyword search and the application's actual local model reproduced the miss. Changing the ranking model alone would leave the ordering of those steps unchanged.

The trial established a failure under specific conditions. It did not measure how often users encountered it or exercise the screen in a browser. The suggested fixes remain untested.

## What the skill missed

The answer ranked the findings and gave measurable targets, but it gave no category scores. The earlier skill made scoring optional. The original run had no agreed set of checks per category, so we left it unscored.

## Repeat the decision on public data

The [catalog scenario](../trials/scenarios/evaluate-default/scenario.json) uses invented records and a different task. Its prompt asks what to improve first without asking for scores. Check the reply against the [sample observations](../trials/scenarios/evaluate-default/setup.sh).

- Finding parts should score `2 2 0 2 2 = 8/10`. The false empty result still takes priority.
- Recovery should show `2 2 2 2 ?` and remain unknown until someone retries after reconnecting.
- Repeat the same checks after a change. Keep the absent part as a control.

This exercise tests the skill's reporting behavior. It cannot establish that the private application has changed.
