# Find the cause of a failure

> Why does page two repeat the last row of page one?

```text
Reproduce → compare → isolate → retest
```

Compare consecutive pages with the same filter. Check the last ID of page one against the first of page two. Trace where the cursor becomes inclusive.

For diagnosis alone, show where the duplicate first appears and leave the code alone. For a fix, repeat both pages and check for missing IDs.

[Agent instructions](../skills/debug/SKILL.md) · [Response format](../RULES.md#replies)
