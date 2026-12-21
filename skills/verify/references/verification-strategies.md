# Choosing a check

Select checks by the requested outcome, affected interfaces and risk. Skip irrelevant categories.

| Claim | Useful check | Guard against a false pass |
|---|---|---|
| Functional behavior | Invoke the public command or API with a worked example | Compare the actual values and errors alongside exit or response status |
| Regression | Rerun the original user example and a nearby unaffected case | Compare like conditions before attributing a change |
| Integration | Exercise the combined build across the changed boundary | Confirm the loaded version and inspect the delivered result |
| Persistence | Write disposable data where authorized, then reopen or read through a fresh session | Exclude cached or in-memory values |
| User experience | Walk the actual interaction at relevant viewport sizes and input modes | Inspect the action and resulting content, including a downloaded file if required |
| Failure handling | Try an empty or invalid input and a valid control | Inspect recovery and unintended side effects |
| Performance | Compare equivalent builds, data, cache states and workloads over alternating runs | Verify equal correct work, measure the relevant interval and report counts, median and spread |
| Compatibility | Replay a supported older input or exercise an existing consumer | State which versions and environments were actually covered |

For intermittent behavior record conditions and failures per attempt. A short run without failures cannot establish an arbitrary reliability target. For a performance threshold, use the agreed metric and comparison conditions. If no threshold was agreed, report measurements without inventing a passing threshold.

A check is code too, so check a new one before you rely on it: a test, a hook, a guard rule, a lint rule or a CI job. Run it on a case that is known to be wrong and see it fail. Run it on a case that is known to be right and see it pass. Read how many cases it examined, because a check that ran on nothing reports no failures. When the check cannot read its input, count that as a failure of the check.

For an agent workflow, isolate the project, hide the expected answer and observe decisions, edits and commands. Compare against agreed outcomes, including a similar request where the skill should stay inactive. A package loading successfully establishes only that it loads.
