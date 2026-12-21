import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.resolve import ROOT, resolve, resolve_lead


class RoutingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copytree(ROOT / "agents", self.root / "agents")
        (self.root / "config").mkdir()
        for name in ("models.yaml", "delegation.yaml"):
            shutil.copy(ROOT / "config" / name, self.root / "config")

    def route(self, role="reviewer", parent="codex", **options):
        return resolve(role, parent, root=self.root, **options)

    def override(self, content):
        (self.root / "config/local.yaml").write_text(content)

    def lead(self, parent="codex", **options):
        return resolve_lead(parent, root=self.root, **options)

    def cli(self, *args):
        # Exercise the entry point without reading a developer's personal settings.
        script = self.root / "scripts/resolve.py"
        script.parent.mkdir(exist_ok=True)
        shutil.copy(ROOT / "scripts/resolve.py", script)
        return subprocess.run([sys.executable, str(script), *args], cwd=self.root,
                              capture_output=True, text=True)

    def test_cli_worker_capacity(self):
        args = ("reviewer", "--parent", "codex", "--active")
        free = self.cli(*args, "2")
        self.assertEqual(free.returncode, 0, free.stderr)
        self.assertEqual(json.loads(free.stdout)["role"], "reviewer")
        full = self.cli(*args, "3")
        self.assertNotEqual(full.returncode, 0)
        self.assertIn("No free worker slot", full.stderr)
        self.assertFalse(full.stdout)

    def test_cli_cross_provider_override(self):
        self.override("roles: {reviewer: {provider: claude}}")
        args = ("reviewer", "--parent", "codex")
        denied = self.cli(*args)
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("opt-in", denied.stderr)
        allowed = self.cli(*args, "--allow-cross-provider")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertEqual(json.loads(allowed.stdout)["provider"], "claude")

    def test_keep_current_session_by_default(self):
        for parent in ("codex", "claude", "other"):
            result = self.lead(parent)
            self.assertEqual((result["kind"], result["provider"], result["model"]),
                             ("session", parent, None))

    def test_explicit_session_and_worker_models(self):
        for provider, models in {
            "codex": ["gpt-6-luna", "gpt-6.1-terra", "gpt-6.2-sol", "gpt-6.3-astra"],
            "claude": ["claude-haiku-5-5", "claude-opus-5-5", "claude-opus-5-5", "claude-fable-5-2"],
        }.items():
            for tier, model in zip(("light", "standard", "deep", "lead"), models):
                with self.subTest(provider=provider, tier=tier):
                    self.assertEqual(self.lead(provider, tier=tier)["model"], model)
                    worker = self.route("reviewer", provider, tier=tier)
                    self.assertEqual((worker["kind"], worker["access"], worker["model"]),
                                     ("worker", "read", model))

    def test_mixed_session_and_workers(self):
        self.override("lead: {provider: claude, tier: lead}\n"
                      "workers: {provider: codex}\n"
                      "roles: {reviewer: {provider: inherit}}\n")
        with self.assertRaisesRegex(ValueError, "opt-in"):
            self.lead()
        self.assertEqual(self.lead(allow_cross_provider=True)["model"], "claude-fable-5-2")
        with self.assertRaisesRegex(ValueError, "opt-in"):
            self.route("tester", "claude")
        self.assertEqual(self.route("tester", "claude", allow_cross_provider=True)["model"],
                         "gpt-6.1-terra")
        self.assertEqual(self.route("reviewer", "claude")["model"], "claude-opus-5-5")
        self.assertEqual(self.route("reviewer", "codex")["model"], "gpt-6.2-sol")
        self.assertIsNone(self.lead(provider="inherit", tier="inherit")["model"])

    def test_session_rejects_unavailable_or_incompatible_target(self):
        with self.assertRaisesRegex(ValueError, "unavailable"):
            self.lead("claude", tier="lead", available=["claude-opus-5-5"])
        with self.assertRaisesRegex(ValueError, "Cannot inherit"):
            self.lead(provider="claude", allow_cross_provider=True)
        self.override("workers: {max_parallel_agents: 99}\n")
        with self.assertRaises(ValueError):
            self.route()

    def test_claude_tiers_carry_an_effort(self):
        for tier, effort in dict(light="low", standard="medium", deep="high", lead="high").items():
            with self.subTest(tier=tier):
                self.assertEqual(self.route("reviewer", "claude", tier=tier)["effort"], effort)
        self.assertNotIn("effort", self.route("reviewer", "codex"))

    def test_escalation_preserves_worker_scope(self):
        for role, reason, tier in (
            ("explorer", "conflict", "standard"),
            ("tester", "concurrency", "deep"),
            ("reviewer", "high-impact", "lead"),
            ("architect", "design-uncertainty", "lead"),
            ("debugger", "failed-attempts", "lead"),
        ):
            base = self.route(role)
            result = self.route(role, escalate=reason)
            self.assertEqual((result["tier"], result["escalation"]), (tier, reason))
            for key in ("kind", "role", "access", "provider", "brief"):
                self.assertEqual(result[key], base[key])

    def test_escalation_limits(self):
        for options in (dict(depth=1), dict(active=3), dict(tier="light"),
                        dict(available=["gpt-6.2-sol"])):
            with self.assertRaises(ValueError):
                self.route("architect", escalate="conflict", **options)
        with self.assertRaises(ValueError):
            self.route(escalate="size")
        for tier in ("inherit", "lead"):
            self.override(f"roles: {{reviewer: {{tier: {tier}}}}}\n")
            with self.assertRaises(ValueError):
                self.route(escalate="conflict")

    def test_role_defaults_across_providers(self):
        for role, tier in dict(explorer="light", researcher="standard",
                               architect="deep", implementer="deep",
                               tester="standard", reviewer="deep",
                               verifier="standard", debugger="deep").items():
            for parent in ("claude", "codex"):
                result = self.route(role, parent)
                self.assertEqual((result["provider"], result["tier"]), (parent, tier))
                self.assertTrue(Path(result["brief"]).is_file())
                self.assertTrue(result["model"])
        self.assertEqual(self.route("verifier")["access"], "read-execute")
        self.assertEqual(self.route()["access"], "read")

    def test_limits_and_parent_only_role(self):
        self.route(active=2)
        for options in (dict(active=3), dict(depth=1), dict(active=-1),
                        dict(role="lead"), dict(role="unknown"), dict(tier="huge")):
            with self.assertRaises(ValueError):
                self.route(**options)

    def test_inheritance_without_catalog(self):
        self.assertIsNone(self.route(parent="other", tier="inherit")["model"])
        with self.assertRaisesRegex(ValueError, "No model mapping"):
            self.route(parent="other")
        with self.assertRaises(ValueError):
            self.route(tier="inherit", provider="claude", allow_cross_provider=True)

    def test_unavailable_never_substituted(self):
        for available in ([], ["gpt-6-luna"]):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                self.route("architect", available=available)
        self.assertEqual(self.route("explorer", available=["gpt-6-luna"])["model"], "gpt-6-luna")

    def test_local_and_task_precedence(self):
        self.override("roles:\n  reviewer: {provider: claude, tier: deep}\n"
                      "providers:\n  codex:\n    deep: {model: custom, effort: high}\n")
        with self.assertRaisesRegex(ValueError, "opt-in"):
            self.route()
        self.assertEqual(self.route(allow_cross_provider=True)["model"], "claude-opus-5-5")
        route = self.route(provider="codex")
        self.assertEqual((route["model"], route["effort"]), ("custom", "high"))
        self.assertEqual(self.route(provider="inherit", tier="light")["model"], "gpt-6-luna")

    def test_overrides_cannot_grant_access(self):
        self.override("roles:\n  reviewer: {access: scoped-write}\n")
        with self.assertRaises(ValueError):
            self.route()


if __name__ == "__main__":
    unittest.main()
