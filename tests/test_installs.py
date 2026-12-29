import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'scripts/agentic'
TOOLS = ROOT / 'scripts/install_tools.py'
NAMES = sorted(path.name for path in (ROOT / 'skills').iterdir() if path.is_dir())


class InstallationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.env = {key: value for key, value in os.environ.items() if key not in ('CLAUDE_CONFIG_DIR', 'CODEX_HOME', 'XDG_STATE_HOME')}
        self.env['HOME'] = str(self.home)
        self.project = self.home / 'project'
        self.project.mkdir()

    def install(self, folder, skills=None, block=True):
        target = self.home / folder
        for name in NAMES:
            shutil.copytree(ROOT / 'skills' / name, (skills or target / 'skills') / name)
        if block:
            page = target / ('AGENTS.md' if folder == '.codex' else 'CLAUDE.md')
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text('# Mine\n')
            subprocess.run([sys.executable, TOOLS, '--apply', page], check=True, env=self.env)
        return target

    def run_cli(self, *args, code=0, env=None):
        done = subprocess.run([CLI, args[0], '--format', 'json', '--max-chars', '20000', *args[1:]], cwd=self.project,
                              capture_output=True, text=True, env=env or self.env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return json.loads(done.stdout)

    def test_restored_names_leave_personal_skills_in_place(self):
        profile = self.install('.claude')
        copies = {}
        for name in ('debug', 'implement', 'review', 'tdd', 'verify'):
            page = profile / 'skills' / name / 'SKILL.md'
            copies[page] = f'---\nname: {name}\ndescription: Personal notes.\n---\n'
            page.write_text(copies[page])
        status = self.run_cli('doctor')
        self.assertEqual(status['warnings'], [])
        self.assertIn('personal copies', status['installations'][0])
        for args in [('sync', '--dry-run'), ('sync',), ('sync',), ('uninstall', '--apply')]:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                for page, mine in copies.items():
                    self.assertEqual(page.read_text(), mine)
                    self.assertIn(page.parent.name, str(result['skipped']))

    def test_sync_adds_evaluate_to_an_existing_profile(self):
        profile = self.install('.claude')
        package = profile / 'skills/evaluate'
        if package.exists():
            shutil.rmtree(package)
        page = profile / 'CLAUDE.md'
        page.write_text(page.read_text().replace('Lead with the outcome', 'Lead with a story') + '# Personal notes\n')
        self.run_cli('sync')
        self.assertIn('Lead with the outcome', page.read_text())
        self.assertTrue(page.read_text().startswith('# Mine\n'))
        self.assertTrue(page.read_text().endswith('# Personal notes\n'))
        self.assertEqual((package / 'SKILL.md').read_bytes(), (ROOT / 'skills/evaluate/SKILL.md').read_bytes())
        self.assertEqual(self.run_cli('sync')['changed'], 'nothing to update')

    def test_no_installation(self):
        data = self.run_cli('doctor')
        self.assertEqual(data['installations'], ['none found'])
        self.assertEqual(data['cli_link'], 'absent')
        self.assertEqual(self.run_cli('sync')['changed'], 'nothing to update')
        self.assertNotIn('next', self.run_cli('context'))

    def test_every_config_directory_is_compared(self):
        self.install('.claude')
        second = self.install('.claude_work')
        self.install('.codex', skills=self.home / '.agents/skills')
        (self.home / '.claude_empty').mkdir()
        (self.home / '.claude_empty/CLAUDE.md').write_text('# Other notes\n')
        data = self.run_cli('doctor')
        self.assertEqual(data['installations'], [
            '~/.claude: skills current, instructions current', '~/.claude_empty: not installed',
            '~/.claude_work: skills current, instructions current', '~/.codex: skills current, instructions current'])
        self.assertEqual((data['warnings'], data['cli_link']), ([], 'current'))

        (second / 'skills/research/SKILL.md').write_text('old\n')
        shutil.rmtree(second / 'skills/reflect')
        page = second / 'CLAUDE.md'
        page.write_text(page.read_text().replace('Lead with the outcome', 'Lead with a story'))
        data = self.run_cli('doctor')
        self.assertIn('~/.claude_work: skills differ (reflect, research), instructions outdated', data['installations'])
        self.assertEqual(data['warnings'], ['agentic sync (~/.claude_work differ from the checkout)'])
        self.assertEqual(self.run_cli('context')['next'], ['agentic sync (~/.claude_work differ from the checkout)'])

        preview = self.run_cli('sync', '--dry-run')
        self.assertEqual(len(preview['changed']), 3)
        self.assertEqual((second / 'skills/research/SKILL.md').read_text(), 'old\n')

        result = self.run_cli('sync')
        self.assertEqual(sorted(result['changed']), [
            '~/.claude_work/CLAUDE.md: updated instruction block', '~/.claude_work/skills/reflect: updated',
            '~/.claude_work/skills/research: updated'])
        self.assertEqual(result['skipped'], ['~/.claude_empty: not installed, run install.sh to add it'])
        self.assertIn('# Mine', page.read_text())
        self.assertEqual((self.home / '.claude_empty/CLAUDE.md').read_text(), '# Other notes\n')
        self.assertFalse(subprocess.run(['diff', '-qr', ROOT / 'skills', second / 'skills']).returncode)
        self.assertEqual(self.run_cli('doctor')['warnings'], [])
        self.assertEqual(self.run_cli('sync')['changed'], 'nothing to update')

    def test_config_directory_outside_the_home_pattern(self):
        other = self.install('elsewhere/agent')
        (other / 'skills/plan/SKILL.md').write_text('old\n')
        self.assertEqual(self.run_cli('doctor')['installations'], ['none found'])
        env = dict(self.env, CLAUDE_CONFIG_DIR=str(other))
        self.assertIn('skills differ (plan)', self.run_cli('doctor', env=env)['installations'][0])

    def test_same_named_skill_of_another_product_is_left_alone(self):
        foreign = self.home / '.claude/skills/research'
        foreign.mkdir(parents=True)
        (foreign / 'SKILL.md').write_text('---\nname: research\ndescription: Another product.\n---\n')
        self.assertEqual(self.run_cli('doctor')['installations'], ['~/.claude: not installed'])
        self.run_cli('sync')
        self.assertIn('Another product', (foreign / 'SKILL.md').read_text())

    def test_six_foreign_skills_with_stack_names_are_left_alone(self):
        for name in NAMES[:6]:
            folder = self.home / '.claude/skills' / name
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').write_text(f'---\nname: {name}\ndescription: Another product.\n---\n')
        self.assertEqual(self.run_cli('doctor')['installations'], ['~/.claude: not installed'])
        self.run_cli('sync')
        self.assertIn('Another product', (self.home / '.claude/skills' / NAMES[0] / 'SKILL.md').read_text())
        self.assertEqual(len(list((self.home / '.claude/skills').iterdir())), 6)

    def test_replaced_copies_are_kept_and_failures_are_reported(self):
        target = self.install('.claude')
        (target / 'skills/research/SKILL.md').write_text('my own edits\n')
        (target / 'skills/plan/my-notes.md').write_text('notes\n')
        result = self.run_cli('sync')
        kept = Path(result['previous_copies'][0].replace('~', str(self.home), 1))
        self.assertEqual(kept.parent, target / 'agentic-dev-backup')
        self.assertEqual((kept / 'research/SKILL.md').read_text(), 'my own edits\n')
        self.assertEqual((kept / 'plan/my-notes.md').read_text(), 'notes\n')
        self.assertEqual(self.run_cli('doctor')['warnings'], [])

        (target / 'skills/reflect/SKILL.md').write_text('old\n')
        (target / 'skills').chmod(0o555)
        self.addCleanup((target / 'skills').chmod, 0o755)
        result = self.run_cli('sync')
        self.assertEqual(result['changed'], 'nothing to update')
        self.assertIn('~/.claude/skills/reflect: ', result['skipped'][0])
        self.assertEqual((target / 'skills/reflect/SKILL.md').read_text(), 'old\n')
        self.assertFalse(list((target / 'skills').glob('.*agentic-sync')))

    def test_linked_skills_folder_is_never_written_through(self):
        target = self.install('.claude')
        real = self.home / 'elsewhere'
        (target / 'skills').rename(real)
        (target / 'skills').symlink_to(real)
        (real / 'research/SKILL.md').write_text('shared copy\n')
        result = self.run_cli('sync')
        self.assertEqual(result['changed'], 'nothing to update')
        self.assertEqual(result['skipped'], ['~/.claude/skills: symbolic link, left alone'])
        self.assertEqual((real / 'research/SKILL.md').read_text(), 'shared copy\n')

    def test_block_without_skills_and_linked_skills(self):
        self.install('.claude')
        shutil.rmtree(self.home / '.claude/skills')
        (self.home / '.claude/skills').mkdir()
        self.assertEqual(self.run_cli('doctor')['installations'], ['~/.claude: skills not installed, instructions current'])
        shutil.rmtree(self.home / '.claude/skills')
        (self.home / '.claude/skills').symlink_to(ROOT / 'skills')
        self.assertEqual(self.run_cli('doctor')['installations'], ['~/.claude: skills current, instructions current'])

    def guard_settings(self, folder):
        settings = self.home / folder / 'settings.json'
        settings.write_text(json.dumps(dict(model='x', hooks=dict(
            PreToolUse=[dict(matcher='Bash', hooks=[dict(type='command', command=f'{CLI} guard hook')])],
            Stop=[dict(hooks=[dict(type='command', command=f'{CLI} guard hook'),
                              dict(type='command', command='other stop')])]))))
        return settings

    def test_uninstall_previews_then_moves_everything_it_installed(self):
        target = self.install('.claude')
        self.install('.codex', skills=self.home / '.agents/skills')
        (target / 'skills/mine').mkdir()
        (target / 'skills/mine/SKILL.md').write_text('my own skill\n')
        (target / 'skills/research/SKILL.md').write_text('my own edits\n')
        settings = self.guard_settings('.claude')
        before = self.run_cli('uninstall')
        self.assertEqual(before['mode'], 'preview')
        self.assertIn('--apply', before['next'])
        self.assertIn('~/.local/bin/agentic: would remove CLI link', before['changed'])
        self.assertTrue((target / 'skills/research/SKILL.md').is_file())
        self.assertIn('agentic-dev:start', (target / 'CLAUDE.md').read_text())
        self.assertTrue((self.home / '.local/bin/agentic').is_symlink())
        self.assertIn('guard hook', settings.read_text())

        after = self.run_cli('uninstall', '--apply')
        self.assertEqual(after['mode'], 'applied')
        self.assertEqual(sorted(path.name for path in (target / 'skills').iterdir()), ['mine'])
        self.assertEqual(list((self.home / '.agents/skills').iterdir()), [])
        kept = Path([item for item in after['previous_copies'] if '.claude' in item][0].replace('~', str(self.home), 1))
        self.assertEqual((kept / 'research/SKILL.md').read_text(), 'my own edits\n')
        self.assertEqual(sorted(path.name for path in kept.iterdir()), NAMES)
        self.assertEqual((target / 'CLAUDE.md').read_text(), '# Mine\n')
        self.assertEqual((self.home / '.codex/AGENTS.md').read_text(), '# Mine\n')
        self.assertFalse((self.home / '.local/bin/agentic').exists())
        left = json.loads(settings.read_text())
        self.assertEqual(left, dict(model='x', hooks=dict(Stop=[dict(hooks=[dict(type='command', command='other stop')])])))
        self.assertEqual(self.run_cli('uninstall')['changed'], 'nothing installed')
        self.assertEqual(self.run_cli('doctor')['cli_link'], 'absent')

    def test_uninstall_leaves_foreign_skills_links_and_another_cli(self):
        foreign = self.home / '.claude/skills/research'
        foreign.mkdir(parents=True)
        (foreign / 'SKILL.md').write_text('---\nname: research\ndescription: Another product.\n---\n')
        linked = self.install('.claude_work')
        real = self.home / 'elsewhere'
        (linked / 'skills').rename(real)
        (linked / 'skills').symlink_to(real)
        link = self.home / '.local/bin/agentic'
        link.unlink()
        link.write_text('another tool\n')
        result = self.run_cli('uninstall', '--apply')
        self.assertIn('Another product', (foreign / 'SKILL.md').read_text())
        self.assertEqual(len(list(real.iterdir())), len(NAMES))
        self.assertEqual(link.read_text(), 'another tool\n')
        skipped = '\n'.join(result['skipped'])
        for expected in ('~/.claude/skills: research not recognized as this stack', '~/.claude_work/skills: symbolic link',
                         '~/.local/bin/agentic: points elsewhere'):
            self.assertIn(expected, skipped)
        self.assertEqual(result['changed'], ['~/.claude_work/CLAUDE.md: removed instruction block'])

    def test_a_file_that_held_only_the_block_is_removed_and_line_endings_are_kept(self):
        target = self.install('.claude')
        (target / 'CLAUDE.md').unlink()
        subprocess.run([sys.executable, TOOLS, '--apply', target / 'CLAUDE.md'], check=True, env=self.env)
        page = self.home / '.codex/AGENTS.md'
        page.parent.mkdir()
        page.write_bytes(b'Before\r\n')
        subprocess.run([sys.executable, TOOLS, '--apply', page], check=True, env=self.env)
        page.write_bytes(page.read_bytes() + b'After\r\n')
        self.run_cli('uninstall', '--apply')
        self.assertFalse((target / 'CLAUDE.md').exists())
        self.assertEqual(page.read_bytes(), b'Before\r\n\r\nAfter\r\n')

    def test_retired_skill_is_moved_away_on_sync_inside_an_installation_only(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from agentic_dev import installs, inventory
        target = self.install('.claude')
        old = '---\nname: old-skill\ndescription: Shipped once.\n---\nretired\n'
        mine = target / 'skills/older-skill/SKILL.md'
        mine.parent.mkdir()
        mine.write_text('---\nname: older-skill\ndescription: My own skill.\n---\n')
        for folder in (target / 'skills/old-skill', self.home / '.claude_other/skills/old-skill'):
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').write_text(old)
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(inventory, 'retired', lambda: {'old-skill': {'2428f8d90dc6'}, 'older-skill': {'2428f8d90dc6'}}):
            self.assertIn('retired skills present (old-skill)', installs.describe(installs.inspect()[0]))
            self.assertIn('agentic sync', installs.summary()[1][0])
            dry = installs.sync(mock.Mock(dry_run=True))
            self.assertIn('retired, would move', dry['changed'][0])
            self.assertTrue((target / 'skills/old-skill').is_dir())
            done = installs.sync(mock.Mock(dry_run=False))
            self.assertIn('~/.claude/skills/old-skill: retired, moved to', done['changed'][0])
            self.assertFalse((target / 'skills/old-skill').exists())
            kept = Path(done['previous_copies'][0].replace('~', str(self.home), 1))
            self.assertEqual((kept / 'old-skill/SKILL.md').read_text(), old)
            # A skill of the user that shares a retired name stays, and the report says so.
            self.assertTrue(mine.is_file())
            self.assertIn('older-skill: not from this stack, left alone', ' '.join(done['skipped']))
            self.assertTrue((self.home / '.claude_other/skills/old-skill/SKILL.md').is_file())
            self.assertEqual(installs.summary()[1], [])

    def linked(self):
        """The layout of the skills CLI: one real copy in .agents, a link to it for Claude Code. Returns the links."""
        self.install('.codex', skills=self.home / '.agents/skills')
        target = self.install('.claude')
        shutil.rmtree(target / 'skills')
        (target / 'skills').mkdir()
        old = self.home / '.agents/skills/old-skill'
        old.mkdir()
        (old / 'SKILL.md').write_text('---\nname: old-skill\ndescription: Shipped once.\n---\nretired\n')
        for name in (*NAMES, 'old-skill'):
            (target / 'skills' / name).symlink_to(f'../../.agents/skills/{name}')
        # A dead link that points anywhere else belongs to someone else.
        (target / 'skills/older-skill').symlink_to('/nowhere/older-skill')
        return target / 'skills'

    def test_a_link_to_a_retired_copy_goes_with_it(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from agentic_dev import installs, inventory
        links = self.linked()
        names = {'old-skill': {'2428f8d90dc6'}, 'older-skill': {'2428f8d90dc6'}}
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(inventory, 'retired', lambda: names), \
                mock.patch.object(installs, 'retired', lambda: names):
            dry = installs.sync(mock.Mock(dry_run=True))
            self.assertIn('~/.claude/skills/old-skill: would remove the link to the moved copy', dry['changed'])
            self.assertTrue((links / 'old-skill').exists())
            done = installs.sync(mock.Mock(dry_run=False))
            self.assertIn('~/.claude/skills/old-skill: removed the link to the moved copy', done['changed'])
            self.assertNotIn('old-skill', ' '.join(done.get('skipped', [])))
            self.assertFalse((links / 'old-skill').is_symlink())
            self.assertTrue((links / 'older-skill').is_symlink())
            self.assertTrue((links / 'explain/SKILL.md').is_file())
            # An earlier version moved the copy and left the link behind.
            (links / 'old-skill').symlink_to('../../.agents/skills/old-skill')
            self.assertEqual(installs.sync(mock.Mock(dry_run=False))['changed'],
                             ['~/.claude/skills/old-skill: removed the link to the moved copy'])
            self.assertEqual(installs.sync(mock.Mock(dry_run=False))['changed'], 'nothing to update')

    def test_uninstall_takes_the_links_to_its_copies_along(self):
        links = self.linked()
        self.run_cli('uninstall', '--apply')
        self.assertEqual([path.name for path in links.iterdir() if path.name in NAMES], [])
        self.assertTrue((links / 'older-skill').is_symlink())

    def test_retired_names_are_validated(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from agentic_dev import inventory
        self.assertFalse(set(inventory.retired()) & set(NAMES))
        with mock.patch.object(inventory, 'retired', lambda: {'research': {'x'}}):
            with self.assertRaises(ValueError):
                inventory.inventory()

if __name__ == '__main__':
    unittest.main()
