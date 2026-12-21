# Compare the experience before proposing a redesign

## Define a fair comparison

Write down the main user task, starting state and success condition. Pick three to five relevant products that solve the same problem for a similar audience. Explain the selection. Compare the same task, permissions, data size, device and theme wherever possible. Note any differences that affect the result.

Research current behavior using product walkthroughs, official documentation and visible interfaces. Cite each source beside the observation. Respect network and account limits. Use generic task descriptions in searches. Keep private details and screenshots local. Use supplied evidence when the user restricts research. Keep private details out of searches. Check the current app's menus, permissions and implementation before calling a capability missing.

Freeze the applicable categories and checks before scoring. Start with visual hierarchy, navigation, readability, information density, search and filtering, interaction design, consistency, accessibility, mobile use and error recovery. Adapt these to the task. Explain exclusions. Keep important constraints separate so a strength in one area cannot hide a weakness in another.

## Score each category from 1 to 10

Choose five observable checks per category. Give each check 2 for a clear pass, 1 for partial support or extra friction and 0 for a demonstrated failure. Add the points, with a minimum score of 1. State the reason for each deduction. A 9 allows one minor shortcoming. One failed check caps the score at 8.

For example, for bulk selection check whether the user can see the selection, its scope, the affected count, how to cancel and the resulting records. A hidden count that requires opening a menu earns 1 for that check. A wrong count earns 0. A missing observation is unknown. Show the gap and leave that product's category unrated rather than guessing.

Show the five marks beside each score so the reader can check the arithmetic. For example, `2 2 2 2 1 = 9` passes. With `2 2 ? 0 0`, report **unknown, at most 6**. Never add up only the known marks and call that a score. If a task stops early, leave later checks unknown unless there is separate evidence. Never rank incomplete rows.

Use one row per category. Show the current score, peers ranked by score with ties, the strongest observed pattern, the proposed change, its predicted score and the check that could disprove it. Keep observed scores separate from forecasts. State why each expected gain follows from a specific design choice. A specification can support a forecast. It cannot establish that the interaction works.

## Decide whether to show mockups

1. Compare the initial direction with the best evidence in each row. Ask what a senior designer would criticize, which task became harder and what the proposal omitted. Check the original feature inventory.
2. Require at least 9/10 in **every applicable predicted category**. No average can compensate for a low score. A missing action, broken permission boundary or unresolved critical accessibility problem also blocks the proposal. Missing evidence for a competitor leaves that cell unknown. Missing evidence for the entire comparison or an unsupported forecast blocks the affected decision.
3. For each shortfall, revise the design, explain what changed and score again on the same checks. Recheck neighboring categories for regressions. Use at most three refinement rounds after the initial assessment. Stop early on success or a constraint that cannot be changed. Do not inflate a score, remove a difficult category or repeat an unchanged proposal.
4. If blocked, show the scorecard, the remaining gap and the smallest decision or evidence needed. Never suggest proceeding on an unsupported forecast. Ask for the missing evidence or a change to the blocking constraint. Withhold mockups. If the threshold is met, show the scorecard before the feature mockups. Keep an audit read-only. A high score grants no approval to implement.
5. After implementation, repeat the same tasks against the actual interface. Record observed scores alongside forecasts. Report any regression, score below 9 or untested category as an open gap. Never carry a forecast over as a measured result.
