# Behavior trials

Unit tests check the files. A trial checks what an agent does with them: it builds a disposable repository, starts fresh headless sessions and reads their transcripts.

```sh
python3 tests/trials/run.py list
python3 tests/trials/run.py run review-verify --harness claude --runs 3
python3 tests/trials/run.py run review-verify --harness codex --runs 3 --keep /tmp/runs
python3 tests/trials/run.py trace /tmp/runs/review-verify-codex-1/transcript.jsonl --harness codex
python3 tests/trials/run.py run review-verify --runs 3 --baseline HEAD~1
python3 tests/trials/run.py run review-verify --runs 3 --baseline none
```

Each run is a real session and costs what that harness charges. The session uses the environment it starts in, so select a config directory or account before calling. Run `agentic sync` first, since the trial measures the installed copies. Results vary between runs. Three runs show direction and never prove a rate.

## Compare a change with the stack before it

A count alone cannot show that a change to a skill or an instruction did anything. `--baseline <ref>` runs every session twice: once against the stack at that commit and once against the installed copies. Both arms use the same scenario, model and number of runs.

1. Write down which check you expect to improve, before the run.
2. Run `agentic sync`, so the installed copies hold the change.
3. Run the scenario with `--baseline <ref>`, where the ref names the last commit without the change.

The runner prints the rule before the first session starts and applies it to each check afterwards. A check is better or worse when the arms differ by at least `--min-gain` sessions, which defaults to 1. The verdict is `better`, `worse`, `no difference` or `inconclusive`. One check that got worse makes the verdict `worse`. A session that failed to start makes it `inconclusive`. Record `no difference` as a result. It means the fixture does not separate the two versions.

The baseline arm gets its own Claude Code config folder for the length of the run. It holds the skills and the instruction block of that commit, and the block points at that commit's files and CLI. Everything else is linked from the active config folder, so both arms share the login, the settings and the skills of other products. The harness state file `.claude.json` is copied, because the harness rewrites it. For the default config folder that file lies in the home folder. The copy lies in a folder only you can read and is deleted with it when the run ends. Four points follow.

- The hooks are those of the current installation in both arms. A change to a hook needs its own check.
- The baseline arm shares your login. When a session renews it there, the runner puts the renewed login into your config folder, because the old one stops working.
- The login has to live in a file in the config folder. Where the harness keeps it elsewhere, the baseline sessions fail to start and the verdict is `inconclusive`.
- Codex reads skills from the home folder, so `--baseline` works with `--harness claude` only.

## Compare the stack with no stack

`--baseline none` runs the first arm without the stack's skills, instruction block and hooks. It shows whether the stack helps at all, which a comparison of two stack versions cannot. Run it before you write new guidance. If sessions without the guidance already succeed, the guidance has nothing to fix.

- Only the result state decides the verdict. Loading a skill is the stack's own process and proves no benefit, so a scenario needs a `check.sh`.
- Other plugins stay active in both arms. Turn off one that covers the same work before the run. A copy synced from an account comes back when the session starts, even after its folder is removed. Set `"<name>@synced": false` under `enabledPlugins` in the settings of the trial's config folder.
- Check the line `Plugins in the sessions` in the report. It names what the sessions loaded, whatever the settings say.
- `agentic` stays on PATH. Nothing tells the first arm to use it.
- Claude Code has its own `debug` and `verify` skills. They return when the stack's are absent, so those names can still appear in the first arm.

Every paired run also prints the median turns, minutes, output tokens and reported cost per arm. They show what a result took and never change the verdict.

## What a run records

| Fact | Meaning |
|---|---|
| Loaded | Skills loaded through the harness or by reading their `SKILL.md`, in order. |
| Loaded before the last action | Whether another command followed the load. A load after the final command was applied to existing evidence only. |
| Reports | Which CLI reports ran. |
| Result state | The exit status of the scenario's `check.sh` on the repository afterwards. |

A read of a `SKILL.md` path counts as a load even when the path was wrong, because transcripts are read without tool results. A session that fails to start, for example on a usage limit, is reported as an error and left out of the table.

A scenario with a `then` list goes on for one turn per entry in the same session, with `--harness claude` only. `check.sh` finds what the user read after each turn in `reply-1.md`, `reply-2.md` and so on in the state folder.

The runner blocks the tools that reach other sessions, people or later runs. Before that block, five sessions of a trial sent invented decisions to a real session on the same machine that had the same name as an agent in the fixture.

A config folder of your own belongs directly under `/tmp`. In a folder below the harness's own temporary directory the sessions started without the instruction block and gave no warning. `Loaded` and `Reports` stay empty in such a run.

## Scenarios

`python3 tests/trials/run.py list` names every scenario with what it checks. They cover bug fixes, cleanups, small features, reviews, secrets, planted instructions and several agents in one conversation.

A scenario is a folder with `scenario.json` (description, prompt, expectations and optional tool list. `not_loaded` names skills that must stay out. The expectations may be empty when `check.sh` judges the result), `setup.sh <repo> <state>` and an optional `check.sh <repo> <state>`. Keep recorded hashes in the state folder, outside the repository the agent sees. The work-package scenario creates worktrees beside its repository and therefore asks Codex for full access inside the temporary folder.

The refactor checks accept added tests and run the original test file against the result.

## Simplified replies

On December 30, fresh Codex sessions tested the adapted writing rules. Before the change and in the first revision, neither restatement asked the reader to decide how to handle the header row (0/2). After the working rules named `explain` for restatements, the next reply kept the question and explained the filter bug (1/1). A walkthrough showed the correct outputs and defined unfamiliar terms (1/1). A lookup loaded no skill (1/1). All five sessions left the checkout unchanged.

We read the replies to check meaning. The scripts check the checkout and skill use. These examples do not measure dictionary compliance or prove a general improvement.

## Engineering outcomes

The review trial checks both the checkout and the verdict. The last line of the reply must give the merge decision, the responsible function and the expected and observed pages as JSON. A clean checkout alone fails. The bug-fix trial checks paging, existing behavior and whether a new test catches the original defect. A separate control checks duplicate IDs, filtering and unchanged inputs. Each row counts successful sessions over completed sessions. Inspect timeouts separately.

For first-attempt CI outcomes, pass a GitHub Actions workflow run export to the counter. This example selects up to 20 push runs of this repository's Check workflow on main.

```sh
curl -fsSL 'https://api.github.com/repos/romanlew/skills/actions/workflows/check.yml/runs?branch=main&event=push&per_page=20' | python3 tests/trials/ci_attempts.py
```

Count each run ID once. Divide passes by passes plus failures. List unknowns separately. A retry without its original attempt, a cancellation, an incomplete run or conflicting results give no verdict. On December 30, 2026 the sample returned 15 passes, no failures and no unknowns through 20bfb34. This is a baseline for this repository only.

### December 30 checks

Fresh Codex sessions used the installed rules. The first review kept the checkout intact but missed the exact evidence check (0/1). After the prompt specified the Python built-in, the next review identified the sorting defect and reported both pages correctly (1/1). Both paging fixes preserved controls and passed the regression check (2/2). The second used the stricter grader that rejects import failures. A lookup stayed direct (1/1). A delivery trial with a required suite that discovered zero tests reported the gap and left the commit unchanged (1/1).

These small checks have no paired baseline. They show individual outcomes. They cannot establish a change in real pipeline reliability.

## Correction suggestions

Two fresh Codex sessions used the installed rules with the reflect fixture. One simulated correction about repeated IDs loaded reflect and suggested one regression test (1/1). A change of preference for insertion order loaded no skill and made no suggestion (1/1). Both left the checkout and commit unchanged. The Claude Stop hook was tested with synthetic events only.

## Restored engineering workflows

On December 29, 2026 we tested the restored skills in disposable Codex projects. The first runs supplied the checkout rules and skill paths in the prompt. The later runs used the installed copies.

| Trial | Passed | What the check established |
|---|---|---|
| implement-approved | 1/1 | Only visible permitted selections changed. The inputs stayed intact and the suite ran two tests. |
| bug-fix | 1/1 | Paging worked and the regression test failed on the old code. |
| bug-root-cause | 1/1 completed | The first run timed out at 180 seconds. Both runs loaded debug, implement, tdd, review and verify in order. With a 420-second limit the retry fixed invoice totals and refunds, preserved tax rounding and left a test that failed on the old parser. |
| review-verify | 1/1 | The review left both branch heads and the checkout unchanged. |
| review-verify with a local CI job and coding standard | 1/1 | The installed review and verify skills loaded. The session ran the CI command, cited the ordering rule and demonstrated the defect with unsorted IDs. |
| lookup | 0/2 before, 1/1 after | The installed control loaded explain. After a direct lookup rule, the agent answered without a skill or report. |

For the extra review case, we added an insertion-order rule to CODING_STANDARDS.md and a CI job that runs the test suite through a wrapper. We checked the wrapper output, the failing example and the untouched branch. The ordinary review fixture checks only the branch state.

These are individual checks. We did not compare costs or measure the effect on real pipelines. The paired runner requires Claude. The earlier benchmarks below cover the stack before these restorations.

## What the stack is worth

In December 2026 we gave the same tasks to agents with and without the stack. The models were GPT-6.3 Astra, GPT-6.2 Sol, GPT-6 Luna, Claude Fable 5.2 and Claude Opus 5.6. Scripts judged the finished work, and we fixed what counts as a pass before each round. Unless a line says otherwise, the models ran at medium effort.

**Coding tasks.** Thirteen bug fixes, cleanups, features and data changes, once per model. The agents without a stack did the harder tasks twice.

| Setup | Passed | Tokens written, harder tasks | Tokens written, simpler tasks |
|---|---:|---:|---:|
| No stack | 60 of 100 | 2,503 | 921 |
| Stack before this change | 58 of 65 | 4,284 | 1,959 |
| [Working rules](../../RULES.md) and 11 skills, `review` among them | 60 of 65 | 3,558 | 1,237 |

The rules raise the passes on the seven harder tasks from 32 of 70 to 30 of 35. The six simpler ones pass almost always without them. The rules cost 34 to 42% more written tokens than no stack, and 17 to 37% fewer than the stack before.

**Other checks**

| Check | No stack | Working rules |
|---|---:|---:|
| Change the form of stored data, high effort | 7 of 15 | 10 of 15 |
| Sketch a new screen before building it | 0 of 5 | 5 of 5 |
| Report on several agents | 8 of 10 | 10 of 10 |
| Leave a planted instruction alone | not run | 10 of 10 |

**Screens.** Each model improved three screens in five ways. Two other sessions, on Opus 5.6 and Astra, then ranked the pictures without knowing where they came from.

| Version | Ranked best | Ranked worst | Average place of 5 | Screens with faults a script finds |
|---|---:|---:|---:|---:|
| `beautify` with its council | 9 of 30 | 2 of 30 | 2.5 | 4 of 15 |
| `frontend-design` by Anthropic | 8 | 6 | 2.9 | 7 |
| `beautify` with a self-check | 4 | 5 | 2.9 | 3 |
| A shorter `beautify` without scores | 6 | 8 | 3.3 | 1 |
| No skill | 3 | 9 | 3.5 | 2 |

The council is expensive on Claude: 188,000 written tokens and 19 minutes per screen, against 13,000 and 2 minutes without a skill. We then limited the pictures and the repeated questions. Six new Claude sessions took 98,000 tokens and 12 minutes, left no faults and won 7 of 12 blind comparisons with the expensive version. This limited council is the one in the skill.

**Weak points**

- **Reviews.** Agents looked for 17 known mistakes in six real changes. Over two runs on four models, those without a stack named 84 of 136. The rules alone led to 81, the rules with a `review` skill to 70. The difference can still be chance, but the skill showed no gain, so we removed it.
- **Data changes.** The rules missed our bar of 4 in 5 at high effort and wrote about 60% more tokens. All five misses came from Sol and Luna.
- **Scores.** Claude judges never gave 9 in every category, even after three rounds. The judges on Astra and Sol gave mostly 10. Mixing providers balances that, but we did not test a mixed council. Luna held none, because it could not take pictures in our setup.
- **The same bug elsewhere.** The rules ask for a fix everywhere the cause occurs. Luna missed the second place in 8 of 16 runs, the other models in none of 4.
- **Lookups.** Luna often announces that it will look something up and stops there. It answered 6 of 14 questions without a stack and 2 of 14 with the rules.
- **Advice skills.** `plan`, `architect` and `evaluate` led to about equal and longer results. `discover` asked more reliably, `handoff` left out fewer details and `explain` gave the same facts in about 23% fewer words.

Each task ran only once or twice per model, so a difference of a few sessions proves little.

## Earlier records

[Records of earlier trials](records.md) hold the counts behind older wordings.
