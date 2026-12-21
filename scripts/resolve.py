"""Preview a session lead or a worker assignment. Never launch a worker or contact a provider."""
import argparse
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a mapping in {path.name}")
    return data


TIERS = ("light", "standard", "deep", "lead")
REASONS = ("high-impact", "conflict", "design-uncertainty", "failed-attempts", "concurrency")


def settings(root):
    config = root / "config"
    policy = read(config / "delegation.yaml")
    roles = policy["roles"]
    providers = read(config / "models.yaml")["providers"]
    local = config / "local.yaml"
    overrides = read(local) if local.exists() else {}
    if set(overrides) - {"lead", "workers", "roles", "providers"}:
        raise ValueError("Unknown local settings section")
    for section, keys in (("lead", {"provider", "tier"}), ("workers", {"provider"})):
        changes = overrides.get(section, {})
        if not isinstance(changes, dict) or set(changes) - keys:
            raise ValueError(f"Invalid {section} override")
        policy[section].update(changes)
    for name, changes in overrides.get("roles", {}).items():
        if name not in roles or name == "lead" or set(changes) - {"tier", "provider"}:
            raise ValueError(f"Invalid role override: {name}")
        roles[name].update(changes)
    for name, mappings in overrides.get("providers", {}).items():
        if set(mappings) - set(TIERS):
            raise ValueError(f"Invalid model tier for {name}")
        providers.setdefault(name, {}).update(mappings)

    return policy, providers


def resolve_lead(parent, *, tier=None, provider=None, allow_cross_provider=False,
                 available=None, root=ROOT):
    """Preview a session preference. This operation never consumes a child slot."""
    policy, providers = settings(root)
    lead = policy["lead"]
    return candidate("session", "lead", parent,
                     provider if provider is not None else lead["provider"],
                     tier if tier is not None else lead["tier"],
                     policy, providers, allow_cross_provider, available, root)


def resolve(role, parent, *, tier=None, provider=None, active=0, depth=0,
            allow_cross_provider=False, available=None, root=ROOT, escalate=None):
    policy, providers = settings(root)
    defaults, roles = policy["defaults"], policy["roles"]
    if role == "lead" or role not in roles:
        raise ValueError(f"Expected a worker role, got {role}")
    if not (0 <= active < defaults["max_parallel_agents"]):
        raise ValueError("No free worker slot")
    if not (0 <= depth < defaults["max_delegation_depth"]):
        raise ValueError("Delegation depth exhausted")
    spec = roles[role]
    if provider is None:
        provider = spec.get("provider", policy["workers"]["provider"])
    if escalate and (tier is not None or escalate not in REASONS):
        raise ValueError("Escalation requires a known reason and no explicit tier")
    if tier is None:
        tier = spec.get("tier", defaults["tier"])
    if escalate:
        if tier not in TIERS[:-1]:
            raise ValueError("Cannot escalate an inherited or top tier")
        tier = TIERS[TIERS.index(tier) + 1]
    result = candidate("worker", role, parent, provider, tier, policy, providers,
                       allow_cross_provider, available, root)
    if escalate:
        result["escalation"] = escalate
    return result


def candidate(kind, role, parent, provider, tier, policy, providers,
              allow_cross_provider, available, root):
    brief = root / "agents" / f"{role}.md"
    if not brief.is_file():
        raise ValueError(f"Missing role brief: {role}")
    if provider == "inherit":
        provider = parent
    if not parent or parent == "inherit" or not isinstance(provider, str) or not provider:
        raise ValueError("Provide a concrete parent and target provider")
    cross = provider != parent
    if cross and not allow_cross_provider:
        raise ValueError("Cross-provider selection needs explicit opt-in")
    if tier == "inherit":
        if cross:
            raise ValueError("Cannot inherit the parent model across providers")
        target = {"model": None}
    else:
        if tier not in TIERS:
            raise ValueError(f"Unknown tier: {tier}")
        target = providers.get(provider, {}).get(tier)
        if not isinstance(target, dict):
            raise ValueError(f"No model mapping for {provider}/{tier}")
        if (set(target) - {"model", "effort"}
                or not isinstance(target.get("model"), str)
                or not target["model"].strip()):
            raise ValueError("Expected a model ID and optional effort")
        if "effort" in target and not isinstance(target["effort"], str):
            raise ValueError("Expected an effort label")
        if available is not None and target["model"] not in available:
            raise ValueError(f"Model unavailable: {target['model']}")
    return dict(kind=kind, role=role, brief=str(brief),
                access=policy["roles"][role]["access"], tier=tier,
                provider=provider, **target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role")
    parser.add_argument("--parent", required=True, help="Current provider key")
    parser.add_argument("--tier", choices=(*TIERS, "inherit"))
    parser.add_argument("--escalate", choices=REASONS)
    parser.add_argument("--provider")
    parser.add_argument("--active", type=int, default=0)
    parser.add_argument("--depth", type=int, default=0)
    parser.add_argument("--allow-cross-provider", action="store_true")
    parser.add_argument("--available", nargs="*", help="Live model IDs for the target provider")
    try:
        args = vars(parser.parse_args())
        if args["role"] == "lead":
            if args["active"] or args["depth"] or args["escalate"]:
                parser.error("Worker options cannot select a session lead")
            for key in ("role", "active", "depth", "escalate"):
                del args[key]
            result = resolve_lead(**args)
        else:
            result = resolve(**args)
        print(json.dumps(result, indent=2))
    except (KeyError, ValueError, TypeError, AttributeError, OSError, yaml.YAMLError) as exc:
        parser.error(f"Cannot resolve delegation: {exc}")
