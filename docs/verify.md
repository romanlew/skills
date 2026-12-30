# Check the final build

> Can we ship this export fix?

```text
Pin revision → run required checks → exercise export → decide readiness
```

Confirm the running app uses the new build. Compare exported IDs with both pages. If the test runner selected zero tests, investigate even when it exited successfully.

Record lint, types, test counts, build and other required results with their commands. For a missing compiler, report the build as blocked. For a project with no build, explain why it does not apply. See the [local gate](cli.md#local-quality-gate). Repeat affected checks after edits. Separate local evidence, remote CI results and any missing checks. Leave the branch unchanged.

[Agent instructions](../skills/verify/SKILL.md) · [Response format](../RULES.md#replies)
