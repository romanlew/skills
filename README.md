# Agentic Dev

[![View Agentic Dev on skills.sh](https://img.shields.io/badge/skills.sh-view_skills-111111)](https://skills.sh/romanlew/skills)

Agentic Dev is a collection of skills for Codex and Claude Code. Use them to shape a feature, build it in small steps and check that it works.

> **You** · Use discover to help me design saved searches. I want to share a search with my team.

The [discover](docs/discover.md) skill checks how search works in your project and asks questions that change what you build.

> **Agent** · If a teammate opens the link tomorrow, should they see today's results or a fresh search?

Your answer determines whether the app saves a list of results or the search itself. The agent turns your decisions into testable examples and waits for your go-ahead. When you're ready, ask [implement](docs/implement.md) to build the feature.

[See how one decision changes the code and the test →](docs/demo.md)

## Install

| | What you get |
|---|---|
| **[Entire stack](#entire-stack)** (recommended) | All skills, the rules they share and the `agentic` CLI |
| **[Only the skills](#only-the-skills)** | The skills you pick, without the shared rules |

The shared rules make the skills work as one. They say [how agents report to you](COMMUNICATION.md), [how they write](WRITING.md), [which skills to combine](BOOTSTRAP.md#choose-the-workflow) and [which agent does what](DELEGATION.md).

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

## Skills by area

**User-invoked** means you name the skill. You can try any of the prompts below.

**Model-invoked** means the agent picks a skill based on your request. For example, with the [entire stack](#entire-stack), "Build the feature we agreed on" can start `implement → tdd → review → verify`.

<details>
<summary><strong>Understand and assess existing work</strong> · onboard, explain, evaluate</summary>

| Skill | User-invoked example | Model-invoked when… |
|---|---|---|
| [onboard](docs/onboard.md) | Use onboard to trace a search request to its tests. | A system assessment needs a map of the project. |
| [evaluate](docs/evaluate.md) | Use evaluate to assess our report exports. What should we improve first? | You need priorities and a scorecard for an existing workflow. |
| [explain](docs/explain.md) | Use explain to show how results get ranked. | You ask for a simpler explanation of an earlier answer. |

</details>

<details>
<summary><strong>Design a feature or improve an interface</strong> · discover, research, architect, plan, beautify</summary>

| Skill | User-invoked example | Model-invoked when… |
|---|---|---|
| [discover](docs/discover.md) | Use discover to decide how sharing should work. | Open product choices would change the implementation. |
| [research](docs/research.md) | Use research to compare two search engines on our data. | A technical choice needs evidence from sources or experiments. |
| [architect](docs/architect.md) | Use architect to decide which service owns saved searches. | A design decision affects several parts of the system. |
| [beautify](docs/beautify.md) | Use beautify to redesign search. Compare similar tools and score the proposal before showing mockups. | An existing screen needs clearer layout, states or controls. |
| [plan](docs/plan.md) | Use plan to break the feature into tasks. | The work needs a sequence and a check for each step. |

</details>

<details>
<summary><strong>Build and fix</strong> · implement, tdd, debug, refactor</summary>

| Skill | User-invoked example | Model-invoked when… |
|---|---|---|
| [implement](docs/implement.md) | Use implement to build sharing. Flag any undecided outcomes first. | A bug you asked to fix has a confirmed cause. |
| [tdd](docs/tdd.md) | Use tdd to write a failing test for expired links. | A test can guide the next change. |
| [debug](docs/debug.md) | Use debug to find out why this link opens the wrong search. | A check fails for an unknown reason. |
| [refactor](docs/refactor.md) | Use refactor to remove duplicate code without changing results. | An agreed change includes restructuring existing code. |

</details>

<details>
<summary><strong>Review and deliver</strong> · review, verify, deliver</summary>

| Skill | User-invoked example | Model-invoked when… |
|---|---|---|
| [review](docs/review.md) | Use review to look for permission gaps in my changes. | A feature or fix needs a review before the final checks. |
| [verify](docs/verify.md) | Use verify to check what teammates see when they open the link. | The agent needs to test the result against your requirements. |
| [deliver](docs/deliver.md) | Use deliver to open a pull request and stop before merging. | You've authorized a delivery step, such as a local commit. |

</details>

<details>
<summary><strong>Continue or learn from a session</strong> · handoff, reflect</summary>

| Skill | User-invoked example | Model-invoked when… |
|---|---|---|
| [handoff](docs/handoff.md) | Use handoff to leave a note for the next developer. | Someone else will continue unfinished work. |
| [reflect](docs/reflect.md) | Use reflect to find mistakes I had to correct twice. | Requires a request to learn from the session. |

</details>

## Guides

Read the [engineering principles](BOOTSTRAP.md#engineering-principles) behind the stack or see [how the source projects compare](docs/influences.md).

- [Browse all skills and examples](docs/README.md)
- [Compare the ways to install](docs/install.md) or [use T3 Code](docs/install.md#use-in-t3-code)
- [Update](docs/install.md#update-an-existing-installation) or [uninstall](docs/install.md#uninstall)
- [Explore the CLI](docs/cli.md)
- [See how we test the skills](tests/trials/README.md)

[Contribute](CONTRIBUTING.md) · [Report a security issue](SECURITY.md) · [Release notes](CHANGELOG.md)

## Acknowledgements

These projects shaped Agentic Dev.

- [Matt Pocock's skills](https://github.com/mattpocock/skills) inspired the requirements interviews, test-first workflows and command guard.
- [Cursor's pstack](https://github.com/cursor/plugins/tree/main/pstack) inspired the writing standard and session reviews.
- [ICM Architect](https://github.com/RinDig/icm-architect) inspired testing skills in fresh sessions. <!-- prose:allow: project name -->
- [LifeOS](https://github.com/danielmiessler/LifeOS) inspired the rule that a new check must catch a known failure.

## License

[MIT](LICENSE) © 2026 Roman Lewandrowski
