import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/agentic"


class AgenticTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'work'
        self.root.mkdir()
        # Reports read user-level installations. Point them at an empty home so results never depend on this machine.
        self.env = {key: value for key, value in os.environ.items() if key not in ('CLAUDE_CONFIG_DIR', 'CODEX_HOME', 'XDG_STATE_HOME')}
        self.env['HOME'] = str(self.root.parent / 'home')
        Path(self.env['HOME']).mkdir()
        self.cli = CLI

    def run_cli(self, *args, code=0):
        p = subprocess.run([self.cli, *args], cwd=self.root, capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, code, p.stderr + p.stdout[:300])
        return p.stdout

    def report(self, *args, code=0):
        return json.loads(self.run_cli(args[0], '--format', 'json', *args[1:], code=code))

    def git(self, *args):
        return subprocess.check_output(['git', '-c', 'user.name=Test', '-c',
            'user.email=test@example.com', *args], cwd=self.root, text=True).strip()

    def repo(self):
        self.git('init', '-q', '-b', 'main')
        (self.root / 'old file').write_text('one\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'initial')

    def test_inventory(self):
        items = self.report('skills', 'list')['skills']
        self.assertEqual([s['name'] for s in items][:2], ['explain', 'evaluate'])
        self.assertIn('references/decisions.md', self.run_cli('skills', 'references', 'architect'))
        self.assertIn('# Objective', self.run_cli('skills', 'show', 'plan'))
        self.assertIn('valid', self.run_cli('skills', 'validate'))
        self.assertIn('reviewer', self.run_cli('resolve', 'reviewer', '--parent', 'codex'))
        self.assertIn('unknown', self.run_cli('doctor'))

    def test_broken_checkout(self):
        for name in ['scripts', 'skills']:
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy(ROOT / 'skills.txt', self.root)
        self.cli = self.root / 'scripts/agentic'
        shutil.rmtree(self.root / 'skills/plan')
        (self.root / 'skills/extra').mkdir()
        (self.root / 'skills/architect/references/decisions.md').unlink()
        errors = self.run_cli('skills', 'validate', code=1)
        for word in ('plan', 'extra', 'decisions.md'):
            self.assertIn(word, errors)

    def test_validate_names_a_wrong_header_and_a_reference_outside_the_package(self):
        for name in ['scripts', 'skills']:
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy(ROOT / 'skills.txt', self.root)
        self.cli = self.root / 'scripts/agentic'
        page = self.root / 'skills/plan/SKILL.md'
        page.write_text(page.read_text().replace('name: plan', 'name: planner', 1))
        guide = self.root / 'skills/explain/SKILL.md'
        guide.write_text(guide.read_text() + '\nSee [the stack](../../RULES.md) and [the web](https://example.com).\n')
        errors = self.run_cli('skills', 'validate', code=1)
        self.assertIn('plan: expected matching name and single-line description', errors)
        self.assertIn('explain/SKILL.md: invalid reference ../../RULES.md', errors)
        self.assertNotIn('example.com', errors)

    def test_budget(self):
        for fmt in ('text', 'json'):
            out = self.run_cli('skills', 'list', '--format', fmt, '--max-chars', '300')
            self.assertLessEqual(len(out), 300)
            self.assertIn('truncated', out)
            if fmt == 'json':
                self.assertTrue(json.loads(out)['truncated'])

    def test_context(self):
        self.repo()
        (self.root / 'AGENTS.md').touch()
        app = self.root / 'app'
        app.mkdir()
        (app / 'CLAUDE.md').touch()
        (app / 'main.py').touch()
        (app / 'package.json').write_text('{"scripts":{"test":"secret-body"}}')
        (app / 'node_modules').mkdir()
        (app / 'node_modules/AGENTS.md').touch()
        (app / 'link').symlink_to(self.root)
        out = self.run_cli('context', '--path', 'app')
        for word in ('AGENTS.md', 'app/CLAUDE.md', 'Python', 'test', 'main.py'):
            self.assertIn(word, out)
        for word in ('secret-body', 'node_modules', 'link/'):
            self.assertNotIn(word, out)
        self.run_cli('context', '--path', '..', code=1)

    def test_context_names_next_reports(self):
        self.repo()
        self.assertNotIn('next', self.report('context'))
        (self.root / 'old file').write_text('two\n')
        (self.root / 'new').touch()
        self.git('worktree', 'add', '-q', '-b', 'side', str(self.root.parent / (self.root.name + '-side')))
        self.addCleanup(shutil.rmtree, self.root.parent / (self.root.name + '-side'), True)
        hints = self.report('context')['next']
        self.assertEqual(len(hints), 2)
        self.assertIn('agentic changes', hints[0])
        self.assertIn('2 outstanding', hints[0])
        self.assertIn('agentic worktrees', hints[1])
        self.assertIn('--attention', hints[1])
        self.assertIn('2 worktrees', hints[1])

    def test_change_scopes(self):
        self.repo()
        self.git('mv', 'old file', 'renamed file')
        (self.root / 'binary').write_bytes(b'\x00content')
        self.git('add', '.')
        (self.root / 'renamed file').write_text('two\n')
        (self.root / 'tests').mkdir()
        (self.root / 'tests/new file').touch()
        staged = self.run_cli('changes', '--staged')
        self.assertIn('old file', staged)
        self.assertIn('binary', staged)
        self.assertNotIn('new file', staged)
        self.assertIn('tests/new file', self.run_cli('changes', '--area', 'tests'))
        self.assertIn('+two', self.run_cli('changes', '--diff', '--path', 'renamed file'))
        self.git('commit', '-qm', 'change')
        branch = self.run_cli('changes', '--base', 'HEAD~')
        self.assertIn('old file', branch)
        self.assertNotIn('new file', branch)
        self.assertIn('new file', self.run_cli('handoff'))
        self.run_cli('changes', '--base', '--help-me', code=2)

    def test_worktrees(self):
        self.repo()
        other = self.root.parent / (self.root.name + ' spare')
        self.git('worktree', 'add', '-qb', 'topic', str(other))
        self.addCleanup(shutil.rmtree, other)
        self.git('worktree', 'lock', str(other))
        (other / '.gitignore').write_text('local\n')
        (other / 'local').touch()
        rows = self.report('worktrees', '--base', 'main')['worktrees']
        self.assertTrue(rows[0]['primary'])
        self.assertTrue(rows[1]['locked'])
        self.assertTrue(rows[1]['ignored'])
        self.assertTrue(rows[1]['ancestor'])
        self.assertTrue((other / 'local').exists())

    def check_run(self, script, code=0):
        data = self.report('checks', '--', sys.executable, '-c', script, code=code)
        log = Path(data['log'])
        self.addCleanup(shutil.rmtree, log.parent)
        self.assertEqual(stat.S_IMODE(log.parent.stat().st_mode), 0o700)
        self.assertEqual(data['exit'], code)
        return data

    def test_gate_sees_changes_outside_the_invocation_folder(self):
        self.repo()
        sub = self.root / 'sub'
        sub.mkdir()
        (self.root / 'other').write_text('before')
        done = subprocess.run([self.cli, 'gate', '--lint', 'git diff --check', '--types', 'n/a: no types',
                               '--tests', 'n/a: no tests', '--build', 'python3 -c \'open("../other","w").write("after")\''],
                              cwd=sub, env=self.env, capture_output=True, text=True)
        self.assertIn('verdict: stale', done.stdout)

    def test_handoff_does_not_pass_zero_tests(self):
        self.repo()
        for summary in ('Ran 0 tests in 0s', '0 passed in 0.1s', 'No tests found, exiting with code 0',
                        'Ran 1 test in 0s\nOK (skipped=1)'):
            with self.subTest(summary=summary):
                self.check_run(f'print({summary!r})')
                self.assertIn('current: blocked (zero tests)', self.report('handoff')['verification'][0])

    def test_gate_requires_evidence_for_the_final_checkout(self):
        self.repo()
        common = ['gate', '--lint', 'git diff --check', '--types', 'n/a: no type checker',
                  '--build', 'n/a: interpreted project']
        self.run_cli(*common, code=2)
        tests = 'python3 -B -m unittest'
        self.assertIn('zero', self.run_cli(*common, '--tests', tests, code=1))
        self.assertNotIn('current: passed', str(self.report('handoff')['verification']))
        (self.root / 'test_example.py').write_text(
            'import unittest\nclass Example(unittest.TestCase):\n    def test_one(self): pass\n')
        self.assertEqual(self.report(*common, '--tests', tests)['verdict'], 'pass')
        self.assertIn('blocked', self.run_cli(*common, '--tests', 'git status', code=1))
        self.assertIn('failed', self.run_cli(*common, '--tests', tests, '--extra', 'git invalid-command', code=1))
        self.assertIn('stale', self.run_cli(*common, '--tests', tests, '--extra', 'touch new-file', code=1))

    def test_gate_does_not_accept_a_masked_test_failure(self):
        self.repo()
        for summary in ('Ran 2 tests in 0s\nFAILED (failures=1)', '1 failed, 1 passed in 0.1s',
                        'Ran 2 tests in 0s\nOK (skipped=2)'):
            (self.root / 'summary').write_text(summary)
            with self.subTest(summary=summary):
                result = self.report('gate', '--lint', 'git diff --check', '--types', 'n/a: no types',
                                     '--tests', 'cat summary', '--build', 'n/a: no build', code=1)
                self.assertIn(result['verdict'], ('failed', 'blocked'))

    def test_large_untracked_files_and_link_changes_invalidate_gate(self):
        self.repo()
        large = self.root / 'large'
        large.write_bytes(b'a' * 1_000_000)
        link = self.root / 'link'
        link.symlink_to('large')
        for script in ("open('large','wb').write(b'b'*1000000)",
                       "import os; os.unlink('link'); os.symlink('old file','link')"):
            with self.subTest(script=script):
                result = self.report('gate', '--lint', 'git diff --check', '--types', 'n/a: no types',
                                     '--tests', 'n/a: no tests', '--build', f'python3 -c "{script}"', code=1)
                self.assertEqual(result['verdict'], 'stale')

    def test_checks(self):
        data = self.check_run("print('FAIL: important token=hidden'); print('noise\\n'*5000); exit(7)", 7)
        self.assertIn('important', str(data))
        self.assertNotIn('hidden', str(data))
        self.assertIn('hidden', Path(data['log']).read_text())
        self.assertTrue(data['omitted'])
        self.assertEqual(self.check_run("print('Ran 0 tests in 0s')")['tests'], 'zero')
        self.assertEqual(self.check_run("print('nothing')")['tests'], 'unknown')
        self.assertIn('skipped', str(self.check_run("print('1 passed, 2 skipped in 0.1s')")))
        self.check_run('import os, signal; os.kill(os.getpid(), signal.SIGTERM)', 143)

    def test_a_check_result_is_current_until_the_files_change(self):
        self.repo()
        self.assertIn('verification: unknown', self.run_cli('handoff'))
        done = self.report('checks', '--', sys.executable, '-c', 'print(1)')
        self.assertIn('for revision', done['recorded'])
        self.report('checks', '--', sys.executable, '-c', 'raise SystemExit(3)', code=3)
        first = self.report('handoff')
        self.assertRegex(first['date'], r'^\d{4}-\d\d-\d\d ')
        self.assertTrue(first['verification'][0].startswith('current: failed with exit 3'))
        self.assertTrue(first['verification'][1].startswith('current: passed'))
        (self.root / 'old file').write_text('changed\n')
        self.assertTrue(all(line.startswith('stale: ') for line in self.report('handoff')['verification']))
        self.git('checkout', '-q', '--', 'old file')
        self.assertTrue(self.report('handoff')['verification'][0].startswith('current: '))
        (self.root / 'fresh').write_text('new\n')
        self.assertTrue(self.report('handoff')['verification'][0].startswith('stale: '))
        (self.root / 'fresh').unlink()
        # A check that edits the files has judged a state that is gone, even when the files end up the same.
        self.report('checks', '--', sys.executable, '-c', "open('old file', 'a').write('x')")
        self.assertTrue(self.report('handoff')['verification'][0].startswith('stale: '))
        store = self.root / '.git' / 'agentic' / 'checks.json'
        store.write_text('not json')
        self.assertEqual(self.report('handoff')['verification'], 'unknown')
        self.assertEqual(self.git('status', '--porcelain'), 'M "old file"')

    def test_checks_outside_a_repository_record_nothing(self):
        self.assertNotIn('recorded', self.report('checks', '--', sys.executable, '-c', 'print(1)'))

    def test_handoff_names_the_skills_a_session_loaded(self):
        self.repo()
        folder = Path(self.env['HOME'], '.claude', 'projects', re.sub(r'[^A-Za-z0-9]', '-', str(self.root)))
        folder.mkdir(parents=True)
        rows = [dict(type='assistant', cwd=str(self.root), message=dict(id='b', content=[dict(type='tool_use', name='Skill', input=dict(skill='research'))]))]
        (folder / 'one.jsonl').write_text('\n'.join(json.dumps(row) for row in rows) + '\n')
        report = self.report('handoff')
        self.assertEqual(report['loaded'], ['research'])

    def test_doctor_warns_about_a_placeholder_git_identity(self):
        real = dict(self.env, GIT_AUTHOR_NAME='Test Person', GIT_AUTHOR_EMAIL='test.person@company.dev')
        placeholder = dict(self.env, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='a@example.com')
        for env, expected in ((real, False), (placeholder, True)):
            done = subprocess.run([self.cli, 'doctor', '--format', 'json'], cwd=self.root, capture_output=True, text=True, env=env)
            warnings = json.loads(done.stdout)['warnings']
            self.assertEqual(any('t <a@example.com>' in warning for warning in warnings), expected, warnings)

    def test_doctor_reports_the_size_of_text_every_session_reads(self):
        report = self.report('doctor')
        self.assertTrue(report['always_read'][0].startswith('RULES.md: '))
        self.assertIn('skill descriptions', report['always_read'][-1])

    def test_handoff_scope(self):
        self.repo()
        (self.root / 'app').mkdir()
        (self.root / 'app/edited').touch()
        (self.root / 'alias').symlink_to('app')
        self.assertIn('app/edited', self.run_cli('handoff', '--path', 'alias'))

    def test_metadata_type(self):
        shutil.copytree(ROOT / 'scripts', self.root / 'scripts')
        self.cli = self.root / 'scripts/agentic'
        (self.root / 'skills.txt').write_text('example\n')
        pkg = self.root / 'skills/example'
        pkg.mkdir(parents=True)
        (pkg / 'SKILL.md').write_text('---\nname: example\ndescription: null\n---\n')
        self.run_cli('skills', 'validate', code=1)

    def test_symlink(self):
        self.cli = self.root / 'agentic'
        self.cli.symlink_to(CLI)
        self.assertIn('reviewer', self.run_cli('resolve', 'reviewer', '--parent', 'codex'))

    def test_patch_and_handoff_redaction(self):
        self.repo()
        (self.root / 'old file').write_text('password=hidden\n')
        self.git('commit', '-qam', 'config token=hidden')
        for args in [('changes', '--base', 'HEAD~', '--diff'), ('handoff', '--base', 'HEAD~')]:
            out = self.run_cli(*args)
            self.assertNotIn('hidden', out)
            self.assertIn('[redacted]', out)

    def test_non_git_context(self):
        (self.root / 'package.json').write_text('{')
        info = self.report('context')
        self.assertEqual(info['git'], 'unavailable')
        self.assertTrue(info['warnings'])
        self.run_cli('changes', code=1)

    def test_missing_command(self):
        info = self.report('checks', '--', './absent', code=127)
        self.addCleanup(shutil.rmtree, Path(info['log']).parent)
        self.assertEqual(info['exit'], 127)

    def test_doctor_requires_the_working_rules(self):
        for name in ['scripts', 'skills', 'agents']:
            shutil.copytree(ROOT / name, self.root / name)
        for name in ['skills.txt', 'WRITING.md', 'DELEGATION.md', 'config/delegation.yaml']:
            (self.root / name).parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / name, self.root / name)
        self.cli = self.root / 'scripts/agentic'
        self.assertIn('RULES.md', self.run_cli('doctor', code=1))
        shutil.copy(ROOT / 'RULES.md', self.root)
        self.assertEqual(self.report('doctor', code=1)['errors'],
                         ['Missing config/models.yaml, so agentic resolve cannot run'])
        shutil.copy(ROOT / 'config/models.yaml', self.root / 'config')
        self.assertEqual(self.report('doctor')['errors'], [])

    def test_change_summary(self):
        self.repo()
        self.git('mv', 'old file', 'renamed')
        (self.root / 'binary').write_bytes(b'\0bytes')
        self.git('add', '.')
        (self.root / 'renamed').write_text('two\n')
        (self.root / 'private filename').touch()
        data = self.report('changes', '--summary')
        self.assertEqual(data['staged'], dict(files=2, added=0, removed=0, binary=1))
        self.assertEqual(data['unstaged'], dict(files=1, added=1, removed=1, binary=0))
        self.assertEqual(data['untracked'], 1)
        self.assertNotIn('private filename', str(data))
        self.assertEqual(self.report('changes', '--summary', '--path', 'renamed')['untracked'], 0)
        self.git('commit', '-qm', 'rename')
        branch = self.report('changes', '--summary', '--base', 'HEAD~')
        self.assertEqual(branch['committed']['files'], 2)
        self.assertNotIn('untracked', branch)
        self.run_cli('changes', '--summary', '--diff', code=2)

    def test_worktree_summary_and_attention(self):
        self.repo()
        other = self.root.with_name(self.root.name + ' topic')
        self.git('worktree', 'add', '-qb', 'topic', str(other))
        self.addCleanup(shutil.rmtree, other)
        self.assertEqual(self.report('worktrees', '--summary')['summary']['unknown_ancestry'], 1)
        self.assertEqual(self.report('worktrees', '--attention', '--base', 'main')['attention'], [])
        self.git('-C', str(other), 'commit', '--allow-empty', '-qm', 'proof')
        self.git('worktree', 'lock', str(other))
        (self.root / 'untracked').touch()
        data = self.report('worktrees', '--attention', '--base', 'main')
        self.assertEqual(data['summary']['total'], 2)
        self.assertEqual(data['summary']['not_in_base'], 1)
        self.assertEqual(data['summary']['dirty'], 1)
        self.assertEqual(len(data['attention']), 2)
        self.assertEqual(data['attention'][1]['reasons'], ['not_in_base', 'locked'])
        summary = self.report('worktrees', '--summary', '--base', 'main')
        self.assertEqual(summary['summary'], data['summary'])
        self.assertNotIn('worktrees', summary)

    def test_summary_conflict_counts_path_once(self):
        self.repo()
        self.git('switch', '-qc', 'topic')
        (self.root / 'old file').write_text('topic\n')
        self.git('commit', '-qam', 'topic')
        self.git('switch', '-q', 'main')
        (self.root / 'old file').write_text('main\n')
        self.git('commit', '-qam', 'main')
        with self.assertRaises(subprocess.CalledProcessError):
            self.git('-c', 'rerere.enabled=false', 'merge', 'topic')
        data = self.report('changes', '--summary')
        self.assertEqual(data['unstaged']['files'], 1)
        self.assertEqual(data['conflicts'], 1)

    def test_worktree_hidden_untracked_and_ignored(self):
        self.repo()
        self.git('config', 'status.showUntrackedFiles', 'no')
        other = self.root.with_name(self.root.name + ' topic')
        self.git('worktree', 'add', '-qb', 'topic', str(other))
        self.addCleanup(shutil.rmtree, other)
        (self.root / '.git/info/exclude').write_text('ignored\n')
        (other / 'ignored').touch()
        (other / 'new').touch()
        data = self.report('worktrees', '--attention', '--base', 'main')
        self.assertEqual(data['summary']['dirty'], 1)
        self.assertEqual(data['summary']['ignored'], 1)
        (other / 'new').unlink()
        self.assertEqual(self.report('worktrees', '--attention', '--base', 'main')['attention'], [])
