# Evidence and verdicts

Match the observation to the claim. Use the levels when they clarify scope.

| Level | Basis | What it establishes |
|---|---|---|
| E0 | Unsupported assertion, including a worker's bare verdict | Nothing independently established |
| E1 | Plausible inference with a missing condition | What to check next |
| E2 | Direct inspection of a file, rule or contract | A static property such as the declared setting |
| E3 | Executed focused check | Behavior at the exercised boundary with the tested inputs |
| E4 | Executed integrated journey | The observed outcome through the affected system |

A check can support several criteria. A function test can settle a function contract while leaving a download unproven. A matching screenshot cannot prove persistence. Use existing evidence only if its target, inputs, environment and scope still apply.

## Decide per criterion

- **PASS** when sufficient evidence demonstrates the expected outcome.
- **FAIL** when reliable evidence contradicts it. A single valid counterexample can disprove an unconditional claim.
- **INCONCLUSIVE** when the expectation is unresolved, evidence is insufficient, the artifact is wrong or a prerequisite prevents a valid check.

A missing dependency in the test environment usually leaves behavior inconclusive. If the requirement itself is to start on that supported environment without additional dependencies, an observed startup failure can disprove it. Report both the specific failure and any downstream checks it prevents.

## Combine required criteria

Any FAIL makes the overall verdict FAIL, even with other checks unavailable. Otherwise any INCONCLUSIVE, missing required check or undefined scope makes the verdict INCONCLUSIVE. Only a nonempty set of fully demonstrated required criteria earns PASS. Report optional findings separately and never silently reclassify a requirement.

If independent execution is explicitly required, include it as a criterion. A second reading by the author cannot satisfy it.
