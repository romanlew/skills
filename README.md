# Agentic Dev

[![View Agentic Dev on skills.sh](https://img.shields.io/badge/skills.sh-view_skills-111111)](https://skills.sh/romanlew/skills)

Agentic Dev is one page of working rules and a set of skills for Codex and Claude Code. The rules make everyday work more reliable. The skills help with the jobs around it, such as shaping a feature, redesigning a screen or opening a pull request.

> **You** · Use discover to help me design saved searches. I want to share a search with my team.

The [discover](docs/discover.md) skill checks how search works in your project and asks questions that change what you build.

> **Agent** · If a teammate opens the link tomorrow, should they see today's results or a fresh search?

Your answer determines whether the app saves a list of results or the search itself. The agent turns your decisions into testable examples and waits for your go-ahead. When you're ready, ask it to build the feature.

[See how one decision changes the code and the test →](docs/demo.md)

## Install

| | What you get |
|---|---|
| **[Entire stack](#entire-stack)** (recommended) | The working rules, all skills and the `agentic` CLI |
| **[Only the skills](#only-the-skills)** | The skills you pick, without the working rules |

With the full stack, every session reads the [working rules](RULES.md). Replies, questions, updates and guides use [adapted Simplified Technical English](WRITING.md#how-we-adapt-asd-ste100). You can still request another language or format.

### Entire stack

```sh
curl -fsSL https://raw.githubusercontent.com/romanlew/skills/main/install.sh | bash
```

The [installer](install.sh) finds Codex and Claude Code, shows what it will change and asks once. It sets up the stack for all your projects and adds a marked block to your global agent instructions. You'll need Node.js 22.20.0 or newer and Python 3.10 or newer on Linux, macOS or WSL. Run the same command to [update](docs/install.md#update-an-existing-installation).

### Only the skills

Run the [skills.sh CLI](https://skills.sh/docs/cli) from your project directory. You'll need Git and Node.js with `npx`.

```sh
npx skills add romanlew/skills
```

For Claude Code, add `--agent claude-code`. To try just one skill, add `--skill discover`. Check for existing skills with the same names before installing.

Each skill works by itself this way. Your agent keeps its usual reply and writing style and gets no instructions for combining skills.

Start a fresh session in your project and try the prompt above. For one project or a setup of your own, see [more ways to install](docs/install.md#choose-each-part-yourself).

## What it does for you

Ask for a feature or fix in your own words. The working rules select the engineering skills and require separate correctness and standards reviews and [local check results](docs/cli.md#local-quality-gate) after code changes.

| Skill | Try this |
|---|---|
| **Understand and decide** | |
| [explain](docs/explain.md) | Use explain to show how results get ranked. |
| [evaluate](docs/evaluate.md) | Use evaluate to assess our report exports. What should we improve first? |
| [discover](docs/discover.md) | Use discover to decide how sharing should work. |
| [research](docs/research.md) | Use research to compare two search engines on our data. |
| [architect](docs/architect.md) | Use architect to decide which service owns saved searches. |
| [plan](docs/plan.md) | Use plan to break the feature into tasks. |
| [implement](docs/implement.md) | Add export of all filtered rows. |
| [tdd](docs/tdd.md) | Keep the first row for each duplicate ID. |
| [debug](docs/debug.md) | Why does page two repeat the last row of page one? |
| [review](docs/review.md) | Review the export change before merge. |
| [verify](docs/verify.md) | Can we ship this export fix? |
| **Improve and publish** | |
| [beautify](docs/beautify.md) | Use beautify to redesign the search page. Keep every filter. |
| [deliver](docs/deliver.md) | Use deliver to open a pull request and stop before merging. |
| **Continue and learn** | |
| [handoff](docs/handoff.md) | Use handoff to leave a note for the next developer. |
| [reflect](docs/reflect.md) | Correct a mistake for a brief suggestion or ask for a full retrospective. |

## Guides

- [Browse all skills and examples](docs/README.md)
- [Compare the ways to install](docs/install.md) or [use T3 Code](docs/install.md#use-in-t3-code)
- [Update](docs/install.md#update-an-existing-installation) or [uninstall](docs/install.md#uninstall)
- [Explore the CLI](docs/cli.md)
- [See how we test the stack and what it is worth](tests/trials/README.md#what-the-stack-is-worth)
- [Compare the source projects](docs/influences.md)

[Contribute](CONTRIBUTING.md) · [Report a security issue](SECURITY.md) · [Release notes](CHANGELOG.md)

## Acknowledgements

These projects shaped Agentic Dev.

- [Matt Pocock's skills](https://github.com/mattpocock/skills) inspired the requirements interviews, command guard and separate checks for standards and behavior.
- [Cursor's pstack](https://github.com/cursor/plugins/tree/main/pstack) inspired the writing standard and session reviews.
- [ICM Architect](https://github.com/RinDig/icm-architect) inspired testing skills in fresh sessions. <!-- prose:allow: project name -->
- [LifeOS](https://github.com/danielmiessler/LifeOS) inspired the rule that a new check must catch a known failure.

## License

[MIT](LICENSE) © 2026 Roman Lewandrowski
