# Evidence and reporting

## Establish the claim

Use the strongest relevant evidence. A documented rule and a contradictory line can prove a standards violation. They cannot establish measured latency or what happened in a running application.

| Level | Basis | Reporting rule |
|---|---|---|
| E0 | Unsupported opinion | Omit |
| E1 | Plausible risk with a specific unresolved condition | Label unverified and identify the missing check |
| E2 | Direct contradiction in code, contract, specification or project rules | Cite both sides and limit the claim to what they demonstrate |
| E3 | Executed focused check | Give the exact reproduction, expected result and observed mismatch |
| E4 | Reproduction through the affected integrated system | Include the tested version, conditions and user-visible result |

For material behavior, pursue E3 or E4 when practical and permitted, even when inspection looks convincing. Inspect commands for side effects before running them. Use synthetic inputs and isolated scratch space outside the checkout for probes. Avoid untrusted execution, live writes and secret disclosure. A restricted reviewer can propose a precise check for an authorized verifier.

When claiming a regression, compare the same case on the baseline and target where possible. Distinguish a pre-existing failure, an incomplete fix and a newly introduced defect. If a probe passes, revisit the input, version, reachability and expectation. Discard refuted claims. When an environment prevents execution, document the blocker and remaining test. Performance claims require comparable measurements. Avoid promoting estimates to facts.

## Prioritize

Severity describes consequences. Evidence describes support. Assess impact, affected population, likelihood and recovery independently of the reviewer count.

- **Critical.** Severe consequences such as irreversible data loss or system-wide failure.
- **High.** A material contract violation or broken core workflow.
- **Medium.** A bounded incorrect result, meaningful coverage gap or concrete maintenance burden.
- **Low.** A localized problem with a clear benefit to fixing it.
- **Suggestion.** Optional improvement. Omit subjective preferences unless requested.

## Decide

Use **Changes required** for established blockers, **Changes recommended** for meaningful nonblocking issues, **Inconclusive** when missing evidence prevents an adequate assessment, or **No blocking findings** when coverage supports that conclusion. Report known blockers even with incomplete coverage. A clean review applies only to its stated scope.

A concise finding should let a reader locate the changed code, reproduce or inspect the issue, understand its cost and identify the smallest correction. Cite actual paths and lines where available. Redact private data from commands and output. Combine symptoms sharing a cause. Keep a separate test weakness when it needs a distinct correction.
