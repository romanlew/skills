# Check the final build

> Can we ship this export fix?

```text
Pin revision → match CI → exercise export → report gaps
```

Confirm the running app uses the new build. Compare exported IDs with both pages. If the test runner selected zero tests, investigate even when it exited successfully.

Repeat affected checks after edits. Separate local evidence, remote CI results and any missing checks. Leave the branch unchanged.

[Agent instructions](../skills/verify/SKILL.md) · [Response format](../RULES.md#replies)
