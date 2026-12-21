# Map only what the decision touches

Start at the user's entry point. Follow a concrete input through the modules that read, transform, persist or publish it. Trace back from one observable result to check the path. Separate a proposed diagram from the current flow.

- **Objects:** use domain names alongside code names. Identify authoritative storage, derived views, mutable state and writers.
- **Processes:** show inputs, transitions, external calls and outputs. Mark transaction boundaries or asynchronous handoffs where they matter.
- **Effects:** name affected consumers and one plausible consumer that should remain unchanged. Identify what would disprove that isolation.

Classify a path as active when evidence connects it to a supported operation. Legacy paths can still serve older callers. Use unconnected only with evidence that the wiring is absent in a defined scope. Otherwise mark unknown. Check registration, configuration, flags, scheduled jobs and external consumers before proposing removal. A text search alone cannot establish disuse.

For a broad assessment, start with reported friction, repeated changes or incidents. Cite the revision and the paths supporting material claims. Trace one representative change to show where work spreads. Avoid cataloging the whole repository by default.

## Drift

Compare current behavior, accepted decisions, tests and published contracts. Code describes what runs. Requirements describe what should run. When they disagree, identify the affected version, later decisions and consumers before recommending a code or document correction. Escalate unresolved authority and preserve existing contracts in the meantime.
