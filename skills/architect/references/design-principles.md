# Model the contract from the caller's side

Start with a domain example. Name the valid states and transitions, then encode important distinctions in types, data structures or explicit checks appropriate to the language. Keep one authoritative owner for each rule. Validate external data where it enters and preserve the invariant across later transitions.

Sketch a signature and a real call. Explain the caller's obligations, including ordering, defaults, errors, resource lifetime and costs where relevant. Identify who depends on whom. Keep transport and storage details internal unless the caller genuinely needs them.

Apply three tests to a proposed module:

- **Depth.** What behavior can a caller exercise without learning the implementation? Count hidden obligations as part of the interface. A single method with a dozen implicit preconditions can still be hard to use.
- **Depth.** Compare an interface with what it hides. When a caller must know almost as much as the implementation, or must combine several small modules to finish one task, merge them behind one interface.
- **Deletion.** Remove the abstraction mentally. If the complexity disappears, omit it. If each caller now repeats the same policy, identify where that policy belongs.
- **Locality.** Walk a likely change. Which modules, consumers and tests would need coordinated edits? Prefer the design that keeps related knowledge together.

Start with existing conventions. A domain module may be enough. Consider adapters for actual external variation, a state machine for invalid transitions, or a pipeline for independently checkable transformations. Separate deployment adds versioning, network failures and operations. Require a concrete benefit such as independently scaling a measured bottleneck. Avoid speculative extension points.
