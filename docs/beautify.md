# Beautify an existing interface

[Skill guide](README.md) · [Agent instructions](../skills/beautify/SKILL.md)

> Use beautify on the reports dashboard. In dark mode I can't tell what I selected. Show me a mockup first. Keep every filter and action.

Use this for an existing screen or a whole app. Ask for an audit, a mockup by feature or an approved change. A request for suggestions leaves the app untouched. For a new feature with open product choices, start with [discover](discover.md).

## Process

```text
Render the screen, wide and narrow, with realistic data
              ↓
List every action and state, name the main task
              ↓
Large redesign? → compare three to five similar products
              ↓
Design by the rules, in the product's own style
              ↓
Render again and use it by keyboard
              ↓
Council: four judges score the pictures, two categories each
      ↳ below 9 → fix what they name and ask again, at most three rounds
              ↓
Show the mockup, or finish the screen and account for every action
```

The [design rules](../skills/beautify/SKILL.md#design-rules) are concrete: one primary button per view, one spacing scale, two or three text sizes, one accent color and real table layouts on a phone. One deliberate choice comes from what your product is about, so the screen does not look like a template.

## The council

The agent that made a design tends to overrate it. So [four other agents](../skills/beautify/references/council.md) score the rendered screen. They see the pictures, the list of actions and the main task, but not the author's reasons. Each judge runs on its own model where the harness allows it.

| Judge | Categories |
|---|---|
| 1 | Order, Reading |
| 2 | Look, Consistency |
| 3 | Main task, Controls and words |
| 4 | Keyboard and contrast, Phone |

Each category has five checks with 0 to 2 points. Every category needs 9 out of 10 before you see a mockup or the screen counts as finished. After three rounds the agent stops, names what is still below 9 and asks you whether to go on.

A council costs more than a design alone. On Claude it wrote about 98,000 tokens and took 12 minutes per screen in our [trials](../tests/trials/README.md#what-the-stack-is-worth), against 13,000 and 2 minutes without a skill. For a small fix, ask for the change without beautify. To use judges from another provider, say so. The pictures then go to that provider.

## Compare with other products

For a redesign of several screens, the navigation or a shared design system, the agent first walks through the same task in [three to five products](../skills/beautify/references/benchmark.md). Ask for it on a smaller job if you want it. The comparison shows which solutions work elsewhere. It never predicts the score of your own screen.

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

## Completion check

Try the same export with the keyboard on a narrow screen and with a pointer on a wide one. Check each affected theme. Can you distinguish selected, focused and unread rows? Open the file and verify that it contains the two selected reports. Check the separate export of all matches, the filter, sorting and access to Settings. A sketch alone cannot establish that these interactions work.

For a change that touches permissions or stored data, ask for a separate review of the result.

**[Response format](../RULES.md#replies).** Expect the main obstacle, a proposal or change, evidence and any checks still needed. Respect the requested format. Omit decoration for short answers or plain text.
