# Glossary

The words this stack uses for its own things. `agentic prose` reports a word listed under _Avoid_ in every other document.

**Harness**
The program that runs an agent session and loads the skills, such as Claude Code, Codex or T3 Code.
_Avoid_: agent runtime, agent host

**Provider**
The model family a session or worker runs on, as named in `config/models.yaml`, such as `claude` or `codex`. A harness can offer several.

**Working rules**
The one page every session reads, [RULES.md](RULES.md). The installer puts its text into the global agent instructions.

**Worker**
An agent session that the lead starts for a bounded subtask under the [delegation policy](DELEGATION.md).
_Avoid_: subagent, sub-agent, helper agent

**Pull request**
A request to merge a branch on the code host. GitLab calls it a merge request.
_Avoid_: PR/MR, merge request, pull or merge request

**Behavior trial**
A scripted run of fresh agent sessions on a disposable repository, judged from the transcript and the result. See the [trials](tests/trials/README.md).
_Avoid_: eval

**Writing standard**
The rules in [WRITING.md](WRITING.md) for text that stays: documentation, skills, instructions, commit messages and request descriptions.
_Avoid_: style rules, writing skill
