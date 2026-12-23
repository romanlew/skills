# T3 Code

Use the [delegation policy](../DELEGATION.md) together with the live session instructions. A routing recommendation cannot override T3 or the parent harness.

For a session preference, read the current selection with `t3_thread_configure` without changes. A null model keeps that selection. Report any mismatch with a requested preference. Only change a thread or project default when the user explicitly requests that change. Never send a session result to a child tool. For worker results, route by role even when the tier is lead.

1. For a native same-provider child, check the native model list and permitted effort levels. Use native delegation when the session requires it. If the session only allows inheritance, a named model request cannot be honored through that route.
2. For T3 delegation, use the session's orchestrator_capabilities catalog before the first delegate_task and refresh as directed by T3. Match the configured provider to an enabled instance. Verify child support, cross-provider capability when applicable, model ID and allowed options. Search the catalog if the list is truncated. Resolve ambiguous instances with the user.
3. For an authorized T3 child, map the instance to target.providerInstanceId and its driver to target.driverKind. Pass the concrete ID as target.model. Map effort to the advertised reasoning option only if supported. For inheritance omit model and provider overrides. Use a supported task role (explorer/researcher → research, architect → design, implementer/debugger → implementation, tester/verifier → test, reviewer → review). Include the actual role brief, scope and checks in task.
4. Use a separate worktree when the task needs independent writes. It starts at a commit, so account for relevant uncommitted changes before reviewing or testing. Worktree isolation does not enforce read-only access. Respect the session's runtime and permission restrictions.
5. Follow the tool's returned next action for completion, cancellation or errors. Keep the task ID for coordination. If a target is unavailable or access cannot be honored, stop that delegation and explain the limitation. Never switch providers or execution mechanisms to bypass restrictions.

For work that belongs to an [existing agent](../DELEGATION.md#who-does-the-work), read its thread and send the message with `t3_thread_send`. A new `delegate_task` starts without what that thread learned. Name an agent by its thread title and use the thread's `link` in the [table of agents](../COMMUNICATION.md#several-agents). T3 Code shows an incoming message in the coordinator's chat as it was sent, so ask threads to start it as that section says.

For a routing assessment, compare the resolver preference with the actual launch request and the worker run's executed model when exposed. Native inheritance can leave the worker model unknown. A thread default, requested model or completed worker message alone proves no execution identity.

## Delivery

Use live T3 instructions and the supported project host. Keep worktree ownership with its thread. Check active threads and worktree status before cleanup. Use the supported handoff or lifecycle tools when available and leave managed worktrees intact when removal is unsupported.

Use the available pull request tools for supported operations. Link requests as required, including every stack layer. Inspect failures with CI logs and use a bounded rerun only for a justified retry. For ongoing monitoring or required waits, follow the session's watch and resume protocol. Avoid polling loops. Distinguish an active watch from a completed handoff and release watches as directed. Monitoring grants no merge authority.

For an unsupported host, use an allowed project integration under the same permissions or report the gap. Never switch tools to bypass restrictions.

## Workflow discovery

Use the selected provider's global instructions on the machine running the thread. After setup 2, start a fresh thread and check the actual tool calls. If instructions are unavailable, supply the bootstrap path in the task and use native tools where needed. Keep user-specific paths out of shared project files.

## [Response presentation](../COMMUNICATION.md)

Respect T3's required activity markers and handoff links. Avoid repeating its tool activity feed. Keep the final outcome understandable with progress collapsed.
