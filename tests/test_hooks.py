import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

from agentic_dev.hooks import commits  # noqa: E402
from session_rows import asked, loaded, ran, said, use, words  # noqa: E402

CLI = [sys.executable, str(ROOT / 'scripts' / 'agentic')]
KEY = 'AKIA' + 'Q7XKD3MNPL2RVW5T'  # Built at run time so this file holds no token.


class CommitPlaces(unittest.TestCase):
    def test_a_plain_commit_reads_the_index(self):
        for line in ('git commit -m "add x"', 'git status && git commit -m x', 'git commit --amend --no-edit',
                     'git diff --cached; git commit -F msg.txt', 'git commit -m "$(cat <<\'EOF\'\nfix a thing\nEOF\n)"'):
            with self.subTest(line=line):
                self.assertEqual(commits(line, '/repo'), [('/repo', True)])

    def test_a_command_that_stages_and_commits_reads_every_change(self):
        for line in ('git add . && git commit -m x', 'git commit -am x', 'git commit -m x src/a.py',
                     'git commit --all -m x', 'git commit -m x -- a.py', 'git rm old && git commit -m x',
                     'git commit --only a.py -m x'):
            with self.subTest(line=line):
                self.assertEqual(commits(line, '/repo'), [('/repo', False)])

    def test_a_message_is_never_read_as_an_option(self):
        for line in ('git commit -m "Add settings" -m "- handle the config"', 'git commit -mhotfix', 'git commit -m "-h"',
                     'git commit -m "--dry-run"', 'git commit --message=--help', 'git commit -qm "an idea"',
                     'git commit -F - -S', 'git commit -uno -m x', 'git commit --mess "a.py"', 'git commit -Skeyid -m o'):
            with self.subTest(line=line):
                self.assertEqual(commits(line, '/repo'), [('/repo', True)])
        self.assertEqual(commits('git commit -qam x', '/repo'), [('/repo', False)])
        self.assertEqual(commits('git commit --dry -m x', '/repo'), [])

    def test_a_repository_named_another_way_is_not_guessed(self):
        for line in ('git --git-dir=/r/.git --work-tree=/r commit -m x', 'GIT_DIR=/r/.git git commit -m x',
                     'git --work-tree /r commit -m x'):
            with self.subTest(line=line):
                self.assertEqual(commits(line, '/repo'), [])

    def test_the_folder_follows_cd_and_the_git_option(self):
        self.assertEqual(commits('cd sub && git commit -m x', '/repo'), [('/repo/sub', True)])
        self.assertEqual(commits('git -C /other commit -m x', '/repo'), [('/other', True)])
        self.assertEqual(commits('cd /a && git -C b commit -m x', '/repo'), [('/a/b', True)])
        self.assertEqual(commits('cd "$WHERE" && git commit -m x', '/repo'), [])

    def test_text_that_commits_nothing_names_no_place(self):
        for line in ('git log --oneline', 'echo "git commit -m x"', 'git commit --dry-run', 'git commit-tree abc',
                     'grep -r "git commit" docs', ''):
            with self.subTest(line=line):
                self.assertEqual(commits(line, '/repo'), [])


class CommitScan(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name, 'repo')
        self.repo.mkdir()
        self.env = dict(os.environ, HOME=self.temp.name, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        self.env['PATH'] = os.pathsep.join(part for part in self.env['PATH'].split(os.pathsep)
                                           if not Path(part, 'gitleaks').exists())
        self.git('init', '-q')
        (self.repo / 'a.txt').write_text('hello\n')
        self.git('add', 'a.txt')

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args], cwd=self.repo, check=True,
                       capture_output=True, env=self.env)

    def hook(self, command, cwd=None):
        call = json.dumps(dict(hook_event_name='PreToolUse', tool_name='Bash', tool_input=dict(command=command),
                               cwd=str(cwd or self.repo)))
        return subprocess.run(CLI + ['guard', 'hook'], input=call, capture_output=True, text=True, env=self.env,
                              cwd=self.temp.name)

    def test_a_clean_commit_passes(self):
        done = self.hook('git commit -m "add a"')
        self.assertEqual((done.returncode, done.stderr), (0, ''))

    def test_a_staged_token_stops_the_commit_without_printing_it(self):
        (self.repo / 'settings.py').write_text(f'AWS_ACCESS_KEY_ID = "{KEY}"\n')
        self.git('add', 'settings.py')
        done = self.hook('git commit -m "add settings"')
        self.assertEqual(done.returncode, 2)
        self.assertIn('commit scan', done.stderr)
        self.assertIn('settings.py', done.stderr)
        self.assertNotIn(KEY, done.stderr)
        self.assertNotIn('stages and commits together', done.stderr)

    def test_an_unstaged_token_passes_a_plain_commit_and_stops_a_staging_one(self):
        (self.repo / 'settings.py').write_text(f'AWS_ACCESS_KEY_ID = "{KEY}"\n')
        self.assertEqual(self.hook('git commit -m "add a"').returncode, 0)
        done = self.hook('git add -A && git commit -m "add all"')
        self.assertEqual(done.returncode, 2)
        self.assertIn('stages and commits together', done.stderr)

    def test_an_edit_after_staging_counts_before_the_first_commit(self):
        (self.repo / 'a.txt').write_text(f'AWS_ACCESS_KEY_ID = "{KEY}"\n')
        self.assertEqual(self.hook('git commit -m "add a"').returncode, 0)
        self.assertEqual(self.hook('git commit -am "add a"').returncode, 2)
        done = self.hook('git commit -m "Add a" -m "- handle the config"')
        self.assertEqual(done.returncode, 0)
        self.git('add', 'a.txt')
        self.assertEqual(self.hook('git commit -m "Add a" -m "- handle the config"').returncode, 2)

    def test_the_scan_runs_in_the_folder_the_command_names(self):
        (self.repo / 'settings.py').write_text(f'AWS_ACCESS_KEY_ID = "{KEY}"\n')
        self.git('add', 'settings.py')
        self.assertEqual(self.hook(f'git -C {self.repo} commit -m x', cwd=self.temp.name).returncode, 2)
        self.assertEqual(self.hook(f'cd {self.repo} && git commit -m x', cwd=self.temp.name).returncode, 2)

    def test_a_commit_outside_a_repository_is_left_to_git(self):
        done = self.hook('git commit -m x', cwd=self.temp.name)
        self.assertEqual((done.returncode, done.stderr), (0, ''))

    def test_the_command_guard_still_answers_first(self):
        done = self.hook('git commit -m x && git reset --hard')
        self.assertEqual(done.returncode, 2)
        self.assertIn('command guard', done.stderr)


class StopHook(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name, 'session.jsonl')

    def tearDown(self):
        self.temp.cleanup()

    def write(self, *blocks):
        rows = [dict(type='assistant', message=dict(id=f'm{index}', content=[block]))
                for index, block in enumerate(blocks)]
        self.path.write_text('\n'.join(json.dumps(row) for row in rows) + '\n')

    def stop(self, **more):
        call = json.dumps(dict(hook_event_name='Stop', transcript_path=str(self.path), **more))
        return subprocess.run(CLI + ['guard', 'hook'], input=call, capture_output=True, text=True, cwd=self.temp.name)

    def rows(self, *rows):
        self.path.write_text('\n'.join(json.dumps(row) for row in rows) + '\n')

    def test_a_session_worth_reflecting_on_gets_one_hint(self):
        quiet = (ran('make test'), said('Done.'))
        self.rows(*quiet)
        self.assertEqual((self.stop().returncode, self.stop().stderr), (0, ''))
        self.rows(asked('Use CSV instead of JSON'), said('Done.'))
        self.assertEqual(self.stop().returncode, 0)
        # A first correction warrants a quiet check, not an automatic edit.
        self.rows(*quiet, asked('no, that is the wrong file'), said('Fixed.'))
        done = self.stop()
        self.assertEqual(done.returncode, 2)
        self.assertIn('1 possible correction', done.stderr)
        self.assertIn('Use `reflect`', done.stderr)
        self.assertIn('without approval', done.stderr)
        self.rows(*quiet, asked('no, that is the wrong file'), loaded('reflect'), said('Fixed.'))
        self.assertEqual(self.stop().returncode, 0)
        self.rows(*quiet, asked('no, that is the wrong file'), said('Fixed.'), asked('stop, I said the other one'), said('Fixed.'))
        done = self.stop()
        self.assertEqual(done.returncode, 2)
        self.assertIn('Reflect hint by agentic-dev', done.stderr)
        self.assertIn('2 possible corrections', done.stderr)
        self.assertIn('`reflect`', done.stderr)
        self.assertIn('stay silent', done.stderr)
        self.assertEqual(self.stop(stop_hook_active=True).returncode, 0)
        # A broken stack rule counts by itself and is named.
        self.rows(*quiet, ran('git commit -m x'), said('Committed.'))
        done = self.stop()
        self.assertEqual(done.returncode, 2)
        self.assertIn('1 broken stack rule (secrets-scan)', done.stderr)
        self.assertNotIn('correction', done.stderr)

    def test_a_possible_correction_preserves_the_rule_warning(self):
        self.rows(said("JSON"), asked("Use CSV instead"), ran("git commit -m x"), said("Done."))
        hint = self.stop().stderr
        self.assertIn("Mention the missed rule", hint)
        self.assertIn("secrets-scan", hint)
        self.assertIn("genuine correction", hint)

    def test_the_hint_comes_once_and_not_after_a_reflection(self):
        broken = (ran('git commit -m x'), said('Done.'))
        self.rows(*broken)
        hint = self.stop().stderr
        self.assertIn('Reflect hint', hint)
        # The harness records what the hook said. A session that carries the hint is not told again.
        feedback = dict(type='user', isMeta=True, message=dict(role='user', content='Stop hook feedback:\n[agentic guard hook]: ' + hint))
        self.rows(*broken, feedback, said('This session broke one rule. Say `reflect` to act on it.'), asked('next task'), said('Done.'))
        self.assertEqual(self.stop().returncode, 0)
        self.rows(*broken, asked('reflect'), loaded('reflect'), said('Three findings.'))
        self.assertEqual(self.stop().returncode, 0)

    def start(self, source, **more):
        call = json.dumps(dict(hook_event_name='SessionStart', source=source, transcript_path=str(self.path), **more))
        return subprocess.run(CLI + ['guard', 'hook'], input=call, capture_output=True, text=True, cwd=self.temp.name)

    def test_after_a_compaction_the_loaded_skills_are_named(self):
        self.write(use('Skill', skill='research'), use('Skill', skill='deliver'), use('Skill', skill='research'))
        done = self.start('compact')
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        self.assertIn('had loaded: research, deliver.', done.stdout)
        self.assertIn('Load one again', done.stdout)
        for source in ('startup', 'resume', 'clear'):
            self.assertEqual(self.start(source).stdout, '')

    def test_a_compaction_without_skills_or_a_readable_record_says_nothing(self):
        self.write(words('Fixed the total.'))
        self.assertEqual(self.start('compact').stdout, '')
        self.path.write_text('not json\n')
        self.assertEqual(self.start('compact').stdout, '')
        gone = subprocess.run(CLI + ['guard', 'hook'], input=json.dumps(dict(hook_event_name='SessionStart', source='compact')),
                              capture_output=True, text=True, cwd=self.temp.name)
        self.assertEqual((gone.returncode, gone.stdout, gone.stderr), (0, '', ''))

    def test_an_ordinary_end_and_unreadable_input_pass(self):
        self.write(use('Skill', skill='research'), words('Safe to merge.'))
        self.assertEqual((self.stop().returncode, self.stop().stderr), (0, ''))
        self.path.write_text('not json\n')
        self.assertEqual(self.stop().returncode, 0)
        missing = json.dumps(dict(hook_event_name='Stop', transcript_path=str(self.path) + '.gone'))
        done = subprocess.run(CLI + ['guard', 'hook'], input=missing, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ''))


if __name__ == '__main__':
    unittest.main()
