"""Exercise the interactive installer with isolated homes and a local copy stub."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / 'test home'
        self.home.mkdir()
        self.app = self.home / 'application'
        self.app.mkdir()
        self.cli = self.home / '.local/bin/agentic'
        self.codex = self.home / 'custom codex/AGENTS.md'
        self.claude = self.home / 'custom claude/CLAUDE.md'
        for name, body in [('node', 'exit 0'), ('npx', '''
set -eu
base=$PWD
claude=$PWD/.claude
if [[ " $* " == *" -g "* ]]; then base=$HOME; claude=$CLAUDE_CONFIG_DIR; fi
for agent in "$@"; do
    case "$agent" in
      codex) dir="$base/.agents/skills" ;;
      claude-code) dir="$claude/skills" ;;
      *) continue ;;
    esac
    mkdir -p "$dir"
    cp -R "$4/skills/." "$dir/"
done
''')]:
            exe = self.home / name
            exe.write_text('#!/bin/bash\n' + body)
            exe.chmod(0o755)

    def install(self, answers='3\n2\n2\ny\n', success=True):
        env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.codex.parent),
                   CLAUDE_CONFIG_DIR=str(self.claude.parent), PATH=f"{self.home}:/usr/bin:/bin")
        p = subprocess.run(['bash', ROOT / 'install.sh'], input=answers, env=env,
                           cwd=self.app, text=True, capture_output=True)
        self.assertEqual(p.returncode == 0, success, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def download(self, answers, **extra):
        """Run a copy of the installer that has no checkout beside it, with Git replaced by a local copy."""
        alone = self.home / 'downloads'
        alone.mkdir(exist_ok=True)
        shutil.copy(ROOT / 'install.sh', alone)
        git = self.home / 'git'
        git.write_text(f'''#!/bin/bash
[[ $1 == clone ]] || exit 1
mkdir -p "$4"
cp -R "{ROOT}/BOOTSTRAP.md" "{ROOT}/COMMUNICATION.md" "{ROOT}/skills.txt" "{ROOT}/skills" "$4/"
''')
        git.chmod(0o755)
        env = dict(os.environ, HOME=str(self.home), PATH=f"{self.home}:/usr/bin:/bin", **extra)
        if 'AGENTIC_DEV_DIR' not in extra:
            env.pop('AGENTIC_DEV_DIR', None)
        return subprocess.run(['bash', alone / 'install.sh'], input=answers, env=env,
                              cwd=self.app, text=True, capture_output=True)

    def test_download_goes_to_the_current_directory_after_a_question(self):
        declined = self.download('n\n')
        self.assertEqual(declined.returncode, 0, declined.stderr)
        self.assertIn(str(self.app / 'skills'), declined.stdout)
        self.assertIn('change to that directory', declined.stdout)
        self.assertFalse((self.app / 'skills').exists())
        accepted = self.download('y\n1\n2\n3\nn\n')
        self.assertEqual(accepted.returncode, 0, accepted.stdout + accepted.stderr)
        self.assertTrue((self.app / 'skills/BOOTSTRAP.md').is_file())
        self.assertIn(f"Source: {(self.app / 'skills').resolve()}", accepted.stdout)
        self.assertFalse((self.home / 'Development').exists())

    def test_download_honors_a_named_directory_and_keeps_a_foreign_one(self):
        named = self.home / 'tools/agentic dev'
        done = self.download('y\n1\n2\n3\nn\n', AGENTIC_DEV_DIR=str(named))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue((named / 'BOOTSTRAP.md').is_file())
        self.assertFalse((self.app / 'skills').exists())
        (self.app / 'skills').mkdir()
        (self.app / 'skills/mine').write_text('keep')
        taken = self.download('y\n')
        self.assertNotEqual(taken.returncode, 0)
        self.assertIn('another directory', taken.stderr)
        self.assertEqual((self.app / 'skills/mine').read_text(), 'keep')

    def test_registration(self):
        self.codex.parent.mkdir()
        self.codex.write_bytes(b'Custom rules\r\nLast line')
        self.codex.chmod(0o600)
        self.assertIn('roles:', self.install())
        self.assertEqual(self.cli.resolve(), ROOT / 'scripts/agentic')
        self.assertTrue(self.cli.is_symlink())
        before = self.codex.read_bytes()
        self.assertTrue(before.startswith(b'Custom rules\r\nLast line'))
        self.assertIn(b'BOOTSTRAP.md', before)
        self.assertIn(b'COMMUNICATION.md', before)
        self.assertIn(b'first for supported discovery', before)
        self.assertIn(b'before listing', before)
        self.assertNotIn(b'or simpler', before)
        self.assertNotIn(b'Load only relevant skills', before)
        for phrase in (b'For every bug, failed check or unexplained result, however easy it looks', b'`Route: <skill>', b"load each stage's skill", b'one command batch',
                       b'`agentic changes` and `agentic worktrees --attention`', b'out of that batch', b'Before the final report', b'Ask before reading a stored credential',
                       b'`agentic secrets --staged` before a commit'):
            self.assertIn(phrase, before)
        self.assertIn('agentic', self.claude.read_text())
        self.codex.write_bytes(before + b'After\r\n')
        self.install()
        self.assertEqual(self.codex.read_bytes(), before + b'After\r\n')
        self.assertEqual(self.codex.stat().st_mode & 0o777, 0o600)

    def test_project_default(self):
        self.install(f'1\n1\n{self.app}\n\ny\n')
        self.assertTrue(self.cli.is_symlink())
        self.assertTrue((self.app / '.agents/skills/onboard/SKILL.md').exists())
        self.assertFalse(self.codex.exists())
        self.assertFalse((self.app / 'AGENTS.md').exists())

    def test_skills_only_and_cancel(self):
        self.install('1\n2\n2\nn\n')
        self.assertFalse(self.cli.exists())
        self.assertFalse(self.codex.exists())
        self.install('1\n2\n3\ny\n')
        self.assertTrue((self.home / '.agents/skills/tdd/SKILL.md').is_file())
        self.assertFalse(self.cli.exists())

    def test_conflicts(self):
        self.cli.parent.mkdir(parents=True)
        self.cli.write_text('other')
        self.install(success=False)
        self.assertEqual(self.cli.read_text(), 'other')
        self.cli.unlink()
        self.claude.parent.mkdir()
        self.claude.write_text('<!-- agentic-dev:start -->\nunfinished')
        self.install(success=False)
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.cli.exists())

    def test_single_provider(self):
        self.install('2\n2\n2\ny\n')
        self.assertTrue(self.claude.is_file())
        self.assertFalse(self.codex.exists())

    def test_override_and_update(self):
        self.codex.parent.mkdir()
        override = self.codex.with_name('AGENTS.override.md')
        override.write_text('before\n<!-- agentic-dev:start -->\nold\n<!-- agentic-dev:end -->\nafter\n')
        self.install('1\n2\n2\ny\n')
        text = override.read_text()
        self.assertIn('BOOTSTRAP.md', text)
        self.assertNotIn('\nold\n', text)
        self.assertTrue(text.startswith('before\n'))
        self.assertTrue(text.endswith('after\n'))
        self.assertFalse(self.codex.exists())

    def test_symlinked_instructions(self):
        self.codex.parent.mkdir()
        rules = self.home / 'my rules'
        rules.write_text('keep')
        self.codex.symlink_to(rules)
        self.install(success=False)
        self.assertEqual(rules.read_text(), 'keep')
        self.assertTrue(self.codex.is_symlink())

    def test_blank_override_does_not_hide_existing_rules(self):
        self.codex.parent.mkdir()
        self.codex.write_text('My instructions\n')
        override = self.codex.with_name('AGENTS.override.md')
        override.write_bytes(b' \t\r\n')
        self.install('1\n2\n2\ny\n')
        self.assertEqual(override.read_bytes(), b' \t\r\n')
        self.assertTrue(self.codex.read_text().startswith('My instructions\n'))
        self.assertIn('BOOTSTRAP.md', self.codex.read_text())
