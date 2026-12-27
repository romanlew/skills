import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from agentic_dev.guard import check  # noqa: E402

CLI = [sys.executable, str(ROOT / 'scripts' / 'agentic')]


def rules(line):
    return [rule for rule, _, _ in check(line)]


class GuardRules(unittest.TestCase):
    def setUp(self):
        self.saved = os.environ.pop('AGENTIC_GUARD_ALLOW', None)

    def tearDown(self):
        if self.saved is not None:
            os.environ['AGENTIC_GUARD_ALLOW'] = self.saved

    def test_commands_that_destroy_work_need_approval(self):
        cases = {
            'git reset --hard HEAD~1': 'reset-hard',
            'git -C sub clean -fdx': 'clean',
            'git push -f': 'force-push',
            'git push origin +main': 'force-push',
            'git push --no-verify origin main': 'push-no-verify',
            'git push origin --delete feature': 'delete-remote-ref',
            'git branch -D feature': 'branch-delete',
            'git checkout -- .': 'discard-all',
            'git restore .': 'discard-all',
            'git stash clear': 'stash-drop',
            'git worktree remove --force ../wt': 'worktree-remove',
            'git filter-branch --all': 'rewrite-history',
            'rm -rf ~': 'remove-tree',
            'rm -rf .git': 'remove-tree',
            'rm -rf "$TARGET"': 'remove-unresolved',
            'rm -rf "$(cat list)"': 'remove-unresolved',
            'sudo rm -rf /usr': 'remove-tree',
            'cd x && git reset --hard': 'reset-hard',
            'bash -c "git stash clear"': 'stash-drop',
            'x=$(git clean -f)': 'clean',
            'if true; then\ngit clean -fd\nfi': 'clean',
            'git commit -m "first\nsecond" && git reset --hard': 'reset-hard',
            'bash <<EOF\ngit clean -f\nEOF': 'clean',
            'T=$(mktemp -d); rm -rf $HOME': 'remove-tree',
        }
        for line, rule in cases.items():
            with self.subTest(line=line):
                self.assertIn(rule, rules(line))

    def test_switching_with_force_and_wiping_disks_need_approval(self):
        for line in ('git checkout -f main', 'git switch --discard-changes main', 'git switch -f main'):
            with self.subTest(line=line):
                self.assertEqual(rules(line), ['discard-all'])
        self.assertEqual(rules('git checkout main'), [])
        for line in ('mkfs.ext4 /dev/sda1', 'shred -u notes.txt', 'dd if=x of=/dev/sda'):
            with self.subTest(line=line):
                self.assertEqual(rules(line), ['overwrite-device'])

    def test_removal_reads_home_shortcuts_and_variable_defaults(self):
        def reasons(line):
            return [reason for _, reason, _ in check(line, cwd='/home/u/work')]
        # Another user's home cannot be resolved, so it counts as a home directory.
        self.assertIn('removes a home directory', reasons('rm -rf ~bob')[0])
        self.assertIn('current directory', reasons('rm -rf $PWD')[0])
        self.assertIn('current directory', reasons('cd /tmp && rm -rf ~+')[0])
        # A default value stands in for an unset variable.
        self.assertIn('top-level system folder', reasons('rm -rf "${TARGET:-/usr}"')[0])
        self.assertEqual(reasons('rm -rf "${TARGET:-build}"'), [])

    def test_ordinary_commands_pass(self):
        for line in ('git status', 'git push origin main', 'git push --force-with-lease origin topic', 'git restore --staged .',
                     'git checkout -b topic', 'git clean -n', 'git branch -d merged', 'git stash', 'rm -rf build/',
                     'rm -rf /tmp/trial-1', 'rm notes.txt', 'echo "git reset --hard"', 'git commit -m "explain git clean -fd"',
                     'T=$(mktemp -d); cd "$T"; rm -rf "$T"', 'grep -rn "rm -rf /" docs',
                     "cat > notes.md <<'EOF'\ngit clean -f\nrm -rf $d\nEOF"):
            with self.subTest(line=line):
                self.assertEqual(rules(line), [])

    def test_review_bypasses_need_approval(self):
        home = os.path.expanduser('~')
        cases = {
            "# don't lose work\ngit reset --hard": 'reset-hard',
            "ls  # don't\ngit clean -fd": 'clean',
            "echo $'it\\'s' ; git reset --hard": 'reset-hard',
            'git stash\ngit reset --hard origin/main  # sync\necho "done': 'reset-hard',
            'if git reset --hard; then echo; fi': 'reset-hard',
            '! git reset --hard': 'reset-hard',
            'while ! git reset --hard; do sleep 1; done': 'reset-hard',
            'if false; then :; elif git reset --hard; then :; fi': 'reset-hard',
            'git fetch && ! git reset --hard origin/main || echo x': 'reset-hard',
            'timeout 30 git push --force origin main': 'force-push',
            'sudo -u deploy git clean -fdx': 'clean',
            'nice -n 10 git reset --hard': 'reset-hard',
            'env -u X git reset --hard': 'reset-hard',
            'watch git reset --hard': 'reset-hard',
            'git ls-files | xargs rm -rf': 'remove-unresolved',
            'ls | xargs -I{} rm -rf {}': 'remove-unresolved',
            'rm -rf $(pwd)': 'remove-unresolved',
            'rm -rf $(git rev-parse --show-toplevel)': 'remove-unresolved',
            'rm -rf $(pwd)/build': 'remove-unresolved',
            'x=`git clean -fd`': 'clean',
            'echo "$(cd x && (git clean -fd))"': 'clean',
            'python3 -c "print(1<<n)"\ngit reset --hard': 'reset-hard',
            'echo $((1<<bits))\ngit clean -fd': 'clean',
            'grep -n "<<EOF" x.sh\ngit reset --hard': 'reset-hard',
            'cat <<END-MSG\nhi\nEND-MSG\ngit reset --hard': 'reset-hard',
            'cat <<EOF | bash\ngit reset --hard\nEOF': 'reset-hard',
            'cat <<EOF\nnever closed\ngit reset --hard': 'reset-hard',
            f'rm -rf {home}/': 'remove-tree',
            'rm -rf /tmp/': 'remove-tree',
            f'rm -rf /tmp/..{home}': 'remove-tree',
            'rm -rf ~/.': 'remove-tree',
            'rm -rf ./.': 'remove-tree',
            'rm -rf .[!.]*': 'remove-tree',
            'rm -rf **': 'remove-tree',
            f'rm -rf {home}/*': 'remove-tree',
            'rm -rf ~/Development/*': 'remove-tree',
            'rm -rf ~/.ssh': 'remove-tree',
            'rm -rf ../other': 'remove-tree',
            'rm --recursive --force .': 'remove-tree',
            'rm -fr "$HOME"': 'remove-tree',
            'git rm -rf .': 'discard-all',
            'git checkout-index -a -f': 'discard-all',
            'git read-tree -u --reset HEAD': 'discard-all',
            "git restore ':(top)'": 'discard-all',
            'git checkout -- $(git ls-files -m)': 'discard-all',
            'git checkout HEAD -- .': 'discard-all',
            'git gc --prune=now': 'rewrite-history',
            'git reflog delete HEAD@{1}': 'rewrite-history',
            'git-filter-repo --path x': 'rewrite-history',
            'git -c core.hooksPath=/dev/null push': 'push-no-verify',
            'git --super-prefix x reset --hard': 'reset-hard',
            'git reset --har': 'reset-hard',
            'git push --forc': 'force-push',
            'git push --del origin x': 'delete-remote-ref',
            'git push origin :feature': 'delete-remote-ref',
            'git switch -f main': 'discard-all',
            'bash -lc "git push -f"': 'force-push',
            '/usr/bin/git reset --hard': 'reset-hard',
            '\\git reset --hard': 'reset-hard',
            'dd if=image of=/dev/sda': 'overwrite-device',
        }
        for line, rule in cases.items():
            with self.subTest(line=line):
                self.assertIn(rule, rules(line))

    def test_second_review_bypasses_need_approval(self):
        here = os.getcwd()
        cases = {
            "git commit -m \"$(cat <<'EOF'\nFix the user's path\nEOF\n)\" && git push --force": 'force-push',
            "git commit -m \"$(cat <<'EOF'\nHandle open paren (see below\nEOF\n)\" && git push --force origin main": 'force-push',
            "git commit -m \"$(cat <<'EOF'\nSupport 5\" screens\nEOF\n)\"; git reset --hard HEAD~1": 'reset-hard',
            "git commit -m \"$(cat <<EOF\nit's\nEOF\n)\"\nrm -rf ~": 'remove-tree',
            "gh pr create --title t --body \"$(cat <<'EOF'\n- doesn't break\nEOF\n)\" && git branch -D old": 'branch-delete',
            'cd ~ && rm -rf Development': 'remove-tree',
            f'cd .. && rm -rf {ROOT.name}': 'remove-tree',
            'cd / && rm -rf home': 'remove-tree',
            'pushd ~; rm -rf Documents': 'remove-tree',
            'D=build; cd ~; rm -rf $D': 'remove-tree',
            'cd "$SOMEWHERE" && rm -rf build': 'remove-unresolved',
            'bash <<< "git reset --hard"': 'reset-hard',
            "sh <<<'rm -rf ~'": 'remove-tree',
            'echo "git reset --hard" | bash': 'reset-hard',
            'bash -ceu "git reset --hard"': 'reset-hard',
            'bash -c -- "git reset --hard"': 'reset-hard',
            'function f { git reset --hard; }; f': 'reset-hard',
            'coproc git reset --hard': 'reset-hard',
            'git re\\\nset --hard': 'reset-hard',
            'x=$((cd a; ls) 2>&1); git reset --hard': 'reset-hard',
            f'rm -rf {os.path.dirname(here)}/{os.path.basename(here)[:2]}*': 'remove-tree',
            f'rm -rf {os.path.dirname(here)}/{{{os.path.basename(here)},x}}': 'remove-tree',
            'rm -rf .git/objects': 'remove-tree',
            'rm -rf .gi?': 'remove-tree',
            'git push --prune origin': 'delete-remote-ref',
            'git checkout -- ..': 'discard-all',
            'git checkout -- src/': 'discard-all',
            'git submodule foreach git clean -fdx': 'clean',
            'git rebase --exec "git reset --hard" main': 'reset-hard',
            'git bisect run git reset --hard': 'reset-hard',
            'git -c alias.x="!git reset --hard" x': 'reset-hard',
            'git -c clean.requireForce=false clean -d': 'clean',
            'D=/tmp/x; read D; rm -rf $D': 'remove-unresolved',
            'D=/tmp/x; D+=/../../home; rm -rf $D': 'remove-unresolved',
            'T=$(mktemp -d; echo /); rm -rf $T': 'remove-unresolved',
            'rm --r -f ~': 'remove-tree',
            '(AGENTIC_GUARD_ALLOW=all true); git reset --hard': 'reset-hard',
            'x' * 1_000_001: 'too-long',
        }
        for line, rule in cases.items():
            with self.subTest(line=line[:70]):
                self.assertIn(rule, rules(line))

    def test_second_review_false_positives_pass(self):
        for line in ('mkdir -p /tmp/a && cd /tmp/a && rm -rf *', 'rm -rf *.o', 'rm -rf a*', 'rm -rf */__pycache__',
                     'rm -rf **/__pycache__', 'for d in */; do rm -rf "$d/node_modules"; done',
                     'git checkout $(git merge-base main HEAD)', 'git checkout "$(git rev-parse origin/main)" -- file.py',
                     'git restore --source=$(git merge-base main HEAD) file.py', 'rm -rf /workspace/build',
                     'rm -rf /app/node_modules', 'cd frontend && rm -rf dist', 'cd /tmp && rm -rf scratch-1',
                     "git commit -m \"$(cat <<'EOF'\nDon't run git clean -fd (here\nEOF\n)\""):
            with self.subTest(line=line):
                self.assertEqual(rules(line), [])

    def test_the_environment_cannot_switch_the_guard_off(self):
        os.environ['AGENTIC_GUARD_ALLOW'] = 'all'
        try:
            self.assertEqual(rules('git reset --hard'), ['reset-hard'])
        finally:
            del os.environ['AGENTIC_GUARD_ALLOW']

    def test_the_starting_folder_comes_from_the_caller(self):
        self.assertEqual([rule for rule, _, _ in check('rm -rf /srv/app/site', cwd='/srv/app/site/src')], ['remove-tree'])
        self.assertEqual(check('rm -rf build', cwd='/srv/app/site'), [])

    def test_slow_inputs_stay_fast(self):
        import time
        start = time.time()
        rules('cat <<X\n' * 20000)
        rules('rm -rf ' + '${a:-' * 50000)
        rules('"$(' * 3000)
        self.assertLess(time.time() - start, 5)

    def test_review_false_positives_pass(self):
        for line in ('dd if=x of=/dev/null', 'rm -rf dist/*', 'rm -rf build/* src/gen/*', 'rm -rf *.egg-info',
                     'SCRATCH=/tmp/x; rm -rf "$SCRATCH"', 'for d in build dist; do rm -rf "$d"; done',
                     'rm -rf "$TMPDIR/x"', 'rm -rf "${TMPDIR:-/tmp}/x"', 'D=`mktemp -d`; rm -rf "$D"',
                     "git commit -m 'Document `git clean -fd` hazard'", "grep -rn '`git reset --hard`' docs",
                     "grep -rn '$(git reset --hard)' docs", 'echo then git reset --hard', 'echo { git reset --hard }',
                     'git commit -m "msg" # then git reset --hard', 'git push --dry-run --force',
                     'git push --force-with-lease origin +main', 'git checkout --theirs .', 'git checkout -p .',
                     'git checkout -- file.txt', 'git restore file.txt', 'git stash pop', 'git status 2>&1 | head',
                     'python3 -c "import shutil; print(1)" > out.txt 2>&1', 'rm -rf node_modules ./build .venv',
                     'make test > "$LOG" 2>&1', 'git rm -r --cached .', 'git log --oneline -n 5',
                     'find . -name "*.pyc" -delete', 'T=$(mktemp -d) && cd "$T" && git init -q && cd / && rm -rf "$T"'):
            with self.subTest(line=line):
                self.assertEqual(rules(line), [])

    def test_folders_above_the_current_one_need_approval(self):
        here = os.getcwd()
        self.assertIn('remove-tree', rules(f'rm -rf {here}'))
        self.assertIn('remove-tree', rules(f'rm -rf {os.path.dirname(here)}'))
        self.assertEqual(rules('rm -rf "$D"'), ['remove-unresolved'])
        self.assertEqual(rules('T=$(mktemp -d); rm -rf "$T/../x"'), ['remove-tree'])

    def test_a_home_or_current_folder_under_tmp_is_still_guarded(self):
        saved = os.environ.get('HOME')
        os.environ['HOME'] = '/tmp/fakehome'
        try:
            for line in ('rm -rf ~', 'rm -rf $HOME', 'rm -rf ~/Documents', 'rm -rf /tmp/fakehome', 'rm -rf /tmp/fakehome/'):
                with self.subTest(line=line):
                    self.assertEqual(rules(line), ['remove-tree'])
            for line in ('rm -rf ~/work/build', 'rm -rf /tmp/other', 'rm -rf /tmp/fakehome/a/b'):
                with self.subTest(line=line):
                    self.assertEqual(rules(line), [])
        finally:
            if saved is None:
                del os.environ['HOME']
            else:
                os.environ['HOME'] = saved
        inside = '/tmp/work/site/src'
        for line in ('rm -rf /tmp/work/site/src', 'rm -rf /tmp/work/site', 'rm -rf /tmp/work', 'rm -rf .'):
            with self.subTest(line=line):
                self.assertEqual([rule for rule, _, _ in check(line, cwd=inside)], ['remove-tree'])
        for line in ('rm -rf build', 'rm -rf /tmp/work/site/src/build', 'rm -rf /tmp/elsewhere'):
            with self.subTest(line=line):
                self.assertEqual(check(line, cwd=inside), [])

    def test_unreadable_input_never_raises(self):
        for line in ('', '"', "'", '$(', '`', '<<', 'cat <<', '((((', '\\', 'a' * 200000, '$(' * 2000, '"$(' * 500):
            with self.subTest(line=line[:20]):
                self.assertIsInstance(rules(line), list)

    def test_override_names_the_rule(self):
        self.assertEqual(rules('AGENTIC_GUARD_ALLOW=reset-hard cd x && git reset --hard'), [])
        self.assertEqual(rules('AGENTIC_GUARD_ALLOW=reset-hard bash -c "git reset --hard"'), [])
        self.assertEqual(rules('git status; AGENTIC_GUARD_ALLOW=clean git clean -f; git reset --hard'), ['reset-hard'])
        self.assertEqual(rules('export AGENTIC_GUARD_ALLOW=all; git reset --hard'), ['reset-hard'])

        self.assertEqual(rules('AGENTIC_GUARD_ALLOW=reset-hard git reset --hard'), [])
        self.assertEqual(rules('AGENTIC_GUARD_ALLOW=all git clean -f'), [])
        self.assertEqual(rules('AGENTIC_GUARD_ALLOW=clean git reset --hard'), ['reset-hard'])
        self.assertEqual(rules('AGENTIC_GUARD_ALLOW=clean git clean -f && git reset --hard'), ['reset-hard'])


class GuardCommand(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.env = {key: value for key, value in os.environ.items()
                    if key not in ('CLAUDE_CONFIG_DIR', 'AGENTIC_GUARD_ALLOW', 'XDG_STATE_HOME')}
        self.env['HOME'] = str(self.home)

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args, stdin=None, cwd=None):
        return subprocess.run(CLI + list(args), input=stdin, capture_output=True, text=True, env=self.env,
                              cwd=cwd or self.home)

    def test_check_exits_two_when_approval_is_needed(self):
        blocked = self.run_cli('guard', 'check', '--', 'git', 'reset', '--hard')
        self.assertEqual(blocked.returncode, 2)
        self.assertIn('reset-hard', blocked.stdout)
        self.assertEqual(self.run_cli('guard', 'check', '--', 'git', 'status').returncode, 0)

    def test_options_around_check_do_not_change_the_verdict(self):
        for words in (['check', '--format', 'json', '--', 'git', 'reset', '--hard'], ['check', '--', 'git reset --hard'],
                      ['--format', 'json', 'check', 'git reset --hard']):
            with self.subTest(words=words):
                self.assertEqual(self.run_cli('guard', *words).returncode, 2)
        self.assertNotEqual(self.run_cli('guard', 'check', '--project', '--', 'git', 'status').returncode, 0)
        quoted = self.run_cli('guard', 'check', '--', 'git', 'commit', '-m', 'a b; git reset --hard')
        self.assertEqual(quoted.returncode, 0, quoted.stdout)
        self.assertIn('installed', self.run_cli('guard', 'status', '--format', 'json').stdout)
        self.run_cli('guard', 'install')
        written = json.loads((self.home / '.claude' / 'settings.json').read_text())['hooks']
        self.assertEqual([group.get('matcher') for group in written['SessionStart']], ['compact'])
        self.assertIn('compact_note: installed', self.run_cli('guard', 'status').stdout)
        self.run_cli('guard', 'remove')
        self.assertIn('compact_note: not installed', self.run_cli('guard', 'status').stdout)

    def test_hook_blocks_with_a_message_for_the_agent(self):
        call = json.dumps(dict(tool_name='Bash', tool_input=dict(command='git clean -fd')))
        blocked = self.run_cli('guard', 'hook', stdin=call)
        self.assertEqual(blocked.returncode, 2)
        self.assertIn('Ask the user', blocked.stderr)
        self.assertIn('AGENTIC_GUARD_ALLOW=clean', blocked.stderr)
        passed = self.run_cli('guard', 'hook', stdin=json.dumps(dict(tool_input=dict(command='git status'))))
        self.assertEqual((passed.returncode, passed.stderr), (0, ''))
        for odd in ('not json', '[' * 100000, '{"tool_input": 5}', '{"tool_input": {"command": ["git"]}}', ''):
            done = self.run_cli('guard', 'hook', stdin=odd)
            self.assertEqual((done.returncode, done.stderr), (0, ''))

    def test_a_failing_hook_leaves_a_line_that_doctor_and_selftest_report(self):
        log = self.home / '.local' / 'state' / 'agentic-dev' / 'hook-errors.log'
        # The harness never sends this. Reading it raises inside the hook, which still lets the command run.
        done = self.run_cli('guard', 'hook', stdin='{"tool_input": 5, "secret": "token-abc123"}')
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        line = log.read_text()
        self.assertIn('AttributeError', line)
        self.assertRegex(line, r' AttributeError at \w+\.py:\d+$')  # The file and line, never the input.
        self.assertNotIn('token-abc123', line)  # Input never reaches the log.
        warnings = json.loads(self.run_cli('doctor', '--format', 'json').stdout)['warnings']
        self.assertTrue(any('hook failed 1 time' in warning and 'AttributeError' in warning for warning in warnings), warnings)
        checks = json.loads(self.run_cli('selftest', '--format', 'json').stdout)['checks']
        self.assertTrue(any(check.startswith('✗') and 'hook failed' in check for check in checks), checks)
        # A clean call adds nothing.
        self.run_cli('guard', 'hook', stdin=json.dumps(dict(tool_input=dict(command='git status'))))
        self.assertEqual(log.read_text(), line)

    def test_install_keeps_other_settings_and_remove_restores_them(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        before = dict(model='x', hooks=dict(PreToolUse=[dict(matcher='Edit', hooks=[dict(type='command', command='lint')])]))
        settings.write_text(json.dumps(before))
        self.assertEqual(self.run_cli('guard', 'install').returncode, 0)
        self.run_cli('guard', 'install')
        data = json.loads(settings.read_text())
        commands = [item['command'] for group in data['hooks']['PreToolUse'] for item in group['hooks']]
        self.assertEqual(len([c for c in commands if c.endswith('guard hook')]), 1)
        self.assertIn('lint', commands)
        self.assertIn('installed', self.run_cli('guard', 'status').stdout)
        self.run_cli('guard', 'remove')
        self.assertEqual(json.loads(settings.read_text()), before)

    def test_project_option_writes_into_the_project_only(self):
        project = self.home / 'project'
        project.mkdir()
        done = self.run_cli('guard', 'install', '--project', cwd=project)
        self.assertEqual(done.returncode, 0, done.stderr)
        written = json.loads((project / '.claude' / 'settings.json').read_text())
        self.assertEqual(written['hooks']['PreToolUse'][0]['hooks'][0]['command'], 'agentic guard hook')
        self.assertFalse((self.home / '.claude' / 'settings.json').exists())
        self.assertNotEqual(self.run_cli('guard', 'install', '--bogus', cwd=project).returncode, 0)

    def test_remove_leaves_entries_it_did_not_write(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        others = [dict(matcher='Bash', hooks=[dict(type='command', command='mylint && /x/agentic guard hook')]),
                  dict(matcher='Bash', hooks=[dict(type='command', command='echo not the agentic guard hook really')]),
                  dict(matcher='Write', hooks=[])]
        stop = [dict(hooks=[dict(type='command', command='notify-send done')])]
        settings.write_text(json.dumps(dict(hooks=dict(PreToolUse=others, Stop=stop))))
        self.run_cli('guard', 'install')
        both = json.loads(settings.read_text())['hooks']
        self.assertEqual(len(both['Stop']), 2)
        self.assertNotIn('matcher', both['Stop'][1])
        self.assertIn('reflect_hint: installed', self.run_cli('guard', 'status').stdout)
        self.run_cli('guard', 'remove')
        self.assertEqual(json.loads(settings.read_text()), dict(hooks=dict(PreToolUse=others, Stop=stop)))

    def test_a_session_end_entry_with_a_matcher_is_recognized(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        entry = dict(matcher='*', hooks=[dict(type='command', command='/x/agentic guard hook')])
        settings.write_text(json.dumps(dict(hooks=dict(Stop=[entry]))))
        status = self.run_cli('guard', 'status').stdout
        self.assertIn('reflect_hint: installed', status)
        self.assertIn('guard install', status)
        self.run_cli('guard', 'install')
        self.assertEqual(len(json.loads(settings.read_text())['hooks']['Stop']), 1)
        self.run_cli('guard', 'remove')
        self.assertEqual(json.loads(settings.read_text()), {})

    def test_install_adds_the_session_end_entry_to_an_older_installation(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        command = f"{ROOT / 'scripts' / 'agentic'} guard hook"
        settings.write_text(json.dumps(dict(hooks=dict(PreToolUse=[dict(matcher='Bash', hooks=[dict(type='command',
                                                                                                   command=command)])]))))
        status = self.run_cli('guard', 'status').stdout
        self.assertIn('reflect_hint: not installed', status)
        self.assertIn('guard install', status)
        self.run_cli('guard', 'install')
        data = json.loads(settings.read_text())['hooks']
        self.assertEqual((len(data['PreToolUse']), len(data['Stop'])), (1, 1))

    def test_install_repairs_an_entry_that_points_elsewhere(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        stale = dict(matcher='Bash', hooks=[dict(type='command', command='/old/path/agentic guard hook')])
        settings.write_text(json.dumps(dict(hooks=dict(PreToolUse=[stale]))))
        self.run_cli('guard', 'install')
        command = json.loads(settings.read_text())['hooks']['PreToolUse'][0]['hooks'][0]['command']
        self.assertIn(str(ROOT / 'scripts' / 'agentic'), command)

    def test_linked_settings_and_planted_files_are_safe(self):
        real = self.home / 'dotfiles' / 'settings.json'
        real.parent.mkdir()
        real.write_text('{"model": "x"}')
        folder = self.home / '.claude'
        folder.mkdir()
        (folder / 'settings.json').symlink_to(real)
        victim = self.home / 'victim.txt'
        victim.write_text('keep')
        (folder / 'settings.json.agentic-tmp').symlink_to(victim)
        self.assertEqual(self.run_cli('guard', 'install').returncode, 0)
        self.assertTrue((folder / 'settings.json').is_symlink())
        self.assertIn('hooks', json.loads(real.read_text()))
        self.assertEqual(victim.read_text(), 'keep')

    def test_unexpected_shapes_are_refused_without_a_traceback(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        for text in ('{"hooks": []}', '{"hooks": "x"}', '{"hooks": {"PreToolUse": {"a": 1}}}', '[1]', '{"n": 1e400}'):
            with self.subTest(text=text):
                settings.write_text(text)
                done = self.run_cli('guard', 'install')
                self.assertNotEqual(done.returncode, 0)
                self.assertNotIn('Traceback', done.stderr)
                self.assertEqual(settings.read_text(), text)

    def test_an_entry_under_another_matcher_does_not_count(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        other = dict(matcher='Write', hooks=[dict(type='command', command='/x/agentic guard hook')])
        settings.write_text(json.dumps(dict(name='Zoë', hooks=dict(PreToolUse=[other]))))
        self.assertIn('not installed', self.run_cli('guard', 'status').stdout)
        self.run_cli('guard', 'install')
        data = json.loads(settings.read_text())
        self.assertEqual([group['matcher'] for group in data['hooks']['PreToolUse']], ['Write', 'Bash'])
        self.assertIn('Zoë', settings.read_text())
        self.assertEqual([name for name in os.listdir(settings.parent) if name.startswith('.settings-')], [])

    def test_invalid_settings_are_left_alone(self):
        settings = self.home / '.claude' / 'settings.json'
        settings.parent.mkdir()
        settings.write_text('{broken')
        self.assertNotEqual(self.run_cli('guard', 'install').returncode, 0)
        self.assertEqual(settings.read_text(), '{broken')


if __name__ == '__main__':
    unittest.main()
