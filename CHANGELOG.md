# Release notes

## Unreleased

- One command [installs the entire stack](README.md#entire-stack) without a checkout: the skills, the shared rules and the CLI. It asks once, and running it again updates everything. The README says what an install of only the skills leaves out.
- When you coordinate [several agents](COMMUNICATION.md#several-agents), every question names its agent, reports stay apart from what the coordinator checked and a bare status message gets one line. The [delegation policy](DELEGATION.md#who-does-the-work) says when an existing agent, a new worker or the coordinator does the work. A status message between agents needs no reply.
- [Behavior trials](tests/trials/README.md) can hold a conversation of several turns and can no longer send messages to your other sessions.
- [Behavior trials](tests/trials/README.md#compare-the-stack-with-no-stack) can compare the stack with no stack through `--baseline none`. Paired runs also report turns, time, output tokens and cost. Every Claude Code run names the plugins its sessions loaded.
- The startup instructions ask for a route on every bug, failed check or unexplained result, also when it looks easy. [Debug](docs/debug.md) says the same in its description. Run `agentic sync` or repeat the installation to update them.
- The skills no longer name the `agentic` CLI, so a skill installed alone points to no outside program. With the full setup, [BOOTSTRAP.md](BOOTSTRAP.md#default-tool-usage) lists the reports for each skill.
- On Claude, the standard and deep [worker tiers](DELEGATION.md#session-leads-and-worker-tiers) and the model advice use Opus 5.6.
- [Evaluate](docs/evaluate.md) ranks improvements and includes a category scorecard by default. It shows where evidence is missing and which checks to repeat after a change.
- [Beautify](docs/beautify.md) compares substantial redesigns with similar tools. It requires a forecast of at least 9/10 in each applicable category before mockups and checks the actual result after implementation.
- [Implement](docs/implement.md) walks through consequential scenarios before coding. You can accept all recommendations or override individual decisions.
- The [engineering principles](BOOTSTRAP.md#engineering-principles) now guide the whole stack. Existing workflows cover smaller alternatives, measured improvements, upgrades, release preparation and resuming unfinished work.
- Session audits for agents use `agentic reflect --summary` to omit transcript text. Review and delivery use local scans and withhold sensitive findings.

## v0.1.0 (2026-12-21)

Agentic Dev brings 15 skills to Codex and Claude Code. Use one by name or combine them to take a feature from an open question to a tested change.

### Try discover

If someone opens a shared search tomorrow, should they see yesterday's results or a fresh search? The answer changes what you store and what you test. The [saved search demo](docs/demo.md) shows how to test the live search.

To try one skill, run the command for your agent in a scratch project with Git, Node.js 22.20.0 or newer and `npx`. These commands copy the latest `discover` skill into the project and can replace a skill with the same name.

**Codex**

```sh
npx -y skills@1.11.0 add romanlew/skills --skill discover -a codex --copy -y
```

**Claude Code**

```sh
npx -y skills@1.11.0 add romanlew/skills --skill discover -a claude-code --copy -y
```

Start a fresh session in that project and try this prompt.

> Use discover to help me design saved searches for my team. Ask about decisions that change what we build. Stop before writing code.

Look for a question that changes your design and an example you could turn into a test.

### Explore the full set

- [Install all the skills](README.md#install) to build the agreed feature with [implement](docs/implement.md) and check the result with [verify](docs/verify.md).
- Use [review](docs/review.md) to find problems and [handoff](docs/handoff.md) to leave a record for the next session.
- The optional [CLI](docs/cli.md) summarizes project changes, records checks and scans outgoing commits for possible secrets.

Setup 3 copies only the skills. Setup 2 also changes global instructions for the selected agents across all projects. Skill selection varies by agent and model. The command guard hook is available for Claude Code.

### Tell us how it went

[Share a first impression](https://github.com/romanlew/skills/issues/new?title=Trying%20discover&body=Agent%20and%20model%3A%20%0A%0ATask%20in%20general%20terms%3A%20%0A%0AWhich%20question%20changed%20your%20plan%3F%20%0A%0AWhat%20did%20it%20miss%20or%20ask%20unnecessarily%3F%20). Which question changed your plan? What did the agent miss or ask unnecessarily? Leave out private details and use [private reporting](SECURITY.md) for security issues.
