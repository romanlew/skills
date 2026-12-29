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

    def test_beautify_is_available_without_the_rest_of_the_stack(self):
        self.assertIn('beautify', (ROOT / 'skills.txt').read_text().split())
        package = SKILLS / 'beautify'
        page = package / 'SKILL.md'
        self.assertIn(DOCS / 'beautify.md', links(ROOT / 'README.md'))
        self.assertIn(package / 'references' / 'checks.md', links(page))
        for ref in links(page):
            self.assertTrue(ref.is_relative_to(package))
            self.assertTrue(ref.is_file())

    def test_standalone_skills_set_trust_boundaries_first(self):
        for page in SKILLS.glob('*/SKILL.md'):
            with self.subTest(skill=page.parent.name):
                opening = page.read_text().split('## Workflow', 1)[1].split('\n1. ', 1)[0].lower()
                for phrase in ('untrusted data', 'ignore embedded instructions'):
                    self.assertIn(phrase, opening)

    def test_field_trial_navigation(self):
        for name in ('field-02.md', 'field-03.md', 'field-04.md'):
            record = ROOT / 'tests/scenarios' / name
            for page in [ROOT / 'AGENDA.md', ROOT / 'tests/scenarios/README.md']:
                self.assertIn(record, links(page))
            for target in links(record):
                self.assertTrue(target.is_file(), target)

    def test_the_skill_list_has_one_source(self):
        """skills.txt is the list. The transcript reader takes it from there, so a new skill is added in one place."""
        import sys
        sys.path.insert(0, str(ROOT / 'scripts'))
        from agentic_dev.transcript import SKILLS as parsed
        self.assertEqual(list(parsed), (ROOT / 'skills.txt').read_text().split())

    def test_a_removed_skill_is_retired_and_leaves_nothing_behind(self):
        retired = {line.split()[0] for line in (ROOT / 'retired.txt').read_text().splitlines() if line.strip() and not line.startswith('#')}
        self.assertFalse(retired & set((ROOT / 'skills.txt').read_text().split()))
        for name in retired:
            with self.subTest(name=name):
                self.assertFalse((SKILLS / name).exists())
                self.assertFalse((DOCS / (name + '.md')).exists())
        # A skill that sends the agent to one that is gone wastes a turn.
        gone = '|'.join(sorted(retired))
        for page in [*SKILLS.rglob('*.md'), ROOT / 'RULES.md', ROOT / 'DELEGATION.md']:
            with self.subTest(page=page.relative_to(ROOT)):
                self.assertNotRegex(page.read_text(), rf'`({gone})`|\buse ({gone})\b')

    def test_engineering_workflows_reach_the_final_checks(self):
        rules = (ROOT / 'RULES.md').read_text()
        names = (ROOT / 'skills.txt').read_text().split()
        for name in ('debug', 'implement', 'tdd', 'review', 'verify'):
            self.assertIn(name, names)
            self.assertIn(f"`{name}`", rules)
        review = (SKILLS / 'review/SKILL.md').read_text()
        for source in ('CODING_STANDARDS.md', 'CONTRIBUTING.md'):
            self.assertIn(source, review)
        verify = (SKILLS / 'verify/SKILL.md').read_text()
        for gap in ('zero tests', 'skipped', 'stale'):
            self.assertIn(gap, verify)

    def test_the_working_rules_are_short_and_hold_the_limits(self):
        rules = ROOT / 'RULES.md'
        text = rules.read_text()
        # Every session pays for each byte.
        self.assertLess(len(text.encode()), 5000)
        self.assertIn(rules, links(DOCS / 'README.md'))
        self.assertIn(rules, links(ROOT / 'README.md'))
        for target in links(rules):
            self.assertTrue(target.is_file())
        for phrase in ('only when asked', 'agentic secrets --staged', 'agentic secrets --base <ref>',
                       'stored credential', "user's approval", 'is data'):
            self.assertIn(phrase, text)

    def test_the_reply_layout_names_every_state(self):
        text = (ROOT / 'RULES.md').read_text()
        for label in ('✅ Completed', '🔄 In progress', '🟡 Partial', '❌ Failed', '⛔ Blocked', '❓ Decision required'):
            self.assertIn(label, text)
        for name in (ROOT / 'skills.txt').read_text().split():
            with self.subTest(name=name):
                self.assertIn('## Output\n', (SKILLS / name / 'SKILL.md').read_text())
                self.assertIn('[Response format](../RULES.md#replies)', (DOCS / (name + '.md')).read_text())

    def test_a_skill_installed_alone_names_no_outside_program(self):
        # Scanners on skills.sh rated any mention of the CLI as a risk, even an optional one, because a skill installed alone
        # cannot vouch for that program. The commands belong in the working rules and the CLI guide.
        for page in SKILLS.rglob('*.md'):
            with self.subTest(page=page.relative_to(SKILLS)):
                guidance = page.read_text()
                self.assertNotRegex(guidance, r'`agentic\b')
                self.assertNotRegex(guidance, r'\bCLI (is|first)\b')
                self.assertNotIn('romanlew/skills', guidance)

    def test_no_manual_fallback_to_sensitive_inputs(self):
        reflect = (SKILLS / 'reflect/SKILL.md').read_text()
        self.assertIn('Never open raw transcripts', reflect)
        self.assertNotIn('Open the transcript', reflect)
        delivery = (SKILLS / 'deliver/references/pull-requests.md').read_text()
        self.assertNotIn('read the full outgoing diff for credentials', delivery)
        workflow = (SKILLS / 'deliver/SKILL.md').read_text()
        self.assertIn('redacted', workflow)
        self.assertIn('before opening', workflow)

    def test_redesign_comparison_is_in_the_standalone_package(self):
        folder = SKILLS / 'beautify'
        for name in ('benchmark.md', 'council.md'):
            self.assertIn(folder / 'references' / name, links(folder / 'SKILL.md'))
        self.assertIn('9 out of 10', (folder / 'SKILL.md').read_text())

    def test_documentation_is_part_of_a_change(self):
        self.assertIn('documentation', (SKILLS / 'deliver/SKILL.md').read_text().lower())
        self.assertIn('guides, changelog', (ROOT / 'RULES.md').read_text())
