# Compare the same decision

State the required behavior and hard limits before comparing options. Use the same caller, workload, failure scenario and rollout constraints for each. Include retaining or minimally repairing the existing design when viable. For a new system compare the simplest credible design with the strongest alternative.

1. Reject options that violate a hard constraint. Identify the exact violation. Keep an unproven condition visible as uncertainty.
2. For each survivor sketch how the caller obtains the result, who owns state and where failures surface. Compare caller burden, locality, testability, recovery, resource costs and migration effort where material.
3. Challenge the apparent winner with the strongest objection. Avoid counting votes or treating unmeasured differences as numerical scores. If two options are equivalent for the requirements, prefer the easier one to change or reverse.
4. For competing proposals, separate differences in facts from differences in priorities. Resolve facts by inspection or a bounded experiment. Return consequential product trade-offs to the user. Recheck any combined design as a new option.

A useful experiment names one assumption, representative inputs, a control, the metric or observable behavior and the result that changes the recommendation. Agree on a budget before executing. For example, if streaming depends on incremental reads, test the actual driver with a slow consumer and compare peak memory at two input sizes. A generator alone cannot establish driver behavior.
