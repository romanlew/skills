# Maintaining Agentic Dev

Read [AGENDA.md](AGENDA.md) for milestones. [BOOTSTRAP.md](BOOTSTRAP.md) contains the portable instructions for using the skills in other projects.

## Skill format

Use one folder per skill. A minimal file at `skills/<name>/SKILL.md` looks like this.

```markdown
---
name: example-action
description: Describe the outcome and the request that should trigger this skill.
---

# Objective

State the observable outcome.

## Workflow

Identify required inputs, consequential decisions and practical fallbacks.

## Verification

Describe how to check the result and what remains uncertain if a check cannot run.
```

Match the lowercase, hyphenated name to the folder. When you remove or rename a skill, add the old name to [retired.txt](retired.txt), so `agentic sync` clears installed copies. Add relative references, scripts or templates only when the workflow uses them. Specify output details when the task needs a particular report.

Write skills, guides and instructions to the [writing standard](WRITING.md) and run `agentic prose` on what you changed. For each new or changed skill, maintain its reader guide in `docs/<name>.md` and its [index entry](docs/README.md). Include a plain-text process diagram, a realistic example, the handoff or completion check and a link to the agent instructions. Mark designs pending until the skill exists. Keep guides independent of runtime skill loading.

When delegation helps, describe the optional role, bounded subtask and evidence expected in the skill. Keep a direct path for standalone use. Follow [the shared policy](DELEGATION.md) for role definitions, limits, model resolution and adapters. Test both a useful handoff and a single-agent case. Run `python3 -m unittest discover -s tests` after changing routing. The [CI job](.github/workflows/check.yml) runs the same tests, `agentic skills validate` and `agentic prose --all` on each push and request. After changing the startup block, bootstrap routes or a skill handoff, run the matching [behavior trial](tests/trials/README.md) and record the counts. Use `--baseline <ref>` to compare the change with the stack before it.

## Acceptance checks

1. **Model independence.** Remove assumptions about model IDs and reasoning settings.
2. **Harness independence.** Describe operations in portable language. Keep vendor-specific setup outside the skill. Name no `agentic` command in a skill. List it in the [bootstrap list](BOOTSTRAP.md#default-tool-usage), so a skill installed alone points to no outside program.
3. **Capability awareness.** Explain how to proceed without optional tools or delegation. Identify any genuinely required capability.
4. **Self-containment.** Run the skill from its own folder with project inputs and no memory connection. Check that every referenced resource resolves.
5. **Verification.** Try a representative request and a nearby request that should not activate the skill. Verify the observable result and run any changed scripts.

Keep personal preferences out of shared instructions. Use an optional memory service only when permitted. Keep project commands and conventions in each target repository.
