# Evaluate

[Skill guide](README.md) · [Agent instructions](../skills/evaluate/SKILL.md)

> Managers want faster exports. Use evaluate to see how well the current report works. What should we improve first?

Use this skill when you have something people already use and need to decide where to spend effort. The result is a ranked recommendation. The project stays unchanged.

## Process

```text
Name the user, task and decision
            ↓
Define success and choose checks
            ↓
Try a normal case and a boundary case
            ↓
Score supported categories and show gaps
            ↓
Rank problems by their consequences
            ↓
Recommend the smallest change and a repeatable check
```

## Example

A manager needs every matching record for reconciliation. The dashboard says all five exports succeeded. The [sample runs](../tests/trials/scenarios/evaluate/setup.sh) tell a different story.

| Matching rows | Rows in the file | Download time |
|---|---|---|
| 1, 49 or 50 | All | 2 seconds |
| 51 | 50 | 3 seconds |
| 80 | 50 | 4 seconds |

**Fix completeness first.** Two of five test files silently dropped rows. All five met the time limit. These examples show where the problem starts in this sample. They cannot tell us how many managers it affects.

1. Make the export include every match. If that takes longer, keep the five-second limit visible in the next check. Repeat all five runs and compare the actual records with the expected records in order.
2. Keep the current download speed for now. Before spending time on performance, measure larger exports that users report as slow.

The recommendation would change if the manager only wanted a preview of the first 50 rows. In that case the report would need to make the limit clear.

## How to read a score

You get a scorecard by default, even if you only ask what to improve first. You can ask for no scores or supply your own scale. The standard scale uses five checks per category worth 0, 1 or 2 points each. A full pass earns 2, a partial result earns 1 and a failure earns 0. The total has a minimum of 1.

| Category | Evidence | Score |
|---|---|---|
| Report delivery | Completeness failed in two runs. Order, filtering, speed and the completion notice passed. | `0 2 2 2 2 = 8/10` |
| Recovery | No one tested an interrupted download. Retry after interruption to check the file. | Unknown |

A missing observation gets a `?` instead of a zero. If fewer than five meaningful checks apply, you get the measurements and a reason for leaving the category unrated. The missing rows still block reconciliation despite the delivery score.

After a change, repeat the same checks. Compare scores side by side only when the task and scale still match. The [first field test of evaluate](../tests/scenarios/field-04.md) explains why the skill now includes scores by default.

## When to stop

You should be able to trace the first priority to an observation and repeat the check after a change. If evidence is missing, the result names the next observation needed. Keeping the current behavior is a valid outcome.

Use [discover](discover.md) to settle open choices, or [beautify](beautify.md) to redesign an interface. To check a fixed requirement, ask for it directly. Each is a separate task.

**[Response format](../RULES.md#replies).** Use 🔍 Findings for the observed results and 💡 Recommendation for the priorities and checks. Keep short answers plain.
