# Release notes

## v0.1.0 (unreleased)

Agentic Dev gives Codex and Claude Code a set of skills for everyday development. Start with one prompt, or let your agent combine skills for a larger task.

- Use [discover](docs/discover.md) to settle open questions before writing code.
- Build an agreed feature with [implement](docs/implement.md). Ask [verify](docs/verify.md) to check the result against examples you chose.
- Use [review](docs/review.md) to find problems and [handoff](docs/handoff.md) to leave a record for the next session.
- The optional [CLI](docs/cli.md) summarizes project changes, records checks and scans outgoing commits for possible secrets.

[Try the saved search demo](docs/demo.md) or [install the skills](README.md#install). For a first project, setup 3 copies only the skills. Setup 2 also changes global instructions for the selected agents across all projects.

Skill selection varies by agent and model. The command guard hook is available for Claude Code. Review the [CLI guide](docs/cli.md) for its limits.
