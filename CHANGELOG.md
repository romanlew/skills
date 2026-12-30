# Release notes

## Unreleased

- Replies, progress updates, questions, explanations and documents now follow [adapted ASD-STE100](WRITING.md#how-we-adapt-asd-ste100). The existing reply layout stays in place.

- Code changes require separate correctness and standards verdicts. The [local gate](docs/cli.md#local-quality-gate) runs explicit checks before delivery. [Trials](tests/trials/README.md) now score detected defects, preserved behavior and first-attempt CI outcomes separately.

- After a correction, [reflect](docs/reflect.md) can suggest one way to prevent a repeat. Applying or saving it requires approval.

- Code changes now use [implement](docs/implement.md), [tdd](docs/tdd.md), [review](docs/review.md) and [verify](docs/verify.md). Start unexplained failures with [debug](docs/debug.md). Review covers both project standards and requested behavior. Verification checks the final build against CI.
- [One page of working rules](RULES.md) replaces the startup instructions and the communication standard. The installer writes its text into your global agent instructions, so a session no longer opens two long files first. Naming a route and running `agentic context` first are gone.
- `refactor` and `onboard` stay retired. Pin current behavior before cleanup.
- In [Beautify](docs/beautify.md) a council of four other agents scores the rendered screen. Every category needs 9 out of 10 before you see a mockup or the screen counts as finished. The skill also has concrete design rules, and compares with other products before a large redesign. The other skills are shorter.
- The guard hook no longer checks routes or suggests a model at the end of a turn. The command guard, the commit scan and the reflect hint stay.
- Update with `agentic sync` or by repeating the installation. Retired skills move to the backup folder. Sync and uninstall leave personal copies of restored skills in place when their descriptions differ. Links that pointed to the moved copies are removed. If your own instructions point to `BOOTSTRAP.md` or `COMMUNICATION.md`, remove those lines.
- One command [installs the entire stack](README.md#entire-stack) without a checkout: the skills, the shared rules and the CLI. It asks once, and running it again updates everything. The README says what an install of only the skills leaves out.
- When you coordinate [several agents](DELEGATION.md#talk-to-the-user-and-to-each-other), every question names its agent, reports stay apart from what the coordinator checked and a bare status message gets one line. The [delegation policy](DELEGATION.md#who-does-the-work) says when an existing agent, a new worker or the coordinator does the work. A status message between agents needs no reply.
- [Behavior trials](tests/trials/README.md) can hold a conversation of several turns and can no longer send messages to your other sessions.
- [Behavior trials](tests/trials/README.md#compare-the-stack-with-no-stack) can compare the stack with no stack through `--baseline none`. Paired runs also report turns, time, output tokens and cost. Every Claude Code run names the plugins its sessions loaded.
- A paired trial no longer logs you out of Claude Code when one of its sessions renews the login.
- On Claude, the standard and deep [worker tiers](DELEGATION.md#session-leads-and-worker-tiers) use Opus 5.6.
- [Evaluate](docs/evaluate.md) ranks improvements and includes a category scorecard by default. It shows where evidence is missing and which checks to repeat after a change.
- Session audits for agents use `agentic reflect --summary` to omit transcript text. Review and delivery use local scans and withhold sensitive findings.
- The skills name no outside program, so a skill installed alone points to nothing that is missing.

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

- [Install all the skills](README.md#install) to build the agreed feature with implement and check the result with verify.
- Use `review` to find problems and [handoff](docs/handoff.md) to leave a record for the next session.
- The optional [CLI](docs/cli.md) summarizes project changes, records checks and scans outgoing commits for possible secrets.

Setup 3 copies only the skills. Setup 2 also changes global instructions for the selected agents across all projects. Skill selection varies by agent and model. The command guard hook is available for Claude Code.

### Tell us how it went

[Share a first impression](https://github.com/romanlew/skills/issues/new?title=Trying%20discover&body=Agent%20and%20model%3A%20%0A%0ATask%20in%20general%20terms%3A%20%0A%0AWhich%20question%20changed%20your%20plan%3F%20%0A%0AWhat%20did%20it%20miss%20or%20ask%20unnecessarily%3F%20). Which question changed your plan? What did the agent miss or ask unnecessarily? Leave out private details and use [private reporting](SECURITY.md) for security issues.
