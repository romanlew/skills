"""Exercise the interactive installer with isolated homes and a local copy stub."""
import os
from pathlib import Path
import pty
import select
import shutil
import signal
import subprocess
import tarfile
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

    def downloaded(self):
        """The environment of a computer that has only the script: GitHub is a local archive, and no agent is on PATH."""
        archive, names = self.home / 'stack.tar.gz', self.home / 'retired.txt'
        names.write_text('old-skill\n')
        with tarfile.open(archive, 'w:gz') as tar:
            for path in sorted(ROOT.iterdir()):
                if path.name != '.git':
                    tar.add(names if path.name == names.name else path, f'skills-main/{path.name}', filter=lambda item: None if '__pycache__' in item.name else item)
        tools = self.home / 'tools'
        if not tools.exists():
            tools.mkdir()
            for name in ('bash', 'cat', 'chmod', 'cp', 'date', 'diff', 'dirname', 'env', 'git', 'grep', 'gzip', 'ls', 'mkdir', 'mktemp', 'mv',
                         'python3', 'readlink', 'rm', 'tar', 'uname'):
                (tools / name).symlink_to(shutil.which(name))
            for name in ('node', 'npx'):
                (self.home / name).rename(tools / name)
        curl = tools / 'curl'
        curl.write_text(f'''#!/bin/bash
echo "$@" >> "{self.home}/curl.log"
while [[ $1 != -o ]]; do shift; done
cp "{archive}" "$2"
''')
        curl.chmod(0o755)
        env = {name: value for name, value in os.environ.items() if name not in ('AGENTIC_DEV_DIR', 'CODEX_HOME', 'XDG_DATA_HOME')}
        return dict(env, HOME=str(self.home), CLAUDE_CONFIG_DIR=str(self.claude.parent), PATH=str(tools))

    def download(self, answers, success=True, **extra):
        alone = self.home / 'downloads'
        alone.mkdir(exist_ok=True)
        shutil.copy(ROOT / 'install.sh', alone)
        done = subprocess.run(['bash', alone / 'install.sh'], input=answers, env=dict(self.downloaded(), **extra),
                              cwd=self.app, text=True, capture_output=True)
        self.assertEqual(done.returncode == 0, success, done.stdout + done.stderr)
        return done.stdout + done.stderr

    @property
    def shared(self):
        return self.home / '.local/share/agentic-dev'

    def test_download_installs_the_whole_stack_after_one_question(self):
        self.claude.parent.mkdir()
        (self.home / '.codex').mkdir()
        self.claude.write_text('My rules\n')
        shown = self.download('y\n')
        for place in (self.shared, self.cli, self.claude, self.home / '.codex/AGENTS.md', self.home / '.agents/skills'):
            self.assertIn(str(place), shown)
        for name in ('BOOTSTRAP.md', 'COMMUNICATION.md', 'WRITING.md', 'DELEGATION.md', 'adapters/t3-code.md', 'agents/lead.md'):
            self.assertTrue((self.shared / name).is_file(), name)
        for name in ('tests', '.github', '.git'):
            self.assertFalse((self.shared / name).exists(), name)
        self.assertEqual(self.cli.resolve(), (self.shared / 'scripts/agentic').resolve())
        for page in (self.claude, self.home / '.codex/AGENTS.md'):
            self.assertIn(f'{self.shared}/COMMUNICATION.md', page.read_text())
        self.assertTrue(self.claude.read_text().startswith('My rules\n'))
        for skills in (self.claude.parent / 'skills', self.home / '.agents/skills'):
            self.assertTrue((skills / 'onboard/SKILL.md').is_file())
        self.assertEqual(list(self.app.iterdir()), [])

    def test_download_changes_nothing_when_declined(self):
        self.claude.parent.mkdir()
        self.assertIn('Nothing installed', self.download('n\n'))
        for path in (self.home / '.local', self.claude, self.claude.parent / 'skills'):
            self.assertFalse(path.exists(), path)

    def test_download_asks_for_the_agent_when_it_finds_none_and_covers_only_that_one(self):
        self.assertIn('Found neither', self.download('1\ny\n'))
        self.assertTrue((self.home / '.codex/AGENTS.md').is_file())
        self.assertFalse(self.claude.exists())

    def test_download_again_updates_and_keeps_what_it_replaces(self):
        self.claude.parent.mkdir()
        self.download('y\n')
        block = self.claude.read_text()
        (self.shared / 'COMMUNICATION.md').write_text('my edit')
        beside = self.home / '.local/share/agentic-dev.new'
        beside.mkdir()
        (self.claude.parent / 'skills/onboard/SKILL.md').write_text('my skill edit')
        # A skill that a later version no longer has.
        shutil.copytree(ROOT / 'skills/onboard', self.claude.parent / 'skills/old-skill')
        self.assertIn('onboard', self.download('y\n'))
        self.assertEqual((self.shared / 'COMMUNICATION.md').read_text(), (ROOT / 'COMMUNICATION.md').read_text())
        self.assertEqual((self.home / '.local/share/agentic-dev.previous/COMMUNICATION.md').read_text(), 'my edit')
        kept = list((self.claude.parent / 'agentic-dev-backup').glob('*/onboard/SKILL.md'))
        self.assertEqual([page.read_text() for page in kept], ['my skill edit'])
        self.assertFalse((self.claude.parent / 'skills/old-skill').exists())
        self.assertEqual(self.claude.read_text(), block)
        # A folder the installer did not create stays, and it leaves none of its own behind.
        self.assertEqual({path.name for path in self.shared.parent.iterdir()},
                         {'agentic-dev', 'agentic-dev.new', 'agentic-dev.previous'})

    def test_download_never_takes_over_a_checkout_or_a_foreign_folder(self):
        self.claude.parent.mkdir()
        self.cli.parent.mkdir(parents=True)
        self.cli.symlink_to(ROOT / 'scripts/agentic')
        self.assertIn(f'already installed from {ROOT}', self.download('y\n', success=False))
        self.assertFalse(self.claude.exists())
        self.cli.unlink()
        self.cli.write_text('other')
        self.assertIn('another program', self.download('y\n', success=False))
        self.assertEqual(self.cli.read_text(), 'other')
        self.cli.unlink()
        mine = self.home / 'tools of mine'
        mine.mkdir()
        (mine / 'notes').write_text('keep')
        self.assertIn(str(mine), self.download('y\n', success=False, AGENTIC_DEV_DIR=str(mine)))
        self.assertEqual([path.name for path in mine.iterdir()], ['notes'])
        self.assertFalse(self.claude.exists())

    def test_download_puts_the_files_back_when_the_instructions_cannot_be_edited(self):
        self.claude.parent.mkdir()
        self.download('y\n')
        (self.shared / 'BOOTSTRAP.md').write_text('version before')
        self.claude.write_text('<!-- agentic-dev:start -->\nunfinished')
        self.assertIn('markers', self.download('y\n', success=False))
        self.assertEqual((self.shared / 'BOOTSTRAP.md').read_text(), 'version before')
        self.assertFalse((self.home / '.local/share/agentic-dev.previous').exists())

    def test_piped_script_asks_on_the_terminal_and_a_cut_download_does_nothing(self):
        self.claude.parent.mkdir()
        env, script = self.downloaded(), ROOT / 'install.sh'
        half = self.home / 'half.sh'
        half.write_text(script.read_text()[:-200])
        for source, installed in ((half, False), (script, True)):
            with self.subTest(source=source.name):
                pid, terminal = pty.fork()
                if not pid:
                    os.chdir(self.app)
                    os.execvpe('bash', ['bash', '-c', 'cat "$0" | bash', str(source)], env)
                os.write(terminal, b'y\n')
                shown = b''
                while True:
                    if not select.select([terminal], [], [], 30)[0]:
                        os.killpg(pid, signal.SIGKILL)  # It waits for an answer nobody gives.
                        break
                    try:
                        part = os.read(terminal, 4096)
                    except OSError:  # Linux reports the closed terminal this way.
                        break
                    if not part:
                        break
                    shown += part
                self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 0, installed, shown.decode(errors='backslashreplace'))
                self.assertEqual((self.shared / 'BOOTSTRAP.md').is_file(), installed)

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
