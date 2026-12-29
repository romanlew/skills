# Drive a change with a test

> Keep the first row for each duplicate ID.

```text
Choose example → see failure → make it pass → improve structure
```

Send IDs 3, 1, 3 through the export. Expect 3, 1. A count of two would also pass if the output were sorted. Run the test before and after the change.

Keep the test. For a test-only request, stop after showing the expected failure.

[Agent instructions](../skills/tdd/SKILL.md) · [Response format](../RULES.md#replies)
