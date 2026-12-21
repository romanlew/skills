# Generic harness

Keep the running session as lead. Treat a session result as a preference for startup, subject to explicit user selection and available models. Only worker results qualify for dispatch, including workers using the lead tier.

For a candidate from the [delegation policy](../DELEGATION.md), check whether this session can start a worker with the requested provider, model, effort, context and access. Inspect the live capabilities where possible. If only parent inheritance is supported, it can serve an explicit inherit request. Never pass a tier label as a model ID.

Use the harness's supported delegation mechanism only within its permissions and limits. Give the worker its role brief and scoped task directly if it cannot read the shared files. Report the actual provider and model only when known.

If capabilities are missing or a standalone skill has no routing files, do ordinary work locally. For an explicitly requested worker, model or independent review, explain what is unavailable before changing the approach. A self-review cannot establish reviewer independence.

For routing assessments distinguish a preview, the requested assignment and the worker's executed model. Cite runtime metadata if available. Otherwise report unknown, including for inherited workers.

## Delivery

Use the project's supported host integration. For example, GitHub uses pull requests and checks, while GitLab uses merge requests and pipelines. <!-- prose:allow: GitLab's own term --> When permitted, use the matching host CLI (gh or glab) if native operations are unavailable. Verify the repository, account and target before writing. Prefer native notifications for waits. Without a watcher, report the last observation and next check. Keep harness-managed workspaces under their owner's lifecycle controls.

## Workflow discovery

For other harnesses, add a pointer to the trusted checkout's BOOTSTRAP.md and scripts/agentic to local agent instructions. If instructions are unavailable, supply the bootstrap path in the task and use native tools where needed. Keep user-specific paths out of shared project files.

## [Response presentation](../COMMUNICATION.md)

Use readable text labels where Markdown or emoji are unavailable. Preserve exact machine-readable formats and omit unsupported telemetry.
