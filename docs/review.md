# Check standards and requirements

> Review the export change before merge.

```text
Choose base → separate standards and correctness reviews → reconcile → recheck
```

Read the project rules for shared queries. Check whether the export bypasses permission checks. Separately test whether deduplication changes row order.

The full stack assigns each pass to a different reviewer when permitted. One reviewer can cover both. Report any self-review and give a separate verdict for each pass. Report the affected line, input and consequence. Separate project rules from design concerns. A review alone makes no edits.

[Agent instructions](../skills/review/SKILL.md) · [Response format](../RULES.md#replies)
