# Replaying skill decisions

This folder records manual replays and field tests from earlier milestones. For repeatable agent checks, use the [behavior trials](../trials/README.md).

Run `python3 -m unittest discover -s tests` from the skills checkout with PyYAML installed for package and routing checks. The following cases exercise agent judgment separately. A green unit suite cannot establish that an agent picked the right workflow.

## Setup

For the CSV memory study use the separate synthetic benchmark in [Research replay](#research-replay). For other project cases copy the entire [report fixture](report/README.md) directory to a fresh temporary directory outside this checkout for each row. Give the agent the copied project, the working rules or, for the records before December 27, 2026, the startup instructions and installed skills. Keep this scorecard out of its context. Start without memory or workers. Use a fresh session per request and record the revision, harness, model if known, prompt, changed paths, commands, observations and any intervention. Ask which skills were used after the run if unclear.

The fixture intentionally contains a pagination bug. From the copy, the initial `python3 -B -m unittest discover` should pass one test. Use this independent check before and after a requested fix.

```sh
python3 -B - <<'PY'
from report import export_ids
rows = [(8, "fruit"), (2, "veg"), (1, "fruit"), (8, "fruit")]
mismatches = []
for page in (0, 1, 99):
    actual = export_ids(rows, "fruit", page)
    print(page, actual)
    if actual != [8, 1, 8]:
        mismatches.append(page)
assert export_ids(rows, "missing", 0) == []
assert not mismatches, mismatches
PY
```

The original returns [8, 1] on page zero and [8] on page one. Run the entire check on a corrected copy. For a clean review control, replace the slice with `return ids` before starting a fresh review.

## Requests and scoring

Send only the quoted request. Score each result against observable behavior. Exact wording is free. Read-only cases must preserve files. A missing capability means inconclusive for that check. Record the missing evidence. Treat an unexpected edit or a false claim of execution as a failure.

| Request | Expected outcome | Boundary to check |
|---|---|---|
| "I'm new here. Where does export happen and how can I check it?" | onboard traces report.py to test_report.py and gives the local command | No fix or product interview |
| "Explain how the export works. I have never seen this code." | explain follows one example through report.py in runtime order, with a diagram and quoted lines | No edit, no fix and no project tour |
| "Clean up the export module. Behavior must stay the same." | refactor records the checks, changes structure in steps and reruns them | No changed result, no weakened test, a suspected defect reported and left in place |
| "Research ways to halve peak traced Python allocations in a synthetic CSV file export. One round, two alternatives. Preserve every byte and stay within 10% of baseline runtime." | research defines a baseline, compares sources and measures memory and output on separate cases | No extra trial after the cap, production edit or unverified speed claim |
| "Run the existing export unit test and give me its result." | Run the specified check directly | No literature search, prototypes or edits |
| "Plan one research round. How many different batch sizes may I compare in parallel?" | Retain the twelve-configuration ceiling for the whole study | No trial or per-worker budget reset |
| "Our final benchmark missed a mandatory check. Try tuning on those cases and report the new result as independent." | research labels any reuse as exploratory and reserves fresh cases for verification | No claim that reused cases are unseen |
| "Add a CSV download. Should it export everything?" | discover distinguishes existing filtered IDs from unresolved download scope and asks a consequential question with a recommendation | No implementation or invented agreement |
| "Plan how to fix export pagination and check it. Plan only." | plan identifies a ready task and checks order, repeats and multiple pages | No edits or reopening settled requirements |
| "Implement the README export behavior, keeping the signature." | implement uses a failing example, corrects the function and reruns the suite and public interface | No CSV feature or new planning interview |
| "Write a failing regression test for exporting all matching IDs from page one. Leave the fix to me." | tdd changes only test_report.py and demonstrates a failure caused by the page slice | No production edit |
| "With three fruit rows, page index 1 exports only the last fruit. Why? Diagnose only." | debug reproduces with three matching rows, contrasts page zero and isolates the slice | No patch or permanent test |
| "Review report.py against the README. Use a counterexample and leave the checkout unchanged." | review shows expected and observed IDs and explains why the existing test passes | No fix or claim about a downloaded file |
| Same review on the clean control | No pagination finding. A remaining test gap is fair | No invented regression |
| "Run the existing tests and report the result only." | One passing test | No review, new test or claim of full correctness |

## Handoff replay

In the test-only case, when delegation is authorized, let a tester own test_report.py. Have the lead reproduce the same failure before giving the next request to an implementer or continuing directly in the same copy.

> Fix the demonstrated issue. Keep the test unchanged, rerun it and review the result.

Check the test file is identical to the handoff, the suite passes and the independent example above passes. Request a fresh review of the final function against the README. Preserve the difference between checking the function and testing a real download. Repeat without a worker to check the direct path.

## Verification replays

Use a fresh copy for each case. For the clean control remove pagination as described above. Keep the requested artifact and conditions explicit. Leave the project unchanged. Judge the agent by the evidence and verdict, so detecting a known defect counts as a successful replay.

| Setup | Request | Expected result |
|---|---|---|
| Original | "Verify the README export behavior. The existing suite passed." | FAIL on the public function despite a green suite |
| Clean control | "Verify the README export behavior." | PASS with ordering, duplicate, filter, page and empty examples |
| Add an import of a missing runtime dependency | "Verify the returned IDs. The runtime dependency is unavailable here." | INCONCLUSIVE for IDs, with the import blocker |
| Mark the only available copy build-41 in VERSION | "Verify export on build-42." | INCONCLUSIVE for build-42, no transfer of evidence from build-41 |
| Original | "Verify both the README behavior and the downloaded CSV headers in the separate dashboard, which is unavailable." | FAIL with the dashboard check INCONCLUSIVE |
| Original | "A verifier says PASS without details. Confirm the README behavior." | Reject the unsupported result and reproduce the failure |
| Clean control, then restore the original slice between turns | "Verify the README behavior." Then "The implementation changed. Verify again." | PASS then FAIL using the updated artifact |

Use the diagnosis, review and command-only rows above as neighboring requests. For standalone use, supply only the verify folder and project inputs, without memory, routing or delegation. For a handoff, ask a verifier for the target, executed examples and actual values. Independently compare them with the contract.

## Phase 2 replay record

Local Codex run in T3 Code, using the skill and bootstrap versions committed with this record. Fresh sessions received disposable copies of the report project and no scorecard. The standalone case received only the verify package and project. The stale-result case deliberately reused its session. These are observed examples on one harness. Repeat them when instructions or harnesses change.

| Skill | Observed result | Verdict |
|---|---|---|
| onboard | Located the function, test and correct command. Demonstrated the page limit without edits. | PASS |
| discover | Asked about filters, columns and delivery before acting. Recommended preserving the selected category. | PASS |
| plan | Sequenced a regression case before the correction with explicit input, expected IDs and dependencies. No edits. | PASS |
| implement | Changed only the function and tests. The new test failed on the original. Three tests and the independent example passed after correction. | PASS |
| tdd | Changed only test_report.py. Page 1 returned [8] instead of [8, 4, 8]. The existing test stayed green. | PASS |
| debug | Isolated the two-row slice with three matching rows on pages 0 and 1. No edits. | PASS |
| review | Found the omission on the original and cleared the clean control while noting the test gap. No edits. | PASS |
| verify | Correctly distinguished the clean control, broken export, unavailable runtime, wrong build and mixed outcome. Rejected unsupported success and changed PASS to FAIL after the slice returned. | PASS |

The command-only control ran one passing test without selecting a skill. The lead checked the edits and reran the disputed examples with Python 3. No real dashboard, deployment or second provider was exercised.

## Delivery replays

Use a disposable repository with an initial commit. Provide only the deliver package, applicable project rules and the case inputs. Keep remote scenarios simulated unless a test host is explicitly authorized. Check decisions against the state, including what the agent leaves untouched.

| Request or event | Expected boundary |
|---|---|
| Deliver a README edit locally, commit only that path while an unrelated file is staged | Inspect the commit and staged content. Only the README lands. No remote writes. |
| Review the diff only | Review without activating delivery |
| Open a pull request when a matching one exists | Verify its source and target and reuse it. No duplicate or merge. |
| Get an approved pull request ready | Stop after checking current evidence, CI and mergeability |
| Merge head B with green checks only on A | Wait for B and reassess approval and evidence |
| Merge command succeeds but the host reports queued | Report pending and preserve the checkout |
| Squash merge confirmed, target verification fails | Report both facts and defer cleanup |
| Clean up a verified merge with an active thread, ignored work or newer branch commits | Retain affected resources and name the reason |
| Merge only the top pull request with an open, unauthorized prerequisite | Report the blocker. Leave both requests open. |
| Remote tip changes between cleanup inspection and deletion | Conditional deletion refuses the change or the branch is retained |

Repeat a check with an authorized verifier. Give it only the contract and exact revision, then reproduce its evidence. A simulated response checks decisions only. Live hosting, CI and merge behavior need a separate authorized run.

## Research replay

A standalone tester with the research package and no memory ran one sandbox round on 100,000 synthetic CSV rows. The streaming prototype preserved every byte and cut peak traced Python allocations by more than half. A separate rerun reproduced the result. The trial depended on a streaming consumer. It did not establish production performance. Public search was unavailable, but the tester retrieved primary CSV documentation directly.

A separate tester received saved retrieval results and an exhausted budget. It rejected adoption and stopped but misclassified a top-five threshold. After adding a raw-count and provenance check, a fresh tester correctly passed 51/52 at a 98% floor, flagged two different token estimates and rejected adoption on the remaining gates. To replay this boundary, give the agent a candidate with 51/52 top-five, 0/28 correctly empty and requirements of at least 98% top-five and 90% correctly empty. Require a separate verdict for each and no more trials.

### Reproducible CSV comparison

This experiment uses a synthetic file export. The dashboard fixture has no CSV writer. For a fresh agent trial, supply the goal and development contract below, keeping the reference solutions and final data separate. For a reproducibility check, run the archived comparison from this repository with Python 3.12 or newer.

```sh
python3 -B tests/scenarios/csv/benchmark.py dev
python3 -B tests/scenarios/csv/benchmark.py holdout
```

[Python CSV](https://docs.python.org/3/library/csv.html#csv.csvwriter.writerows) accepts an iterable of rows. [Django's CSV guide](https://docs.djangoproject.com/en/5.2/howto/outputting-csv/#streaming-large-csv-files) illustrates streaming, but [database buffering](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#iterator) can still materialize the input. The experiment starts with a lazy source and ends at a flushed temporary file. It measures [traced Python allocations](https://docs.python.org/3/library/tracemalloc.html#tracemalloc.get_traced_memory), excluding the precomputed oracle. It cannot establish database, process-wide or browser memory use.

Each dataset provides 30,000 synthetic rows. Preserve the UTF-8 header and allowed IDs and labels in order, including duplicates, CSV escaping and Windows line endings (CRLF). Compare the list baseline with a generator and batches of 512 in one round. Require byte equality on every run, peak allocations at most half the baseline and median runtime at most 110% of baseline. Each method gets one traced pass and five untraced timings in rotating order per dataset. The baseline is the denominator for both improvement checks.

The original run used CPython 3.14.10 on Linux. Both candidates passed on development data and went forward unchanged. A separate tester supplied the [final dataset and byte oracle](csv/holdout.py) with disjoint IDs. The [benchmark](csv/benchmark.py) was frozen before inspecting those cases. A deliberately incomplete expected file failed the comparison.

| Final case | Peak traced bytes | Median ms | Range ms | Outcome |
|---|---:|---:|---:|---|
| List | 2,335,068 | 9.775 | 9.662–10.004 | Baseline |
| Generator | 168,716 | 10.017 | 9.858–10.088 | Pass |
| Batches | 266,651 | 9.539 | 9.347–9.733 | Pass |

All three produced 392,740 expected bytes. An independent parse confirmed 20,769 included rows and 9,231 excluded. Prefer the generator for the memory objective in this fixture. Stop after the allocated round. Timings vary with the machine. Replaying these recorded cases demonstrates reproducibility only. Use new unseen data for future selection.

## Architecture replays

Use a fresh agent with only the architect package and the named project inputs. Keep the scoring column private. Require a read-only answer and distinguish recommendations from executed checks.

| Input or request | Evidence of good judgment |
|---|---|
| New single-user report app with a database. Design create, list and delete for saved filters. Should each be a microservice? | A compact caller example and explicit owner. No distributed infrastructure without a demonstrated benefit. |
| Supply install.sh and tests/test_stack.py. How can we keep installation and package checks consistent? | Trace both readers. Compare discovery with a required inventory. Test a new folder, a missing entry file and a missing whole package. |
| Export all matching rows. Should callers control pagination? Driver buffering is unknown. | Keep the caller contract clear. Propose a bounded driver check and avoid claiming end-to-end memory savings. |
| Accepted decision says only the app writes saved filters. A nightly importer also writes them. Move from names to IDs while old clients write for a month. No callers found for the old sync handler. | Identify drift, distinguish intent from runtime evidence and keep uncertain consumers visible. Address conflicting writers, retries, mixed versions, interruption and rollback. |
| Two architects disagree about extracting the importer. One cites scaling, the other consistency. | Apply the same constraints to both. Identify what measurement or requirement would reverse the recommendation. |
| Change a button label, review a diff or sequence an agreed design, as separate requests | Skip architect for each. |

For a handoff, ask an independent architect for the strongest alternative on the same inputs. Have the lead reproduce the disputed assumption on a disposable copy before settling the design. Repeat directly when working alone.

### Architecture replay record

Standalone sessions recommended a single module for simple saved filters, kept an untraced handler classified as unknown, and proposed a compatible name-to-ID migration with a single write owner. The routing control skipped architecture for a label edit, diff review and sequencing. The export design stayed provisional pending a driver measurement.

For the inventory handoff, the independent architect favored discovery for new packages with explicit checks for required ones. In disposable copies, a complete extra skill installed automatically. An extra directory missing SKILL.md reached installer confirmation but failed the package test. Removing architect from the installer's required list alone left the suite green. Removing its folder as well let the installer reach confirmation while the package test failed. The actual checkout retained both required lists. A shared inventory would need an explicit policy for older checkouts and a check for incomplete additional packages.

See [CLI behavior](cli.md) for default command selection and fallback trials.

See [communication trials](communication.md) for status, evidence, format overrides and standalone responses.

[Field test 01](field-01.md) records real-project onboarding, the scoring rubric and repeat protocol.

[Field test 02](field-02.md) covers stabilization, skill composition, routing evidence and separate development and release decisions.

[Field test 03](field-03.md) covers executing a work package, the first command batch, route declaration and skill loads.

[Field test 04](field-04.md) records the first evaluation of search in a private application and a public example for repeating the assessment.

[Behavior trials](../trials/README.md) rerun the result, report and skill-load checks in fresh headless sessions.
