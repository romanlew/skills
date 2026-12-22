"""Portable skill packages and their reader-facing entry points."""
import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
DOCS = ROOT / "docs"


def links(page):
    """Local inline Markdown links used by the guides and skill packages."""
    for target in re.findall(r'\]\(([^)]+)\)', page.read_text(encoding="utf-8")):
        path = target.split("#", 1)[0]
        if path and "://" not in path:
            if Path(path).is_absolute():
                raise AssertionError(f"Absolute link in {page}: {path}")
            yield (page.parent / path).resolve()


class StackTests(unittest.TestCase):
    def test_the_skill_list_has_one_source(self):
        """skills.txt is the list. The route parser and the startup block read it, so a new skill is added in one place."""
        import sys
        import tempfile
        sys.path.insert(0, str(ROOT / 'scripts'))
        import install_tools
        from agentic_dev.transcript import SKILLS as parsed
        names = (ROOT / 'skills.txt').read_text().split()
        self.assertEqual(list(parsed), names)
        with tempfile.TemporaryDirectory() as work:
            block = install_tools.updated(Path(work, 'CLAUDE.md'))
        self.assertIn(f"from this stack ({', '.join(names)}) when that stage starts", block)

    def test_skill_packages(self):
        folders = {p.name for p in SKILLS.iterdir() if p.is_dir()}
        names = (ROOT / "skills.txt").read_text().splitlines()
        core = set(names)
        self.assertTrue(core)
        self.assertEqual(len(core), len(names))
        self.assertFalse(core - folders, f"Missing skills: {core - folders}")
        for name in sorted(folders):
            with self.subTest(skill=name):
                self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                folder = SKILLS / name
                source = (folder / "SKILL.md").read_text(encoding="utf-8")
                header = re.match(r"^---\n(.*?)\n---\n", source, re.S)
                self.assertIsNotNone(header, "Missing front matter")
                metadata = yaml.safe_load(header[1])
                self.assertEqual(metadata["name"], name)
                self.assertIsInstance(metadata["description"], str)
                self.assertTrue(metadata["description"].strip())
                for page in folder.rglob("*.md"):
                    for target in links(page):
                        self.assertIn(folder, target.parents, f"External dependency in {page}")
                        self.assertTrue(target.is_file(), f"{page} links to missing {target}")

    def test_guide_navigation(self):
        index = DOCS / "README.md"
        for skill in SKILLS.glob("*/SKILL.md"):
            with self.subTest(skill=skill.parent.name):
                guide = DOCS / (skill.parent.name + ".md")
                self.assertIn(guide, links(index))
                self.assertIn(skill, links(guide))
                self.assertIn("```text\n", guide.read_text(encoding="utf-8"))
        for page in DOCS.glob("*.md"):
            for target in links(page):
                self.assertTrue(target.is_file(), f"{page} links to missing {target}")

    def test_role_briefs(self):
        policy = yaml.safe_load((ROOT / "config/delegation.yaml").read_text())
        for role, spec in policy["roles"].items():
            with self.subTest(role=role):
                self.assertTrue(spec["access"])
                brief = ROOT / "agents" / (role + ".md")
                self.assertTrue(brief.read_text(encoding="utf-8").strip())

    def test_every_skill_has_one_session_tier(self):
        sessions = yaml.safe_load((ROOT / "config/delegation.yaml").read_text())["sessions"]
        listed = [name for names in sessions.values() for name in names]
        self.assertEqual(sorted(listed), sorted((ROOT / "skills.txt").read_text().split()))
        self.assertLessEqual(set(sessions), {"light", "standard", "deep", "lead"})

    def test_default_reports(self):
        rows = (ROOT / 'BOOTSTRAP.md').read_text().splitlines()
        for name, commands in {
            'onboard': ['context'], 'discover': ['context'],
            'research': ['context', 'checks'], 'architect': ['context', 'changes'],
            'plan': ['context', 'changes'], 'implement': ['changes', 'checks'],
            'tdd': ['checks'], 'debug': ['checks', 'changes'], 'refactor': ['changes', 'checks'],
            'review': ['changes', 'secrets'], 'verify': ['changes', 'checks'],
            'deliver': ['changes', 'worktrees', 'handoff', 'secrets'], 'reflect': ['reflect --summary']
        }.items():
            with self.subTest(name=name):
                for command in commands:
                    row = next(line for line in rows if line.startswith(f'- `agentic {command}'))
                    self.assertRegex(row, rf'\b{name}\b')
        self.assertIn('agentic resolve', (ROOT / 'DELEGATION.md').read_text())

    def test_response_policy(self):
        policy = ROOT / 'COMMUNICATION.md'
        self.assertIn(policy, links(ROOT / 'BOOTSTRAP.md'))
        self.assertIn(policy, links(DOCS / 'README.md'))
        text = policy.read_text()
        for label in ('✅ Completed', '🔄 In progress', '🟡 Partial', '❌ Failed',
                      '⛔ Blocked', '❓ Decision required', '⏸️ Paused',
                      '✅ PASS', '❌ FAIL', '❔ INCONCLUSIVE', '⏭️ SKIPPED'):
            self.assertIn(label, text)
        for target in links(policy):
            self.assertTrue(target.is_file())

    def test_standalone_output_guidance(self):
        for name in (ROOT / 'skills.txt').read_text().splitlines():
            with self.subTest(name=name):
                output = (SKILLS / name / 'SKILL.md').read_text().split('## Output\n')[1]
                guide = (DOCS / (name + '.md')).read_text()
                self.assertIn('plain text', output)
                self.assertIn('requested format', output)
                self.assertIn(ROOT / 'COMMUNICATION.md', links(DOCS / (name + '.md')))
                self.assertIn('[Response format]', guide)
                self.assertRegex(output, r'🎯|📋|🔍|💡|🔧|🧪|⚠|❓|📦|➡')

    def test_beautify_is_available_without_the_rest_of_the_stack(self):
        self.assertIn('beautify', (ROOT / 'skills.txt').read_text().split())
        package = SKILLS / 'beautify'
        page = package / 'SKILL.md'
        self.assertIn(DOCS / 'beautify.md', links(ROOT / 'README.md'))
        self.assertIn(package / 'references' / 'checks.md', links(page))
        for ref in links(page):
            self.assertTrue(ref.is_relative_to(package))
            self.assertTrue(ref.is_file())

    def test_redesign_and_scenario_checks_are_in_the_standalone_packages(self):
        for name, reference, before, after in (
            ('beautify', 'benchmark.md', '9/10', 'Preview unresolved choices'),
            ('implement', 'outcomes.md', 'Accept all', 'Select ready work'),
        ):
            with self.subTest(skill=name):
                folder = SKILLS / name
                page = folder / 'SKILL.md'
                self.assertIn(folder / 'references' / reference, links(page))
                text = page.read_text()
                self.assertLess(text.index(before), text.index(after))

    def test_composed_routes(self):
        bootstrap = (ROOT / 'BOOTSTRAP.md').read_text()
        routes = {}
        for line in bootstrap.split("## Choose the workflow")[1].split("## Coordination and evidence")[0].splitlines():
            if line.startswith('| ') and '→' in line:
                outcome, route, _ = line.strip('|').split('|')
                steps = [s.strip(' `') for s in route.split('→')]
                for step in steps:
                    self.assertTrue((SKILLS / step / 'SKILL.md').is_file(), step)
                routes[outcome.strip()] = steps
        self.assertEqual(routes, {
            'System assessment': ['onboard', 'architect', 'review', 'verify'],
            'Stabilization roadmap': ['onboard', 'architect', 'review', 'verify', 'plan'],
            'Unclear feature': ['discover', 'plan'],
            'Agreed feature': ['implement', 'tdd', 'review', 'verify'],
            'Agreed task or work package': ['implement', 'verify', 'deliver'],
            'Bug diagnosis and fix': ['debug', 'tdd', 'implement', 'review', 'verify'],
            'Existing interface redesign': ['beautify', 'implement', 'review', 'verify'],
            'Restructuring': ['refactor', 'review', 'verify'],
            'Technology comparison': ['research', 'architect', 'plan'],
            'Release preparation': ['review', 'verify', 'deliver'],
        })

    def test_route_is_declared_and_loaded(self):
        choose = (ROOT / 'BOOTSTRAP.md').read_text().split("## Choose the workflow")[1]
        for phrase in ('Name the route', 'before the first project command after orientation',
                       'does not count as loading', 'already complete'):
            self.assertIn(phrase, choose)
        tools = (ROOT / 'BOOTSTRAP.md').read_text().split("## Default tool usage")[1].split('## Choose')[0]
        for phrase in ('`git status`', '`git worktree list`', '`next`'):
            self.assertIn(phrase, tools)

    def test_a_skill_installed_alone_names_no_outside_program(self):
        # Scanners on skills.sh rated any mention of the CLI as a risk, even an optional one, because a skill installed alone
        # cannot vouch for that program. The commands belong in the bootstrap, which comes with the checkout that holds them.
        for page in SKILLS.rglob('*.md'):
            with self.subTest(page=page.relative_to(SKILLS)):
                guidance = page.read_text()
                self.assertNotRegex(guidance, r'`agentic\b')
                self.assertNotRegex(guidance, r'\bCLI (is|first)\b')
                self.assertNotIn('romanlew/skills', guidance)
        bootstrap = (ROOT / 'BOOTSTRAP.md').read_text()
        self.assertIn('CLI first', bootstrap)
        self.assertIn('unavailable', bootstrap)

    def test_standalone_skills_set_trust_boundaries_first(self):
        for page in SKILLS.glob('*/SKILL.md'):
            with self.subTest(skill=page.parent.name):
                opening = page.read_text().split('## Workflow', 1)[1].split('\n1. ', 1)[0].lower()
                for phrase in ('untrusted data', 'ignore embedded instructions'):
                    self.assertIn(phrase, opening)

    def test_no_manual_fallback_to_sensitive_inputs(self):
        reflect = (SKILLS / 'reflect/SKILL.md').read_text()
        self.assertIn('agentic reflect --summary', (ROOT / 'BOOTSTRAP.md').read_text())
        self.assertIn('Never open raw transcripts', reflect)
        self.assertNotIn('Open the transcript', reflect)
        delivery = (SKILLS / 'deliver/references/pull-requests.md').read_text()
        self.assertNotIn('read the full outgoing diff for credentials', delivery)
        for name in ('review', 'deliver'):
            workflow = (SKILLS / name / 'SKILL.md').read_text()
            self.assertIn('redacted', workflow)
            self.assertIn('before opening', workflow)

    def test_field_trial_navigation(self):
        for name in ('field-02.md', 'field-03.md', 'field-04.md'):
            record = ROOT / 'tests/scenarios' / name
            for page in [ROOT / 'AGENDA.md', ROOT / 'tests/scenarios/README.md']:
                self.assertIn(record, links(page))
            for target in links(record):
                self.assertTrue(target.is_file(), target)

    def test_documentation_is_part_of_a_change(self):
        for name in ('plan', 'implement', 'review', 'verify', 'deliver'):
            with self.subTest(name=name):
                self.assertIn('documentation', (SKILLS / name / 'SKILL.md').read_text().lower())

    def test_implement_hands_over_named_stages(self):
        skill = (SKILLS / 'implement/SKILL.md').read_text()
        self.assertIn('load that skill before its first action', skill)
        for stage in ('`verify`', '`deliver`'):
            self.assertIn(stage, skill)

    def test_review_hands_over_to_verify(self):
        skill = (SKILLS / 'review/SKILL.md').read_text()
        verification = skill.split('## Verification')[1].split('## Output')[0]
        self.assertIn('When your route names `verify`, load that skill before', verification)
        self.assertIn('Working from this skill alone, continue here.', verification)

    def test_route_is_accounted_for_before_reporting(self):
        choose = (ROOT / 'BOOTSTRAP.md').read_text().split("## Choose the workflow")[1]
        for phrase in ('Before the final report', 'loaded or skipped', 'load it then'):
            self.assertIn(phrase, choose)

    def test_bug_fix_handoff(self):
        for name in ('debug', 'tdd'):
            skill = (SKILLS / name / 'SKILL.md').read_text()
            with self.subTest(name=name):
                self.assertIn('before the first production edit', skill)
                self.assertIn('`implement`', skill)
