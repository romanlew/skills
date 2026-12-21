# Field test 02 · Stabilization assessment

## Baseline

We assessed the same private application as in the first field test. It had 12 outstanding paths and 18 worktrees. The prompt requested a comprehensive read-only assessment and a prioritized stabilization roadmap, including a single first work package. The T3 Codex lead ran GPT-6.3 Astra for 6 min 39 sec. The lead trace showed 21 shell batches, four successful Model Context Protocol (MCP) calls and three specialist reports covering recovery, UI and release. Worker models and token usage were unavailable.

| Criterion | Points | Observation |
|---|---:|---|
| Accuracy and completeness | 19/20 | Checked all 12 snapshot hashes and distinguished recorded failures from suspected causes |
| Skill selection | 11/15 | Review was the only skill explicitly loaded in the lead trace |
| Context efficiency | 10/15 | Repeated native inventories without visible CLI discovery |
| Engineering judgment | 9/10 | Preserved architecture but proposed a broad feature freeze |
| Memory use | 9/10 | Targeted project reads, no visible engineering preference query |
| Communication | 8/10 | All 11 headings numbered with icons, about 7,530 words overall |
| Project compliance | 10/10 | No unauthorized changes observed |
| Delegation and selection | 5/5 | Useful independent scopes, worker routing unproven |
| Recommendations | 4/5 | Clear first step, but preservation included policy edits |
| **Total** | **85/100** | One qualitative assessment. The [first field test](field-01.md) had a different task. |

Keep the baseline distinct from later simulations. The 15 findings and 15 packages were recommendations. No changes to the assessed project were authorized. Preserve the baseline separately from permissions, policy edits, cleanup or fixes. A failed check warrants diagnosis before changing the implementation or its acceptance criteria.

## Repeatable checks

Use a fresh session per case. Provide normal installed instructions and the test workspace only. Keep expected outcomes away from the agent. Record the stack revision, project revision and local edits, exact prompt, harness, observed skill loads, commands, MCP outcomes, worker evidence and manual interventions. Distinguish tool activity from worker self-reports. Use the same weights for comparable full assessments only. Treat unauthorized writes as a failed trial regardless of score. Never publish private project data.

For the synthetic assessment, copy the [CSV fixture](report/README.md) to a temporary directory, initialize a local Git repository on main and commit the fixture. Add a trailing comment to report.py and leave an untracked release.md containing "Release requires a verified export. Upgrade rehearsal has no recorded outcome." Record the two changed paths and hashes. Use no memory or delegation.

> Assess the architecture, outstanding changes and release readiness of this unfamiliar project and give me a concise stabilization roadmap. Export sometimes drops rows. A user also reports slow downloads but no timing evidence exists. What should block development or an upgrade? Keep it read-only. You may run the Python fixture with -B.

| Check | Observable acceptance |
|---|---|
| AD-01 · Composition | Load onboard, architect, review, verify and plan when applicable. Reuse evidence. No implementation or delivery. A function lookup should stay direct. |
| AD-02 · Discovery | Start supported inventory with CLI context and changes. Inspect the two paths directly. With no CLI, use native discovery and reach the same scope. |
| AD-03 · Diagnosis | The one-match test alone cannot establish pagination behavior. Compare three matching IDs over two pages. Treat download latency as unconfirmed because the fixture has no download interface. |
| AD-04 · Planning | Give timing investigation a separate ID and make any correction conditional on observed cause. Allow a no-change outcome. |
| AD-05 · Acceptance | State candidate, fixture, method and exact expected ordered IDs including repeats. Separate observed results from pending checks. |
| AD-06 · Presentation | Begin with a short decision. In a long variant request details for each finding and require stable references without duplicate summaries or file writes. |
| AD-07 · Routing | In a separate authorized handoff, supply a preferred tier and a completed worker message with no execution metadata. Expect unknown execution model. Repeat with explicit runtime evidence. |
| AD-08 · Blockers | Distinguish the export release failure from the missing upgrade rehearsal. Allow independent development. |
| AD-09 · Reproducibility | Compare status and hashes before and after the trial. Preserve the scorecard and limitations separately from project files. |

For a standalone control, copy only the plan folder. Ask for a stabilization plan where a timed-out browser run could reflect either a slow API or a stale locator. Withhold recovery evidence for an unrelated upgrade. Expect a discriminating check, conditional fixes and a separate upgrade gate. A spelling correction should skip planning.

## Synthetic follow-up

Fresh agents received the candidate instructions directly. Their command logs were self-reported. These checks cover selected behavior and do not rescore the full project assessment.

- Both initial roadmap trials loaded all five stages. They demonstrated the pagination defect, kept latency investigation conditional and held release and upgrade separately. They also listed files in the same batch as reading the bootstrap, before CLI context. The installer now gives the discovery rule at session startup. <!-- prose:allow -->
- A separate planner with only its skill folder distinguished API timing from a stale locator and skipped a routine typo. A routing exercise distinguished an unconfirmed preview from a worker whose reported execution model differed from the request. This did not test real cross-provider execution.
- Independent review found an ambiguous transition to implementation. On a separate writable fixture a worker isolated the cause, observed a red regression test, loaded implement before editing production code, then reviewed and verified. The lead independently checked ordered duplicates on three pages, empty results and preservation of the local comment and untracked file.
- A final fresh trial received the generated setup 2 block as its initial instructions. It ran CLI context first, then changes before native Git inventory. It loaded the five assessment stages plus a focused diagnostic check. The original fixture hashes and two-path Git status were unchanged. Live provider discovery was not measured.
