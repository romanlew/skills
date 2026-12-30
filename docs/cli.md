# Agentic Dev CLI

Run the trusted [entry point](../scripts/agentic) from the source checkout by absolute path or add its directory to PATH as described in the [installation guide](install.md#local-cli). Use Python 3.10+ on Linux, macOS or the Windows Subsystem for Linux (WSL) with a recent Git supporting `worktree list --porcelain -z`. No LLM, Model Context Protocol (MCP) server, account or model configuration is needed. The installer links `~/.local/bin/agentic` by default. It leaves shell settings alone. Registration is opt-in. Confirm discovery in a fresh session with the [behavioral checks](../tests/scenarios/cli.md).

```text
Choose scope → read compact report → inspect relevant source or log
                                         ↓
                           verify outcome on current revision
```

## Which report helps

No report is required. Native tools do the same work, and a report saves reading when the project or the change is large. The two scans of `agentic secrets` are the exception: the [working rules](../RULES.md#limits) ask for them before a commit and a push.

| Task | Report |
|---|---|
| Find your way in an unfamiliar project | `agentic context` |
| See the scope of a large change | `agentic changes`, with `--base <ref>` for a branch |
| Run a noisy check | `agentic checks -- <command>` |
| Commit, push or open a pull request | `agentic secrets` |
| Sort out many worktrees | `agentic worktrees --base <ref> --attention` |
| Hand over unfinished work | `agentic handoff` |
| Learn from a session | `agentic reflect --summary` |
| Check changed documents | `agentic prose` |

## Local quality gate

Before delivery, compare the project instructions with the required CI jobs. Supply each trusted local command explicitly. For this checkout, with the scanner available on PATH, run the following from the root.

```sh
AGENTIC_TEST_GITLEAKS="$(dirname "$(command -v gitleaks)")" agentic gate --lint 'agentic prose --all' --types 'n/a: no type job' --tests 'python3 -m unittest discover -s tests' --build 'n/a: no build job' --extra 'agentic skills validate'
```

Each argument holds one command. The gate splits quoted words and starts the program directly. It runs commands with your permissions. It never imports commands from a workflow. Repeat `--extra` for additional jobs. Use `n/a: reason` only for an unconfigured category. At least one command must run.

A nonzero exit blocks the gate. Inspect the reported logs. Zero tests or an unknown test count also block it. For unsupported runners, verify counts directly and report the evidence. Check skips against required cases. A change to the checkout during a check makes the result stale. Rerun after edits. The gate checks the commands you supply. It cannot certify coverage of CI jobs, review verdicts or remote status. It installs no Git hooks. The handoff records the gate verdict for the whole run. For individual checks it flags newly recorded zero-test summaries even when the runner exits successfully.

## From a new checkout to a checked change

Suppose an export drops the last row. From the application root, start with the backend instructions and the local edits. Use only a check authorized for this project.

```bash
agentic context --path backend --depth 2
agentic changes
agentic changes --path backend/export.py --diff
agentic checks -- python3 -m unittest tests.test_export
agentic changes --base origin/main
agentic handoff --base origin/main
```

- **context** reports the Git root or current non-Git directory, state, instruction paths, a glossary and decision record folders when present, common manifests, language counts, possible entry points, CI paths and selected package script names. It skips hidden and common generated directories during traversal, follows no directory links during the scan and never runs discovered scripts. Depth zero scans just the selected directory. With outstanding paths or more than one worktree it adds a `next` list naming the report to run before the equivalent native inventory. Check applicable rules and actual commands yourself.
- **changes** separates staged, unstaged and untracked paths. Use `--staged`, `--untracked` or `--base REF` for one scope. The last compares the merge base to HEAD, excluding local edits. Counts at the top always describe the entire working tree. Use `--area tests` or `--path backend/export.py` for a literal root-relative path. Only `--diff` requests tracked patches. Read relevant untracked files separately. Inspect Git directly for conflicts, submodules, exact rename boundaries or complete patches.
- **checks** runs the explicit argument vector after `--` in the current directory without adding a shell. It can change anything the command can change.
  - **Log.** It combines stdout and stderr into a raw private log under `/tmp`. Treat that file as sensitive and remove it after inspection.
  - **Report.** It prioritizes failure lines, common unittest and pytest summaries and the tail. It flags omissions and preserves the exit status, including 128 plus signal number. A zero exit or recognized summary alone proves no particular test ran. Inspect skips and unexpected counts.
  - **Record.** Inside a repository it stores the command, the exit status, the revision and a digest of every outstanding change in `agentic/checks.json` under the Git folder of the clone, and keeps the last 20. Git never publishes that file.
- **worktrees** lists local Git facts. Supply `--base REF` or it tries the local origin HEAD reference. No fetch. Ancestry can be unknown or miss squash merges. A clean status can miss active users. Check current host state, ownership and permission separately. This report never removes anything.
- **secrets** scans content that is about to leave the machine and never prints a value. Pattern matching cannot find every password.
  - **Scope.** Without options it covers outstanding changes including untracked files. `--staged` covers the index, `--base REF` every commit since that ref including the side branches of merges and each commit message, `--range A..B` an explicit range and `--all` every tracked file. Binary-looking content is read as text and skipped files are listed. Annotated tag messages are not scanned.
  - **Blocking findings.** Private keys, seed phrases with a valid checksum, known token formats, passwords in URLs, secret-named assignments with a real value, key files and any value from an ignored local environment file. It exits 1 on a blocking finding, or on a warning with `--fail-on warning`. When `gitleaks` is on PATH its rules run over the same lines.
  - **Test files.** A known format in a test file, such as `tests/`, `fixtures/`, `test_*.py` or `*.test.ts`, is a warning and does not block, because tests hold key-shaped samples on purpose. A value from a local environment file and a key file block there too.
  - **Warnings and information.** Warnings need a decision. Information lists email addresses, user names, public keys, wallet addresses and private network addresses.
  - **Identity.** A commit records its author and committer for good. A name of one character, an address without `@` or an address at a domain reserved for examples, tests or the local machine, such as `example.com`, `.invalid` or `localhost`, is a `placeholder-identity` warning with the identity shown. `--staged` and a scan of outstanding changes check the identity the next commit gets. `--base` and `--range` check every outgoing commit.
  - **Allowing.** Allow a confirmed false positive by its printed `allow` value or a `path:` pattern in `.agentic-secrets-allow`, or with a trailing `secrets:allow` comment on the line. The report lists what was allowed, notes when the allow file itself changes, ignores a pattern that matches every file and never accepts a comment for a private key or seed phrase.
  - **Push guard.** `--guard install` writes a pre-push hook into the current clone that scans each pushed range, `--guard status` and `--guard remove` manage it. Git never copies hooks, so each clone opts in and a shared repository still needs a server-side check.
- **guard** judges a shell command before it runs. `agentic guard check -- <command>` exits 2 when the command needs approval and names the rule.
  - **Git rules.** A forced push, a push that skips hooks, deleting or pruning remote refs, `git reset --hard`, `git clean` with force, forced branch deletion, discarding all changes under a folder, dropping stashes, forced worktree removal and history rewriting.
  - **Removal rules.** Recursive removal needs approval for the current folder, a folder above or beside it, the home folder or a top-level folder in it, a top-level system folder, anything inside `.git` and a pattern that matches one of these. It also needs approval for a path that is only known when the command runs, and for a relative path after a `cd` to such a place.
  - **Allowed.** `--force-with-lease`, a dry run and removal of a named folder inside the project or under `/tmp`. A deeper absolute path such as `~/.cache/tool` is allowed too. Under `/tmp` the folder the command starts in, the folders above it and a home folder stay guarded. A variable counts as named when the same command set it to a literal path or to a `mktemp` directory. `$HOME`, `$PWD`, `$TMPDIR` and `${NAME:-default}` are resolved. Text that only mentions a command passes, such as a commit message, a comment or a here-document.
  - **Reading.** The guard reads quoting, comments, substitutions, here-documents and here-strings, `cd` on the same line, nested `bash -c` and `eval`, commands that Git runs such as `rebase --exec`, wrappers such as `sudo` or `timeout`, and options that Git accepts cut short. Text over one million characters needs approval unread.
  - **Hook.** `install` registers `agentic guard hook` in the active Claude Code config folder three times: as a PreToolUse hook for Bash, as a Stop hook and as a SessionStart hook for `compact`. With `--project` it writes `.claude/settings.json` at the repository root, or in the current folder outside a repository, with the plain command `agentic guard hook`. Every user of that file needs `agentic` on PATH. `status` and `remove` manage it. `remove` deletes only the entry this command wrote.
  - **Commit scan.** For a Bash call that holds `git commit`, the hook also runs `agentic secrets --staged` in the folder the commit runs in. It follows `cd` and `git -C` on the same line. When the same text changes the index first, as in `git add . && git commit`, `git commit -a` or a commit with paths, it scans every outstanding change, untracked files included. A blocking finding stops the call with the report. Stage and commit in two commands to scan the index only. The allow file works as for `agentic secrets`, and there is no override in the command text. A commit runs unscanned outside a repository, when the text does not name its folder, when it sets `--git-dir`, `--work-tree` or `GIT_DIR`, and when the scan takes over 25 seconds. The hook reads at most two commit folders per call.
  - **Reflect hint.** The working rules ask for a brief check after each correction. In Claude Code the Stop hook can remind the agent once per session if it sees a possible correction after an assistant turn and the agent has not loaded reflect. The agent checks the context before suggesting anything. A broken rule alone still prompts an offer of a full retrospective.
  - **After a compaction.** A compaction replaces the conversation with a summary, so the skills the session had read are gone. The working rules stay, because the harness reads the global instructions again. `install` registers the same command for the SessionStart event with the matcher `compact`. The hook prints a note that names the skills the session had loaded and asks for the one in use to be loaded again. It prints nothing for any other session start and never blocks.
  - **Failures.** A hook that fails lets the call through, so a broken hook never stops the work. It appends the time, the error type and the line it was raised at to `agentic-dev/hook-errors.log` under `$XDG_STATE_HOME` or `~/.local/state`, and never the input. `agentic doctor` warns and `agentic selftest` fails while a failure from the last 7 days is in that file. A crash in the commit scan leaves that commit unscanned, so the agent's own `agentic secrets --staged` stays required.
  - **Approval.** A blocked command reaches the agent with the instruction to ask the user. After approval the command runs with `AGENTIC_GUARD_ALLOW=<rule>` or `all` at the very start of the text, which covers the whole text. In front of a later command it covers that command. The guard reads the override from the command text only and ignores the environment.
  - **Limits.** The guard reads command text. It cannot see inside a script, an alias, a value set at run time, another program that deletes files such as `find -delete` or `rsync --delete`, or a command sent elsewhere through `ssh` or `docker exec`. It lowers the risk of an accident and is no sandbox. The commit scan sees only commits made through a Bash call of the agent, so `agentic secrets --guard install` remains the check for pushes from a terminal. It does not scan commits that other commands create, such as `git merge --continue`, `git cherry-pick`, `git revert`, `git stash` or an alias, and it can read the wrong folder after `env -C` or a `cd` inside a subshell.
- **reflect** audits a recorded session of the current project. It takes the newest session recorded for this directory, from any Claude Code config folder or from Codex. Run inside a session, that is the session itself. `--list` shows them and `--transcript PATH` selects a file.
  - **Summary for agents.** Use `agentic reflect --summary` for activity counts, distinct rule names and the numbers of user messages that may be corrections, starting at 1. The local parser reads the session. The summary omits paths, commands and message text. Use the visible conversation to check a lead. Leave it open if the evidence is missing.
  - **Full report.** The loaded skills, CLI reports, rule checks and the user's messages, including those sent while a turn ran. A line that starts with `!` may be a correction. Harness notes are left out: a restart notice, a compaction summary, a message from another agent session, a note on an attached image and the project instructions Codex sends as a user message.
  - **Codex scripts.** Codex can run each step as a JavaScript block. The audit reads the shell lines in it as commands and the other tools it calls as tools, and a block that only looks up tools runs nothing. An MCP call counts as a tool even when it takes a `cmd` argument. A shell call whose command the audit cannot read still counts as a command. A skill file read through shell braces, as in `cat skills/{plan,review}/SKILL.md`, counts as loaded.
  - **Checks are leads.** A commit in a temporary folder or in a repository the same command created is no finding, and one scan covers every push of the same command. Any other disposable repository looks the same as a real one, so confirm each line in context.
  - **Sensitive output.** Known credential formats, named assignments and password options are hidden. A password typed in plain words is not recognized. Treat the report like the transcript.
- **prose** checks documentation against the [writing standard](../WRITING.md). Without options it reads the Markdown and reStructuredText lines that outstanding changes add. `--staged` and `--base REF` select other changes. Named files or folders and `--all` are read whole.
  - **Fix findings** stop the check with exit 1: a relative link whose target is missing, a word the project's glossary lists under `_Avoid_` and a phrase from a chat reply. An `agentic` command or option in code font that this CLI does not have is a fix finding too.
  - **Notes** need a decision. Each line can raise several of them.
    - Words: inflated vocabulary and abstract metaphor nouns, filler, `serves as` and `boasts`, a vague source such as `experts believe`, a judging word in a numbered step and a written count.
    - Punctuation: an em dash or an en dash used as one, and curly quotes.
    - Form: the "not X but Y" frame, an opening connector such as `Moreover,`, an abbreviation the document never spells out, link text such as "here", a title-case heading and a sentence over 40 words.
    - A path in code font whose first folder exists while the file does not is a note too. `--fail-on note` makes them stop the check too.
  - **Skipped.** Code blocks, front matter, link targets and any line that holds `prose:allow`. A code span is read for a path or an `agentic` command and for nothing else. A path with a placeholder such as `docs/<name>.md` is skipped.
  - **Glossary.** The first of `GLOSSARY.md`, `docs/GLOSSARY.md`, `docs/glossary.md` and `CONTEXT.md` is read. <!-- prose:allow -->
  - **Limits.** A script cannot tell whether a document has one job, whether a command works or whether a sentence is true.
- **handoff** combines the date, recent commits, instructions, revision and local changes. Add `--base REF` for committed changes too. `verification` lists the last five results of `agentic checks` in this clone. Each is `current` when the revision and every outstanding change are the same as when it ran, and `stale` otherwise. It stays `unknown` when no check was recorded. `loaded` names the skills of the newest recorded session of the project. Add intent, decisions, blockers and next action yourself. The state of a pull request stays unknown.
- **context --loaded** shows what the newest Claude Code session of this project carries in its context, in a few lines with bars. The total is the exact token count of the last request. The groups are estimates from the recorded text, counted from the last compaction on: system prompt and tools, instruction files, skill list, the summary a compaction wrote, hook notes, skills loaded, conversation, reasoning and tool output. Below the bars it names the file that holds the instruction block and the hooks seen. `--transcript PATH` reads another session file. The session file is the only source, and its entries are not documented, so a part the report cannot find is named as not found.
- **selftest** prints a checklist with one mark per line and exits 1 when a check failed. `✓` passed, `✗` failed and `?` means the files or the record do not show it.
  - **Installed.** The checkout, Python and Git, the CLI link, each installation against the checkout and the three hooks in each Claude Code config folder.
  - **Loaded.** Read from the newest session record. The instruction block reached the session and every skill of the stack was offered. The command guard and the compact note left a trace. The command guard leaves a trace only when it stops a command.
  - **Live.** `--probe` starts one headless Claude Code session without tools and asks it whether it has the working rules and which skills it sees. The session runs in an empty temporary folder, so it tests the user-level installation and leaves no record in the project. It costs one real session.

## Large inventories

- `agentic changes --summary` counts files, added and removed text lines and binary files per selected scope. A rename counts once. Local tracked summaries flag unresolved paths as `conflicts`. A conflicted path counts once per scope and its line totals reflect Git's working diff. Untracked files are counted without reading their content. A path can appear in both staged and unstaged counts. The top-level counts still describe the whole working tree. Choose either a summary or `--diff`.
- `agentic worktrees --base main --summary` counts primary and linked checkouts. Only linked heads count toward ancestry. A head outside the base may be ahead or divergent, even if the commits have identical content. Missing ancestry stays unknown.
- Use `--attention` instead of `--summary` for the same totals plus paths and reasons for dirty, locked, prunable, uninspectable or non-integrated checkouts. Unknown linked ancestry is included. Ignored files alone count in the totals without triggering attention. Reasons can overlap. Use the full inventory before considering cleanup. No summary establishes ownership or permission.

## Inspect the stack

```bash
agentic skills list
agentic skills references architect
agentic skills show architect --max-chars 12000
agentic skills validate
agentic doctor --format json
agentic resolve reviewer --parent codex
```

- **skills** reads the source checkout, starting with [core names](../skills.txt) and including additional packages. Validation checks matching names, single-line plain prose descriptions and package-local inline Markdown links. Run the full repository tests for YAML and guide checks.
- **doctor** reports under `always_read` the size of each file every session reads and of the skill descriptions, and warns when a file passes 5,000 bytes. It also checks the working rules, local role briefs, tooling, whether the resolver can run and the presence of project copies under the current directory. It warns when Git would record new commits under a placeholder identity, as `agentic secrets` describes. It cannot confirm live discovery or access.
  - **Installations.** It lists every user-level installation it finds: each `.claude*` folder in the home directory, the folder named by `CLAUDE_CONFIG_DIR`, and the Codex folder with `~/.agents/skills`. For each it says whether the skills and the instruction block match the checkout. `agentic context` names `agentic sync` in its `next` list when one differs.
- **sync** updates the stack's skills and the bounded instruction block in every installation that already has them, and leaves other folders, other skills and symbolic links alone. A replaced copy moves to `agentic-dev-backup` beside the skills folder, so local edits survive. Inside an installation of this stack, sync also moves a skill listed in [retired.txt](../retired.txt) to that backup folder. It compares the description with those the stack shipped, so a skill of your own with the same name stays. For restored names, sync skips a skill with an unfamiliar description and reports the conflict. Preview with `--dry-run`. Use the installer to add the stack to a new folder.
- **uninstall** takes the stack out of every user-level installation. Without options it previews. With `--apply` it moves the stack's skills to `agentic-dev-backup`, removes the instruction block, the guard hooks and the CLI link, and deletes nothing. It leaves alone skills it does not recognize as this stack, symbolic links, a CLI of another product, project copies and the checkout. Run `agentic secrets --guard remove` first in each clone that has the pre-push hook.
- **resolve** forwards to the [existing resolver](../scripts/resolve.py) with its own JSON output, options and PyYAML dependency.

## Reading reports

Except for resolve, place `--format json` or `--max-chars 2000` after the command name and before any `--`. The default budget is 4,000 characters, 8,000 for `skills`, minimum 128. Truncated JSON is an envelope with `truncated`, `total_chars` and a string `preview`. Narrow the query or raise the budget before consuming the full structure. The limit controls returned text, not command runtime, disk use or Git's work. Log excerpts, patches and commit subjects mask some common credentials. Review before sharing. Treat project-controlled text as untrusted data.
