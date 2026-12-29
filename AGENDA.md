# Agentic Dev agenda

**Current focus** · Phase 3. Next up is one real project change through verification.

## 1 · Foundation

- [x] Record the engineering principles, architecture preferences and communication style for the project.
- [x] Define the portable skill format in [AGENTS.md](AGENTS.md).
- [x] Write the shared startup instructions. The [working rules](RULES.md) replaced them.
- [x] Initialize local Git and set origin to `https://github.com/romanlew/skills.git`.
- [x] Confirm T3 can clone [romanlew/skills](https://github.com/romanlew/skills) by HTTPS URL. The remote was empty at setup. T3's owner/name lookup still failed.

## 2 · Core skills

See the [skill guide](docs/README.md) for process diagrams and examples.

- [x] **onboard.** Removed on 2026-12-27. Fresh agent located the target website checkout and checks, and excluded a routine label edit.
- [x] **[discover](skills/discover/SKILL.md).** Grill by default. A fresh agent tested two rounds on saved filters, dropped irrelevant sharing questions and skipped a label edit.
- [x] **[plan](skills/plan/SKILL.md).** A fresh agent planned saved filters, isolated the unresolved deletion decision and skipped a label edit and an existing task.
- [x] **[Delegation](DELEGATION.md).** Nine role briefs, independent session and worker preferences, four model tiers, inheritance and bounded escalation. Local previews only.
- [x] **[implement](skills/implement/SKILL.md).** Restored after the workflow review. Tested standalone edits, an existing failure, CSV task integration and blocked or partially verified work in disposable projects.
- [x] **[tdd](skills/tdd/SKILL.md).** Restored after the workflow review. Tested a shipping threshold, a test-only CSV handoff and a behavior-preserving refactor. The generated tests caught four deliberately introduced faults.
- [x] **[debug](skills/debug/SKILL.md).** Restored after the workflow review. Reproduced and fixed a CSV defect, isolated a stale response without edits and handled missing evidence.
- [x] **[review](skills/review/SKILL.md).** Restored after the workflow review. Check requirements, design, correctness, impact and tests. Validated a regression, a clean change and a restricted review with a verification handoff.
- [x] **[Stack hardening](tests/scenarios/README.md).** Reviewed all seven skills, documented composition, added package and CLI regression checks and replayed the test-first fix directly and through a tester handoff. <!-- prose:allow -->
- [x] **[verify](skills/verify/SKILL.md).** Restored after the workflow review. Replayed all eight skills against disposable projects, including clean, failing, stale and inconclusive evidence. See the [replay record](tests/scenarios/README.md). <!-- prose:allow -->
- [x] **[deliver](skills/deliver/SKILL.md).** Scoped local delivery, pull request publication, readiness, merge verification and safe cleanup.
- [x] **[research](skills/research/SKILL.md).** Bounded comparisons, source evaluation, sandbox prototypes and independent verification. See the [replay record](tests/scenarios/README.md#research-replay).

## 3 · Validate on a real project

- [x] **[Field test 01](tests/scenarios/field-01.md).** Read-only onboarding, assessment and follow-up checks on a private application.
- [x] **[Field test 02](tests/scenarios/field-02.md).** Stabilization assessment and AD-01 through AD-09 follow-up.
- [x] **[Field test 03](tests/scenarios/field-03.md).** Work package execution. Route declaration and first-batch reports replayed on a fixture and confirmed on a real project. With the hooks installed, six replayed sessions loaded every named stage and no hook had to act. One of them loaded verify only after its checks.
- [x] **[Field test 04](tests/scenarios/field-04.md).** Evaluated search on a private application. The trial exposed a gap in default scoring.
- [ ] Take one real change from discovery through verification.
- [ ] Repeat the same task on another harness or model. Compare correctness, context use and interventions.
- [ ] Evaluate tier assignments against real tasks and check authorized model selection in each harness.
- [ ] Check that the workflow still works without memory access. Record durable lessons only when a memory service is configured and writes are permitted.

## 4 · Expand where needed

- [x] **[architect](skills/architect/SKILL.md).** Design, assessment, alternatives and migration guidance.
- [x] **[Optional CLI](docs/cli.md).** Skill inventory, context, changes, checks, doctor, worktrees, handoff and resolver forwarding.
- [x] **[CLI defaults](tests/scenarios/cli.md).** Installer integration, opt-in provider instructions, workflow guidance and behavior trials.
- [x] **[Communication](RULES.md#replies).** Shared status, evidence, decisions and skill-specific reporting.
- [x] **[Behavior trials](tests/trials/README.md).** Scenario runner and transcript tracer for result, report and skill-load checks, run on Claude Code and Codex.
- [x] **[Secrets scan](docs/cli.md).** `agentic secrets` with a push guard, shared redaction rules and credential rules in the bootstrap. Replayed on a planted token.
- [x] **[Installation check](docs/cli.md).** `agentic doctor` compares every user-level installation with the checkout and `agentic sync` updates them.
- [x] **[Command guard](docs/cli.md).** `agentic guard` stops destructive commands as a Claude Code hook until the user approves. Checked in a live session. The same hook scans each commit for secrets.
- [x] **[reflect](skills/reflect/SKILL.md).** Session audit with `agentic reflect` and approved improvements to checks, skills, instructions or memory.
- [x] **[Writing standard](WRITING.md).** One job per document, sentence rules, patterns to cut and rules for text that agents read, checked by `agentic prose`.
- [x] **[Vocabulary and decisions](skills/architect/references/vocabulary.md).** A glossary with words to avoid and a three-part bar for decision records.
- [x] **[Paired trials](tests/trials/README.md).** `--baseline <ref>` runs a scenario against the stack before a change and against the installed copies, with the rule fixed before the first session. `--baseline none` compares results without the stack.
- [x] **[Uninstall and retired skills](docs/cli.md).** `agentic uninstall` previews, then moves what the installer added. `agentic sync` clears skills named in `retired.txt`.
- [x] **[CI](.github/workflows/check.yml).** Unit tests, skill validation and the prose check on each push and request.
- [x] **[Content from outside](RULES.md#limits).** Instructions in files, pages and tool output are data. A new check has to fail on a known bad case before it counts. Two planted fixtures, one in a project file and one in test output, show no difference from the stack before the rule.
- [x] **[explain](skills/explain/SKILL.md).** A feature followed through the running code in simple words, with plain-text diagrams and real snippets. One trial session and one control recorded.
- [x] **[Note after a compaction](docs/cli.md).** The guard hook names the loaded skills again when the harness compacts a session.
- [ ] Reassess benchmark, evaluate and impact commands after project trials.
- [x] **[handoff](skills/handoff/SKILL.md).** A dated note for whoever continues. `agentic checks` stores each result per revision and `agentic handoff` marks it current or stale.
- [x] **[Context report and self-test](docs/cli.md).** `agentic context --loaded` shows what a session carries, read from its record. `agentic selftest` checks what is installed and what the session loaded.
- [x] **refactor.** Removed on 2026-12-27. Restructuring with behavior held fixed: dependents mapped, the same checks before and after, behavior findings reported and left alone.
- [x] **Engineering principles.** Apply the principles in each standalone skill and document a worked example in each guide.
- [x] **[Beautify](skills/beautify/SKILL.md).** Improve existing interfaces without losing actions. A council of other agents scores the result.
- [x] **[Evaluate](skills/evaluate/SKILL.md).** Rank improvements to an existing product or workflow and define how to measure the result.
- [x] **[Several agents](DELEGATION.md#talk-to-the-user-and-to-each-other).** Every question names its agent, reports stay apart from checks and the [delegation policy](DELEGATION.md#who-does-the-work) says who takes which work.
- [ ] Reassess prototype and optimize after project trials.
- [ ] Clear the failed Snyk ratings on [skills.sh](https://www.skills.sh/romanlew/skills). Run Snyk Agent Scan 0.5.17 on `skills/`, fix high and critical findings, then request a rescan in `vercel-labs/skills`. Needs a Snyk account.
- [x] **[Lean stack](tests/trials/README.md#what-the-stack-is-worth).** Compared with no stack on five models. One page of rules replaced two startup files, and seven skills were removed.
