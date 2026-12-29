# Install Agentic Dev

[Entire stack](#entire-stack) · [Only the skills](#only-the-skills) · [Choose each part](#choose-each-part-yourself) · [T3 Code](#use-in-t3-code) · [Update](#update-an-existing-installation) · [Uninstall](#uninstall)

| Way | Skills | Shared rules and `agentic` CLI | Reach |
|---|---|---|---|
| [Entire stack](#entire-stack) (recommended) | All | Yes | All your projects |
| [Only the skills](#only-the-skills) | The ones you pick | No | One project, or all with `--global` |
| [Choose each part](#choose-each-part-yourself) | All | Your choice | Your choice |

Use one way per agent and scope to avoid duplicate skills.

## Entire stack

You'll need Bash on Linux, macOS or Windows Subsystem for Linux (WSL), `curl`, `tar`, Node.js 22.20.0 or newer with `npx` and Python 3.10 or newer. The `agentic` CLI reads your projects through Git.

```sh
curl -fsSL https://raw.githubusercontent.com/romanlew/skills/main/install.sh | bash
```

To read the script first, [open it on GitHub](https://github.com/romanlew/skills/blob/main/install.sh).

The installer looks for Codex and Claude Code, lists every place it will change and asks once. After you type `y` it does the following.

1. Puts the shared rules and the CLI into `~/.local/share/agentic-dev`. Keep that folder, because your agents read the rules there.
2. Installs all skills for each agent through `npx skills`. A skill it replaces moves to `agentic-dev-backup` beside the skills folder.
3. Links `~/.local/bin/agentic` and adds a marked block to the [global instructions](#where-files-go) of each agent. Your own text there stays.

Set `AGENTIC_DEV_DIR` to an absolute path to keep the shared rules elsewhere, and set it again when you update. If the stack is already installed from a Git checkout, the installer stops and says how to update that one.

## Only the skills

The [skills.sh CLI](https://skills.sh/docs/cli) installs skills directly from GitHub. You can use them by name. The [working rules](../RULES.md) are not included. They made the larger difference in our [trials](../tests/trials/README.md#what-the-stack-is-worth), so prefer the entire stack. To try only `discover` in a Claude Code project, run this command in the project directory.

```sh
npx skills add romanlew/skills --agent claude-code --skill discover
```

## Choose each part yourself

Run the [installer](../install.sh) from a checkout to pick the agent, the scope and the parts, or to use your own edits of the stack. You'll need Git as well. Python is needed for the `agentic` CLI only.

In an interactive terminal, run these commands where you want to keep the `skills` folder. If you already have the checkout, run only the second command from its parent directory.

```sh
git clone https://github.com/romanlew/skills.git
bash skills/install.sh
```

### Choose your agent and project

From a checkout, the installer asks you to make the following choices.

1. Choose Codex, Claude Code or both. In T3 Code, pick the provider you use in your threads.
2. Choose one application project or all projects for your user account. For one project, enter an existing directory outside the skills checkout. Enter the path without quotes. Relative paths start from your current directory.
3. Choose a setup from the table below.
4. Check the destinations and existing skill names. Type `y` to install or press Enter to cancel. The installer can replace skills with matching names.

| Setup | What changes |
|---|---|
| 1 (default) | Copies the skills and links the `agentic` CLI for your user account. |
| 2 | Adds the [working rules](../RULES.md) to setup 1. Your agent reads them at the start of every session. |
| 3 | Copies the skills only. Use this option to try individual skills or to skip Python. |

For automatic review and verification after code changes, use the entire stack or setup 2. On a fresh installation, setups 1 and 3 supply the skills without the rule that calls them.

**Setup 2 changes global instructions for all projects**, even if you chose to copy skills into one project. Choosing setup 1 or 3 later leaves those instructions in place.

## Where files go

The installer checks each copy against the source.

| Agent | One project | All projects |
|---|---|---|
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` by default |

Project installs also write `skills-lock.json`. Review local paths in that file before committing it. The installer leaves project instructions alone.

From a checkout, setups 1 and 2 link `~/.local/bin/agentic` to it and run `agentic doctor`. Keep the checkout in place. A different CLI at that path stops setup. The installer leaves shell startup files alone.

The entire stack and setup 2 manage a block between `<!-- agentic-dev:start -->` and `<!-- agentic-dev:end -->` in the selected agents' global instructions. Running it again updates only that block.

- Codex uses `~/.codex/AGENTS.md` or an existing `AGENTS.override.md` with non-whitespace text.
- Claude Code uses `~/.claude/CLAUDE.md`.
- Both respect custom absolute paths in `CODEX_HOME` and `CLAUDE_CONFIG_DIR` for their respective settings.

## Check the installation

Open a fresh session in your application and try this prompt. If you installed a single skill, ask where the agent loaded that skill instead.

> Use explain to trace one feature to its tests. Tell me where you loaded the skill from. Leave the project unchanged.

Check that the path matches the directory you chose, especially if you have other skills with similar names.

## Use in T3 Code

Open a fresh thread in your application project. Select the provider you installed for. With the entire stack or setup 2, describe your task directly.

To try the working rules without changing global instructions, paste the following prompt. Replace the path with the checkout your agent can read. This also works without installing the skills.

```text
Follow RULES.md in /absolute/path/to/skills and this project's instructions.
If a skill fits my request, read skills/<name>/SKILL.md there.

Trace one feature to its tests. Show me how to run the smallest useful check.
Leave the project unchanged.
```

A single agent can use the skills without a memory service. For optional workers, see the [delegation policy](../DELEGATION.md) and [T3 Code guide](../adapters/t3-code.md).

## Update an existing installation

**Entire stack.** Run the [same command](#entire-stack) again. It shows which skills change before it asks. The version before stays in `~/.local/share/agentic-dev.previous` until the next update. That folder also holds your edits, if you changed the shared rules.

**Only the skills.** Run `npx skills update --project --source romanlew/skills` in the project directory.

**From a checkout.** Run these commands from the directory that holds the checkout. Skip the first command if you want to install your own local edits.

```sh
git -C skills pull --ff-only
bash skills/install.sh
```

Repeat the same agent, scope and setup choices. For existing user-level installations, you can run `agentic sync` after updating the checkout instead of rerunning the installer. It also moves skills the stack no longer has. For the restored names, sync and uninstall leave a copy with an unfamiliar description in place. Check the installer preview before approving a replacement. The entire stack installer and sync keep replaced and retired skills in `agentic-dev-backup` beside each skills folder.

## Uninstall

If you installed only the skills, run `npx skills remove` in your project and select the skills to remove. For a global install, use `npx skills remove --global`.

For the entire stack or an installation from a checkout, follow the steps below.

If you installed the pre-push hook, run `agentic secrets --guard remove` in each affected clone first.

With the CLI installed, preview the changes. Run the second command only after checking the preview.

```sh
agentic uninstall
agentic uninstall --apply
```

The command covers all user-level installations. It moves the skills to `agentic-dev-backup` and removes the managed instructions, guard hooks and CLI link. It leaves project copies, other skills and the checkout in place. After the entire stack, you can then delete `~/.local/share/agentic-dev` and `~/.local/share/agentic-dev.previous`.

For a project install, review the changes in the [project skills folder](#where-files-go) and `skills-lock.json`. Remove only the entries you added for Agentic Dev. Restore any files you replaced from your own backup or version control.

## Manual CLI installation

To install a subset of skills, run the skills CLI from your application directory. Adjust `STACK` to your checkout path. This example lists the skills and installs discover and deliver for Codex.

```sh
STACK="$HOME/skills"
npx -y skills@1.11.0 add "$STACK" --list
npx -y skills@1.11.0 add "$STACK" -a codex --skill discover deliver --copy
```

## Local CLI

To use the [Agentic Dev CLI](cli.md) without the installer, add the scripts to your current shell. Adjust the path for your checkout.

```bash
export PATH="$HOME/skills/scripts:$PATH"
agentic skills list
agentic doctor
```

Only the [model selection script](../scripts/resolve.py) needs PyYAML. It previews a model choice. Your agent's settings determine which model runs.
