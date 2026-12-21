# Install Agentic Dev

[Quick start](../README.md#install) · [Advanced setup](#advanced-setup) · [T3 Code](#use-in-t3-code) · [Update](#update-an-existing-installation) · [Uninstall](#uninstall)

The [quick start](../README.md#install) installs skills directly from GitHub with the [skills.sh CLI](https://skills.sh/docs/cli). You can use them by name without a separate checkout. To try only `discover` in a Claude Code project, run this command in the project directory.

```sh
npx skills add romanlew/skills --agent claude-code --skill discover
```

## Advanced setup

Use the [Agentic Dev installer](../install.sh) to install the full set with the optional `agentic` CLI and shared workflow instructions. Choose one installation method per agent and scope to avoid duplicate skills.

Use Bash on Linux, macOS or Windows Subsystem for Linux (WSL). You'll need Git, Node.js 22.20.0 or newer with `npx` and access to npm. The `agentic` CLI also needs Python 3.10 or newer.

In an interactive terminal, run these commands where you want to keep the `skills` folder. If you already have the checkout, run only the second command from its parent directory.

```sh
git clone https://github.com/romanlew/skills.git
bash skills/install.sh
```

## Choose your agent and project

The installer asks you to make the following choices.

1. Choose Codex, Claude Code or both. In T3 Code, pick the provider you use in your threads.
2. Choose one application project or all projects for your user account. For one project, enter an existing directory outside the skills checkout. Enter the path without quotes. Relative paths start from your current directory.
3. Choose a setup from the table below.
4. Check the destinations and existing skill names. Type `y` to install or press Enter to cancel. The installer can replace skills with matching names.

| Setup | What changes |
|---|---|
| 1 (default) | Copies the skills and links the `agentic` CLI for your user account. |
| 2 | Adds the shared workflow to setup 1. Your agent gets instructions to [choose and combine skills](../BOOTSTRAP.md#choose-the-workflow) based on your request. |
| 3 | Copies the skills only. Use this option to try individual skills or to skip Python. |

**Setup 2 changes global instructions for all projects**, even if you chose to copy skills into one project. Choosing setup 1 or 3 later leaves those instructions in place.

## Where files go

The installer checks each copy against the source. Pick one scope per agent to avoid duplicate copies.

| Agent | One project | All projects |
|---|---|---|
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` by default |

Project installs also write `skills-lock.json`. Review local paths in that file before committing it. The installer leaves project instructions alone.

Setups 1 and 2 link `~/.local/bin/agentic` to the checkout and run `agentic doctor`. Keep the checkout in place. A different CLI at that path stops setup. The installer leaves shell startup files alone.

Setup 2 manages a block between `<!-- agentic-dev:start -->` and `<!-- agentic-dev:end -->` in the selected agents' global instructions. Running it again updates only that block.

- Codex uses `~/.codex/AGENTS.md` or an existing `AGENTS.override.md` with non-whitespace text.
- Claude Code uses `~/.claude/CLAUDE.md`.
- Both respect custom absolute paths in `CODEX_HOME` and `CLAUDE_CONFIG_DIR` for their respective settings.

## Check the installation

Open a fresh session in your application and try this prompt. If you installed a single skill, ask where the agent loaded that skill instead.

> Use onboard to trace one feature to its tests. Tell me where you loaded the skill from. Leave the project unchanged.

Check that the path matches the directory you chose, especially if you have other skills with similar names.

## Use in T3 Code

Open a fresh thread in your application project. Select the provider you installed for. With setup 2, describe your task directly.

To try the shared workflow without changing global instructions, paste the following prompt. Replace the path with the checkout your agent can read. This also works without installing the skills.

```text
Read BOOTSTRAP.md in /absolute/path/to/skills and follow this project's instructions.
Load the skills needed for my request from that checkout.
If you can't find a skill by name, read skills/<name>/SKILL.md there.

Trace one feature to its tests. Show me how to run the smallest useful check.
Leave the project unchanged.
```

A single agent can use the skills without a memory service. For optional workers, see the [delegation policy](../DELEGATION.md) and [T3 Code guide](../adapters/t3-code.md).

## Update an existing installation

For a project installed with the skills.sh CLI, run `npx skills update --project --source romanlew/skills` in the project directory.

For the Agentic Dev installer, run these commands from the directory that holds the checkout. Skip the first command if you want to install your own local edits.

```sh
git -C skills pull --ff-only
bash skills/install.sh
```

Repeat the same agent, scope and setup choices. For existing user-level installations, you can run `agentic sync` after updating the checkout instead of rerunning the installer. It keeps replaced and retired skills in `agentic-dev-backup` beside each skills folder.

## Uninstall

For the skills.sh quick start, run `npx skills remove` in your project and select the skills to remove. For a global install, use `npx skills remove --global`.

For the Agentic Dev installer, follow the steps below.

If you installed the pre-push hook, run `agentic secrets --guard remove` in each affected clone first.

With the CLI installed, preview the changes. Run the second command only after checking the preview.

```sh
agentic uninstall
agentic uninstall --apply
```

The command covers all user-level installations. It moves the skills to `agentic-dev-backup` and removes the managed instructions, guard hooks and CLI link. It leaves project copies, other skills and the checkout in place.

For a project install, review the changes in the [project skills folder](#where-files-go) and `skills-lock.json`. Remove only the entries you added for Agentic Dev. Restore any files you replaced from your own backup or version control.

## Manual CLI installation

To install a subset of skills, run the skills CLI from your application directory. Adjust `STACK` to your checkout path. This example lists the skills and installs review and verification for Codex.

```sh
STACK="$HOME/skills"
npx -y skills@1.11.0 add "$STACK" --list
npx -y skills@1.11.0 add "$STACK" -a codex --skill review verify --copy
```

## Local CLI

To use the [Agentic Dev CLI](cli.md) without the installer, add the scripts to your current shell. Adjust the path for your checkout.

```bash
export PATH="$HOME/skills/scripts:$PATH"
agentic skills list
agentic doctor
```

Only the [model selection script](../scripts/resolve.py) needs PyYAML. It previews a model choice. Your agent's settings determine which model runs.
