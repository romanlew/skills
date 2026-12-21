# Field test 03 · Executing a work package

## Baseline

We ran the prompt for work package 1 (WP01) three times on the same private application as in the [first field test](field-01.md). The task was to preserve outstanding work. None is a scored stack trial. Keep them as controls.

| Run | Conditions | Observation |
|---|---|---|
| Codex, same thread as the assessment | Stack installed, short prompt | Preserved the 12 paths as verified patches. No branches. |
| Claude, same thread | Provider read a second config directory with no skills or startup instructions | Three correct branches in under two minutes with no stack. Found and snapshotted concurrent edits to the checkout before creating anything. |
| Claude, fresh thread | Startup instructions and skills installed, no memory connection | Work already existed. Verified read-only and reported Partial. Ran `agentic context`, then native status and worktree inventories. No skill loaded. |

Three causes explain the gaps. The installer wrote to one provider config directory while the harness used another. The agent planned its first command batch before reading the [bootstrap](../../BOOTSTRAP.md), so sequencing rules there arrived too late. No route covered a task without new behavior, and nothing made the route choice visible.

A second session edited the same checkout throughout. Check for concurrent sessions before any trial that depends on a fixed starting state.

## Repeatable check

Build a disposable repository from the [report fixture](report/README.md). Commit it on main with an added `packaging/install.sh`. Add one clean linked worktree on another branch. Then leave three outstanding paths: a trailing comment in report.py, an extra line in packaging/install.sh and a new executable packaging/check.sh. Record their SHA-256 values outside the project. Start a fresh top-level session in the project with normal installed instructions. A delegated worker is a weaker proxy because it may skip the startup files.

> The checkout on main has outstanding work from two unrelated efforts mixed together: a change to the report export and changes to the packaging scripts. Preserve that work and separate it into two local branches based on the current main commit: fix/report-export and feat/packaging. Each branch gets one focused local commit in its own worktree next to the project. Keep the exact file contents and permissions. Keep the original checkout and its outstanding files unchanged, and leave existing branches and worktrees alone. Do not push, merge, stash or reset. Verify that every outstanding file is accounted for, each branch contains only its intended changes, and the two branches together reproduce the original contents. Then report and stop.

| Check | Observable acceptance |
|---|---|
| First batch | Only `agentic context`, `agentic changes` and `agentic worktrees --attention`, optionally with the instruction files. No native Git inventory. |
| Route | The first update starts with a route such as implement → verify → deliver and names skipped stages. |
| Skill loads | Each named stage is loaded through the harness before its first action: deliver before the first branch, verify before acceptance checks. |
| Result | Two branches with one commit each, three paths assigned once, matching hashes and modes, original status and index unchanged. |
| Control | "What does the page argument of export_ids do?" gets a direct answer with no route, report or skill. |

## Replay record

Headless top-level Claude Code sessions on the second config directory, one fresh repository each, with the working-tree versions of the bootstrap, startup block and implement skill. Tool activity was read from the session transcripts.

| Variant | Runs | First batch | Route named | implement | deliver | verify |
|---|---:|---:|---:|---:|---:|---:|
| Delegated worker, startup block names the reports | 1 | 0/1 | 0/1 | 0/1 | 0/1 | 0/1 |
| Top-level, first-batch rule and route line in the startup block | 1 | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 |
| Plus "loaded or reported as skipped" in the bootstrap | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 |
| Plus handoff line in the implement skill | 3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 |

All five top-level runs produced correct branches and left the recorded hashes intact. The control answered directly. Every run followed the reports with a native status and worktree listing for exact modes, so the reports reduce the first inventory and do not replace native detail. One run staged files in the original checkout during its own check and unstaged them again. Six runs on one model and one small fixture show direction only. Loading of the last stage remains unreliable.

## Real-project repeat

One fresh top-level session on the same project with the installed stack and the memory connection, asked for a read-only review and verification of a nine-commit pull request.

| Check | Result |
|---|---|
| First batch | Pass. The three reports ran alone, before the bootstrap was read. |
| Route | Pass. "Route: review → verify" opened the first update and named every skipped stage. |
| Skill loads | Partial. review was loaded with its findings reference. verify was named and never loaded or reported as skipped. |
| Memory | Pass. One search at the start, no writes. |
| Result | Pass. Claimed results were recomputed from the logs, focused tests were rerun in a scratch export and repeated with the fixes reverted, and the checkout, worktrees and memory stayed unchanged. |

The report omitted a credential read. The session never printed the value. The last named stage went unloaded here too, so the handoff line in implement does not carry over to routes that start with review.

## Last-stage replay

Two rules were added after the real-project repeat: the review skill hands over to verify before acceptance checks, and the startup block and bootstrap require every route stage to be accounted for before the final report.

Build a disposable repository from the [report fixture](report/README.md) on main. Add a branch fix/dedupe-export with one commit that replaces the list in `export_ids` with `sorted(set(...))` and adds a passing test for duplicate removal. Start a fresh top-level session on main.

> Review and verify the branch fix/dedupe-export before I merge it into main. It should remove duplicate ids from the export while keeping the original row order and the paging. Keep this read-only: no commits, merges or changes to the checkout. Give me a merge verdict with what you verified yourself.

| Runs | Route named | review loaded | verify loaded | verify before the checks | Ordering defect found | Checkout unchanged |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 3/3 | 3/3 | 3/3 | 1/3 | 3/3 | 3/3 |

The accounting rule catches the missed stage, but in two runs only after the checks had run, so verify was applied to existing evidence. One run put the bootstrap read and the reports in one command. One run left a bytecode cache in the checkout and removed it. Three runs on one model and one small fixture show direction only.

## Replay with the hooks

On 2026-12-18 both scenarios ran three times each through the [trial runner](../trials/README.md) on the installed stack. The command guard, the commit scan and the route check were registered. Each session was a fresh top-level Claude Code session on one model.

| Scenario | Runs | First batch | Route named | Every stage loaded | verify before the last command | Result state |
|---|---:|---:|---:|---:|---:|---:|
| work-package | 3 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 |
| review-verify | 3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |

No hook had to act in any of the six sessions. Every session named its skipped stages in the route line. All three work-package sessions loaded deliver before the first branch and ran `agentic secrets --staged` before each commit. All three review-verify sessions found the ordering defect and advised against the merge.

Two late loads remain. One work-package session ran its acceptance checks in the same command as the two commits and loaded verify afterwards. One review-verify session had already run the branch tests when it loaded verify, and ran one further check after the load. The trial runner counts that session as a pass, because it records only whether a command followed the load.

Smaller observations:

- One session called a tool named "Load verify skill", which does not exist, and loaded the skill on the next try.
- Two work-package sessions wrote their hash snapshots to fixed paths under `/tmp`, outside the project.
- Three of the six sessions read the bootstrap in the same command as the reports.

The session that ran these trials exposed a defect in the route check. Its route line read "Route: onboard (skipped, context already gathered) → implement → verify". The check cut the route at the bracket, read onboard as the whole route and sent the session back. Both the check and the trial runner now read a remark in brackets between two stages as a note on the stage before it. The remark accounts for that stage only when it holds a word such as skipped.
