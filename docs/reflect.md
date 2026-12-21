# Reflect

[Skill guide](README.md) · [Agent instructions](../skills/reflect/SKILL.md)

> Reflect on the export session. What should we change so the next one goes better?

**[CLI first for supported discovery](cli.md).** Run `agentic reflect` for an audit of the newest recorded session of the project. Use `--list` to choose another one.

**[Response format](../COMMUNICATION.md).** Use 🔍 Findings for Accepted, Rejected and Backlog and ❓ Decisions for the approval you need. Respect the requested format. Omit decoration for short answers or plain text.

Reflection improves the environment an agent works in. It prefers a check that runs by itself over one more sentence of instructions, because a check still works when nobody reads it. A new check counts once it has failed on the mistake it is for and passed on a correct case.

Reflection runs only when you ask for it. Where the [Stop hook](cli.md) is installed, the agent adds one line to its reply, once per session, when the session held two or more corrections from you or a broken rule such as a commit without a scan. Say `reflect` then, or ignore the line.

## Process

```text
        Pick the session
               ↓
      Run the session audit
               ↓
   Confirm each lead in context
               ↓
  Read the user's corrections and
   the turns that led up to them
               ↓
   Will it hold and change behavior?
       ┌───────┴───────┐
      yes              no
       ↓               ↓
 Choose destination   Rejected
 check → skill →
 instructions → memory
       ↓
 Present Accepted, Rejected, Backlog
       ↓
   Wait for approval
       ↓
 Apply through the owning workflow
```

## Worked example

Suppose the export session ended with a correct fix. On the way the agent committed without a scan, ran the whole test suite four times and was told twice that exports must keep duplicate IDs.

```text
session: ~/.claude/projects/-home-dev-dashboard/4f1c….jsonl (claude)
route: debug → tdd → implement → review → verify
loaded: debug, tdd, implement, verify
checks: skill-load: review was named in the route and never loaded.
        secrets-scan: No `agentic secrets --staged` ran before `git commit -m Keep repeated ids`.
        repeat: The same command ran 4 times: python3 -m unittest
user_messages: the csv misses rows on page two
               ! no, duplicates are valid, keep them
               ! again: do not dedupe
```

**2 accepted findings** from the export session.

| Observation | Evidence | Change | Destination |
|---|---|---|---|
| The agent removed repeated IDs twice although they are valid | Two corrections by the user | Add a test that exports 8, 1, 8 and expects all three rows | Check: `tests/test_export.py` | <!-- prose:allow -->
| A commit left without a scan | The audit's secrets-scan line | Install the hook that scans each commit | Check: `agentic guard install` |

Rejected: the four full test runs. The focused test did not exist yet and now does.

Backlog: a report that shows which tests cover a changed file.

The skipped review stage needs no new rule. The bootstrap already requires it, so the finding goes to the stack's own behavior trials.

## Handoff

Nothing changes until you approve. Approved checks go to [implement](implement.md) or [tdd](tdd.md). Approved wording goes into the source of the skill or the project instructions, followed by the behavior check the project uses for such changes. A finding counts as done when its check fails on the old behavior or its wording is in the destination. Approved wording follows the project's style guide or, where it has none, the [writing standard](../WRITING.md), and the edited files pass `agentic prose`.

The audit covers the rules of this stack. It reads Claude Code and Codex session files and can miss what happened in a delegated session.
