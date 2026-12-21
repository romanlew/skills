# Communicate the decision

For a small choice give the recommendation, a caller example, one trade-off and a verification step. For a subsystem show the relevant current and proposed flows. Label edges by the data or action transferred and distinguish reads from writes.

```text
Dashboard ── filters + user ──→ Report query ── authorized rows ──→ CSV writer
                                     ↓                                 ↓
                                Report store                     Download stream
```

Explain who owns filtering, who closes the stream and what a failed download looks like. Diagrams complement the contract. They cannot establish that the design runs.

## Optional architecture decision record

Use the project's existing decision format and location. Write a record only when requested or required by project policy within authorized scope. Otherwise keep a proposed summary in the response. Link to authoritative constraints instead of copying them.

Offer a record when all three hold. Skip it when one is missing.

1. **Hard to reverse.** Changing the choice later costs real work.
2. **Surprising without context.** A later reader would ask why it was done this way.
3. **A real trade-off.** A workable alternative existed and lost for a stated reason.

Typical cases are the shape of the system, how two parts talk to each other, a technology that is costly to replace and who owns which data. A deliberate departure from the usual approach, a constraint the code cannot show and an alternative someone will propose again qualify too.

When the project has no convention, use `docs/decisions/NNNN-short-title.md` with the next free number and this form. <!-- prose:allow -->

```md
# Export reads from the report store

The dashboard used to filter rows itself. Exports now read from the report store so that authorization is applied in one place. A copy in the dashboard was faster and was rejected because two filters had already drifted apart.
```

One paragraph with the context, the decision and the reason is enough. Add these parts only when they carry something the paragraph cannot.

- Rejected alternatives worth remembering
- Consequences for callers, operations and recovery
- Evidence, remaining assumptions and what would justify a different choice

The code says what the system does. A record says why. When a decision changes, write a new record that names the old approach and why it was dropped, and remove the old one, since the history keeps it. Respect existing terminology.
