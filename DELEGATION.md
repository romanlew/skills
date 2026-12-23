# Delegation

The [lead](agents/lead.md) owns the outcome. Handle simple, tightly coupled or context-heavy work directly. Consider a worker when independent evidence, isolated ownership or reduced context load justifies the handoff. A skill may suggest a role. Only the user's scope and the current harness can authorize execution.

## Who does the work

Decide this for each piece of work before you start it or pass it on. Take the first row that fits.

| Situation | Who |
|---|---|
| An independent check of an agent's work | An agent that did not write it, or you if you did not |
| A change to files an agent is editing, however small | That agent, added to its current work |
| A follow-up that needs what an agent learned | That agent, also when it is idle |
| A lookup, a small edit nobody else touches, the order of merges, a question to the user | You |
| A separate piece of work that no agent knows | A new worker if the rules below allow one, otherwise you |

A message to an agent holds the goal, what changed since its last message, what it may do and when to report. Pass on an answer of the user word for word. Never let two agents edit the same files, and tell an agent when another one's merge changes its base. An agent that is busy finishes its step first, unless the new message changes that step.

## Decide and resolve

1. Check the user request, project restrictions and harness rules first. Within those permissions use automatic delegation only for clearly bounded work. Keep product decisions with the user. Cross-provider work requires explicit opt-in covering the provider and data shared.
2. Pick the narrowest role in [delegation.yaml](config/delegation.yaml). Use light for bounded lookups and existing checks, standard for ordinary engineering and deep for difficult reasoning. Inherit uses the current parent model. The lead stays in the parent session.
3. Resolve role defaults through [models.yaml](config/models.yaml). The provider normally follows the parent. Explicit per-task settings override personal settings, which override repository defaults. Honor explicitly requested concrete models exactly through the adapter. Do not silently downgrade, change providers or substitute a tier for a named model.
4. Use the [T3 Code adapter](adapters/t3-code.md) in T3 and the [generic adapter](adapters/generic.md) elsewhere. Check live availability, permissions and limits immediately before dispatch. If no permitted route exists, report the limitation for requested delegation. Otherwise keep optional work local.

## Session leads and worker tiers

The session lead defaults to the active provider and model. Preview the preferred session at startup with the `lead` role. A result with `kind: session` is advisory only. Keep the current conversation intact. Never dispatch a session preference as a worker. For a different provider, specify both provider and tier and obtain opt-in.

The `lead` tier selects a model for especially consequential work. A worker using it retains its own role, access and delegation limits. Workers resolve against the actual running provider, even if the preferred session differs. Task overrides take precedence over role settings, then the workers default.

Workers that write code or judge it run on the deep tier: implementer, reviewer and debugger. The tester stays standard. On Claude, standard and deep both run Opus 5.6, at medium and high effort, because Sonnet 5.5 skipped the regression test in most bug-fix trials. On Codex, the tester runs a different model than the implementer. The verifier runs on standard, because a verdict needs judgment about skips, zero tests and the wrong target. Claude tiers carry an effort: low for light, medium for standard and high for deep and lead.

Use one step of escalation (light → standard → deep → lead) when a stronger model can address a concrete obstacle. Record the evidence in the assignment. Choose `high-impact` for irreversible effects, `conflict` for contradictory evidence, `design-uncertainty` for consequential design ambiguity, `failed-attempts` for repeated unsuccessful approaches after reassessing the premise, or `concurrency` for difficult state consistency. Size alone is insufficient. Respect explicit model or tier choices. Inheritance and the top tier have no automatic upgrade.

## Routing evidence

Before dispatch, distinguish the role and preferred tier from the selection permitted by the harness. When selecting a model, use `agentic resolve <role> --parent <provider>` with the actual constraints, or apply the tables manually if unavailable. In an inheritance-only session record inheritance and skip unnecessary selection. Never treat a preview or a capability list as a launch receipt.

For a routing evaluation, record each worker's role, requested tier or model, selection method, confirmed execution provider/model and source, outcome and any limitation. Use **unknown** for unobserved values. Verify execution against harness metadata when exposed. Never infer the worker model from the parent, count a preview as delegation or equate worker completion with a verified result. Keep ordinary replies compact.

## Dispatch and verify

Count active workers across the lead's task. Use the lower of configured and harness limits. The default allows three simultaneous workers and only the lead may delegate. Queue excess independent work. Serialize shared writes or isolate them and plan integration. Scope access down to the actual task. A role label cannot enforce permissions.

Read only the selected role brief under `agents/`. Some harnesses start a worker with a copy of the parent conversation, so say in the brief which earlier instructions do not apply to it. Give the worker the objective, necessary context, allowed paths and actions, exclusions, dependencies and success checks. Exclude credentials and irrelevant history. Ask for evidence and unresolved issues. The lead checks the returned work against the original request, reconciles conflicts and reports what was verified.

Follow [communication guidance](COMMUNICATION.md) when summarizing actual worker results. Keep model preferences separate from confirmed execution.

## Local routing

When model resolution is needed, prefer `agentic resolve reviewer --parent codex` with the actual role and provider. This needs Python 3 with PyYAML. From the checkout, equivalent previews include the following commands. The resolver never starts an agent. Without the script, apply the same tables manually.

```sh
python3 scripts/resolve.py lead --parent codex
python3 scripts/resolve.py lead --parent claude --tier lead
python3 scripts/resolve.py architect --parent claude --escalate concurrency
python3 scripts/resolve.py reviewer --parent codex --active 1 --depth 0
python3 scripts/resolve.py verifier --parent claude --available claude-haiku-5-5
```

Pass actual worker counts and depth (lead is zero). Supply the target provider's live model IDs after `--available` to check availability. Omission leaves availability unchecked. A null model means inherit. Use `--tier` or `--provider` for task-specific choices. Pass `--allow-cross-provider` only after confirming authorization. The script checks supplied inputs, while the adapter checks live capabilities and dispatch restrictions.

Optional personal settings belong in ignored `config/local.yaml`. Each provider tier entry replaces a complete mapping. Only set effort when the target supports it. <!-- prose:allow -->

```yaml
lead: {provider: claude, tier: lead}
workers: {provider: codex}
roles:
  reviewer: {provider: claude, tier: deep}
providers:
  codex:
    lead: {model: gpt-6.3-astra, effort: high}
```

## Session model per stage

Only the user switches the model of a running session. The `sessions` table in [delegation.yaml](config/delegation.yaml) names the tier each stage suits. Deciding stages suit the lead tier and building stages the deep tier. A standard stage inside a route follows its neighbour, so only a route made of standard stages suggests the standard tier. When the newest route of a Claude Code session suits another model than the one the session runs, the Stop hook asks the agent once per route to tell the user in one line. The agent never switches or delegates because of it. For a route that moves from deciding to building, the line names the stage to switch at, as in "Fable 5.2 for debug, then Opus 5.6 from tdd on". It names at most one switch, so a last planning stage after building stays on the building model.

Switching costs one uncached read of the conversation, because the prompt cache belongs to one model. A model also drops the thinking of another, so the new model continues from the visible text.

Run `python3 -m unittest discover -s tests` to check routing. The tier assignments are initial choices, not benchmark results.
