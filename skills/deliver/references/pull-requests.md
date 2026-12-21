# Publish a pull request

Confirm permission for the remote actions. Inspect the project's template, target, existing requests and diff. Check for automatic publishing, deployments or other external effects before triggering them. Resolve consequential ambiguity first. Never push directly to a protected target or rewrite shared history to make publication succeed.

Before the first push, scan the outgoing commits with `agentic secrets --base <target>`. A blocking finding stops publication until the value is gone from every outgoing commit. Report warnings and information findings such as user names, public keys or wallet addresses to the user. Check `agentic secrets --guard status` and offer to install the push guard when the project has none. Never bypass it with `--no-verify`. Without the CLI, read the full outgoing diff for credentials and say that no scan ran.

Push only the task branch. Verify the remote head matches the intended commit. Reuse a matching open request. For work in progress, use a draft when requested or appropriate for a multi-task feature. Label incomplete checks honestly. For completed work follow the project's readiness convention. Read back the source, target, URL and state. If creation times out, check for an existing request before retrying.

## Description outline

Adapt to the repository template and omit empty sections.

- **Why.** Affected user and observed problem.
- **Changes.** Scope and relevant design choice.
- **Evidence.** Before and after, executed checks, remaining gaps.
- **Risk.** Affected consumers, compatibility, reversibility and rollback.
- **Related work.** Confirmed issues, dependencies and ordering.

Redact sensitive inputs, logs and internal paths. Link tickets without closing unrelated work.
