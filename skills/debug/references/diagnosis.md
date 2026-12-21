# Diagnostic techniques

Choose the cheapest safe observation that gives different predictions for the remaining explanations. Stop collecting data when it no longer changes the next decision.

## Ways to reproduce

Try them roughly in this order and stop at the first one that fails on the reported symptom.

1. A test at the interface the user named.
2. The real command or request with the reported input, compared with the expected output.
3. A recorded input, such as a saved request, file or event log, fed through the code path alone.
4. A small script that calls the suspected path with the reported values and their real data.
5. Many generated inputs, when the report says the result is sometimes wrong.
6. Two versions or two configurations on the same input, or `git bisect run` between a good and a bad revision.
7. Steps a person performs, written as a script that prompts for each step and records what they saw. Use this last.

A tight reproduction runs in seconds and gives the same verdict each time. For a flaky failure, raise the rate at which it fails until it is high enough to compare changes.

## Intermittent behavior

Record attempts and failures under comparable inputs, versions, load and state. Bound repetitions by cost and safety. Preserve a failing seed, sequence or event trace. A passing retry alone cannot rule out a defect.

For ordering bugs, control event order directly with callbacks, barriers or a fake clock. Compare a failing order with a passing one. Vary one dimension at a time, such as request identity versus payload. If adding a probe changes timing, check whether it masks the failure. A forced schedule proves a mechanism is possible. Only matching evidence ties it to a particular incident.

## Environment or version differences

Confirm which build, configuration, working directory and dependency versions actually ran. Compare a known-good case while holding input and state fixed. Use isolated copies for historical comparisons. A nearby commit suggests where to investigate. Confirm causality by tracing or exercising the changed path.

For latency regressions, compare equivalent workloads, warm-up and measurement boundaries. Locate the stage responsible for the difference before optimizing. If the sample is noisy, report the spread and limitations.

## Missing reproduction or limited access

Inspect available tests and redacted artifacts. Check for the same failure signature before treating a local reproduction as equivalent. A setup error may block the experiment without explaining the reported bug.

If direct reproduction is unavailable, state what you could inspect, what was tried and which evidence would distinguish the leading explanations. Ask for the smallest sanitized example or observable detail needed. Avoid requesting credentials, raw private records or entire logs. If a trace proves a narrower defect, distinguish that finding from an unverified incident or fix.

## Probes and recovery

Prefer existing observations. If changes are allowed, instrument only the boundary under investigation. Use synthetic values or counts, avoid recording payloads, and keep probes separate from the correction. Put one tag of your own, such as `PROBE-7f3a`, in every probe, so one search finds them all. Remove your probes before final verification and search for the tag to confirm that none is left. If the fix changes the symptom without explaining it, reopen the investigation rather than stacking speculative guards.
