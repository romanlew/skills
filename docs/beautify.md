# Beautify an existing interface

[Skill guide](README.md) · [Agent instructions](../skills/beautify/SKILL.md)

> Use beautify on the reports dashboard. In dark mode I can't tell what I selected. Show me a mockup first. Keep every filter and action.

Use this for an existing screen or a whole app. Ask for an audit, a mockup by feature or an approved change. A request for suggestions leaves the app untouched. For a new feature with open product choices, start with [discover](discover.md).

## Process

```text
Walk one task in the current app
              ↓
Map actions, states and permissions
              ↓
Find the first point of confusion → audit can stop here
              ↓
Major redesign? Compare tools and score each category
              ↓
Any forecast below 9 or unknown? → refine or report gaps
              ↓
Show the change by feature → mockup stops here
              ↓
Apply the chosen design when requested
              ↓
Replay the task across themes and screen sizes
              ↓
Account for every action and report gaps
```

## Before a substantial redesign

The agent researches three to five comparable products, walks through the same task and ranks them by category. It explains what the strongest examples do better. A small visual correction skips this step unless you ask for a comparison.

Here is part of an illustrative scorecard. The peers and scores are fictional.

| Category | Current | Alder | Birch | Cedar | Forecast | What would improve it? |
|---|---:|---:|---:|---:|---:|---|
| Selection clarity | 6 | 9 | 8 | 7 | 10 | Show the affected count and scope beside Export. |
| Keyboard access | 5 | 8 | 9 | Unknown | 8 | Restore focus after dismissing the filter. |

The proposal stops here. A 10 and an 8 average to 9, but keyboard access still falls short. The agent revises the direction and scores it again, up to three times. If it cannot justify at least 9/10 in each applicable category, it reports what is missing and holds the mockups. An unresolved loss of functionality also blocks the proposal.

Each [category score](../skills/beautify/references/benchmark.md) uses five observable checks. A forecast describes what the proposed interaction should achieve. After implementation, expect a separate score based on the actual task. A missing observation stays unknown.

## Example

The dashboard uses a blue dot for both a category and an unread report. Selected rows have a slightly lighter background. The toolbar says "Export all" even when a filter is active.

For a limited selection fix, a sketch can answer the first design question without changing the app.

```text
Reports                                  Settings
Search reports…             Tag: May   Sort: Newest

2 selected on this page            Export selected (2)
[x]  May sales       Finance    Unread
[ ]  May returns     Finance
[x]  May expenses    Travel

Page 1 of 3                            Next
```

The check mark means selected. The category has a name. Unread status stays visible without color. The button names the records it will export. The sketch shows one proposal. If the original dashboard also exports all matching rows, keep that action separately available. Confirm what happens to selection when the filter changes.

For a larger redesign, expect a separate preview for each affected feature and a list showing where the old actions went. A screen omitted from a mockup still needs a check. Shared headings, spacing and focus styles should look consistent across the app.

## Compare products on the same task

Ask how someone would select the filtered reports in each app. Count the steps and check when the user can see how many records will change. Separate what the product can do from how easy the action is to find. A feature outside the screenshot may still exist in a menu or behind a permission.

## Completion check

Try the same export with the keyboard on a narrow screen and with a pointer on a wide one. Check each affected theme. Can you distinguish selected, focused and unread rows? Open the file and verify that it contains the two selected reports. Check the separate export of all matches, the filter, sorting and access to Settings. A sketch alone cannot establish that these interactions work.

For a change you approve, [implement](implement.md) applies it, [review](review.md) checks for lost behavior and [verify](verify.md) tests the result. The skill also works on its own.

**[Response format](../COMMUNICATION.md).** Expect the main obstacle, a proposal or change, evidence and any checks still needed. Respect the requested format. Omit decoration for short answers or plain text.
