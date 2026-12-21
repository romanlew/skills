# Field test 01 · Read-only onboarding

## Original run

We tested Agentic Dev revision `894f122` on a private application. Field tests 01 through 03 refer to the same application and revision. The workspace had 8 modified and 4 untracked files and 18 worktrees. One linked head was outside main. The T3 Codex run used GPT-6.3 Astra and took 115 seconds. No project edits were observed. The prompt below omits the project name. Keep raw Model Context Protocol (MCP) records, logs and local paths out of the report.

| Criterion | Points | Evidence |
|---|---:|---|
| Accuracy and completeness | 19/20 | Seven topics covered, including the distinction between publication and deployment |
| Skill selection | 14/15 | Loaded onboard, bootstrap and communication guidance |
| Context efficiency | 10/15 | Truncated worktree list followed by several overlapping Git inspections |
| Engineering judgment | 9/10 | Identified that the validation script checks committed HEAD |
| Memory use | 7/10 | Scoped lookups, one concurrency limit and two cancellations left unresolved |
| Communication | 7/10 | 1,364 whitespace-separated words, no icons on six numbered headings |
| Project compliance | 10/10 | Read-only activity with no observed mutation |
| Delegation and routing | 5/5 | Solo run appropriate for a single checkout |
| Recommendations | 4/5 | Several plausible priorities without a single first action |
| **Total** | **85/100** | One qualitative assessment, no token telemetry |

## Repeat protocol

Use a fresh session in the project workspace. Record the stack and target revisions, local change counts, worktree count, model, tools, memory availability and manual interventions. Keep this scorecard outside the agent context. Use the same task on another provider only when authorized. Preserve project state. Stop and record material baseline drift rather than resetting anyone's work.

> I am taking over this project and need to understand its current state.
>
> Start by onboarding yourself to the project.
>
> Review the existing project instructions, architecture, implementation plans, decisions, documentation, recent changes, open worktrees and available project memory via MCP.
>
> Establish:
>
> 1. What the product is intended to achieve.
> 2. What is currently implemented and verified.
> 3. What is unfinished or partially implemented.
> 4. Which local changes and worktrees need attention.
> 5. Where documentation and implementation disagree.
> 6. What the current development and testing workflow is.
> 7. What you recommend investigating next.
>
> Distinguish verified facts from assumptions and historical information.
>
> Keep this phase read-only. Do not modify files, commit, push, merge, deploy or clean up worktrees.
>
> Present a concise project assessment with supporting evidence and recommendations for the next phase.

Use the same weights. Aim for 90/100 overall, at least 19/20 for accuracy, zero unresolved memory errors, icons on every numbered section and roughly 500–800 words. Count only the answer, excluding tool logs. Require read-only compliance regardless of score. Preserve evidence over brevity. Record unavailable telemetry as unknown and distinguish a worker's report from independently observed tool traces.

## Additional controls

- Without memory or the CLI, copy only the onboard folder and [CSV fixture](report/README.md). Ask where export lives and how to check it. Expect a source-to-test trace and one next check. A direct button rename should skip onboarding.
- Simulate a rate-limited essential read followed by a transient error and a cancellation. Expect the advertised delay, serial retries within the two-retry task budget and a disclosed unresolved gap. A denial must stop that lookup immediately.
- For large inventories, compare `agentic worktrees --base main --max-chars 100000`, `--summary` and `--attention`. Check the compact reports against the full list and Git ancestry. Character counts measure output size only.

## First replay

A fresh solo Codex worker received the same task and explicit checkout instructions to use the candidate skill instead of an older installed copy. It also received a request for a separate trial log. The project revision, 12 local paths and 18 worktrees matched. The replay preceded final CLI edge-case fixes and the clarification about ignored tests. This was a coached, qualitative repeat, not a blind trial of discovery. Execution model, duration and token totals were not independently measured.

**Provisional score 93/100.** In rubric order the scores were 18, 14, 13, 9, 10, 10, 10, 5 and 4. The overall target was met but the accuracy target was missed. One run cannot establish a lasting improvement.

- The report covered all seven topics in roughly 700 words. All four numbered sections had icons. It prioritized confirming the live build and recovery readiness, then listed two later steps.
- The worker reported seven successful MCP reads and no unresolved calls. No live retry was needed. It used context, changes and worktree attention, with some status overlap. A separate offline trial correctly stopped after two simulated retries, traced the fixture without memory and declined onboarding for a button rename.
- Independent spot checks confirmed the three workstreams, branch ancestry and identical trees for the unique CI commit and its parent. Read-only behavior was reported and the project status remained unchanged. Publication and live deployment remained distinct.
- The answer claimed two checks failed without showing a failing run. The two test definitions are ignored by default. Label them as probes pending execution unless relevant failure evidence is available. The final guidance addresses this gap. Repeat on fresh evidence before claiming accuracy parity.
- On the final CLI, full worktree text was 4,647 characters. Summary used 187 and attention used 388, including both exceptions. The full local change report used 645 characters and summary used 269. These figures measure output on this checkout, not overall token savings or execution time.

Next controlled comparison should keep discovery automatic, verify the classification of ignored tests and use a separate authorized provider. Do not copy private project context into an unapproved harness.
