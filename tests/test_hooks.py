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
from agentic_dev.routes import route_gap  # noqa: E402
from session_rows import asked, assistant, loaded, ran, said, use, words  # noqa: E402

CLI = [sys.executable, str(ROOT / 'scripts' / 'agentic')]
KEY = 'AKIA' + 'Q7XKD3MNPL2RVW5T'  # Built at run time so this file holds no token.


def text(value):
    return dict(turn=0, kind='text', value=value)


def skill(name):
    return dict(turn=0, kind='skill', value=name)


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


class RouteGap(unittest.TestCase):
    def test_every_named_stage_loaded(self):
        events = [text('Route: implement → verify'), skill('implement'), skill('verify'), text('Done.')]
        self.assertEqual(route_gap(events), (['implement', 'verify'], []))

    def test_a_stage_that_never_loads_is_missing(self):
        events = [text('Route: implement → review → verify'), skill('implement'), text('All done and verified.')]
        self.assertEqual(route_gap(events)[1], ['review', 'verify'])

    def test_a_stage_reported_as_skipped_is_accounted_for(self):
        events = [text('Route: implement → verify → deliver. Deliver is skipped until you ask for a commit.'),
                  skill('implement'), skill('verify'), text('Done.')]
        self.assertEqual(route_gap(events)[1], [])
        named = [text('Route: implement → verify, skipping review'), skill('implement'), text('Done.')]
        self.assertEqual(route_gap(named)[1], ['verify'])
        later = [text('Route: implement → review'), skill('implement')]
        self.assertEqual(route_gap(later, 'Finished. I have not yet run review because the tests fail.')[1], [])
        self.assertEqual(route_gap(later, 'Finished. The review found nothing.')[1], ['review'])

    def test_a_remark_in_brackets_between_stages_keeps_the_whole_route(self):
        line = 'Route: onboard (skipped, context already gathered) → implement → verify. Reading the record first.'
        self.assertEqual(route_gap([text(line), skill('implement'), skill('verify')]), (['onboard', 'implement', 'verify'], []))
        # The remark accounts for its own stage only.
        self.assertEqual(route_gap([text(line), text('Done.')])[1], ['implement', 'verify'])
        two = 'Route: onboard (skipped) → review (covers the diff) → verify'
        self.assertEqual(route_gap([text(two), skill('verify')])[1], ['review'])
        loaded = 'Route: onboard (already loaded) → implement → verify'
        self.assertEqual(route_gap([text(loaded), skill('implement'), skill('verify')])[1], ['onboard'])

    def test_wordings_that_account_for_a_stage(self):
        base = [text('Route: implement → verify'), skill('implement')]
        for said in ('I did not load verify.', 'Verify was never loaded.', 'Verify is deferred.',
                     'Verify comes last. It is skipped here.', 'Skipped stages:\n- verify\n- deliver'):
            with self.subTest(said=said):
                self.assertEqual(route_gap(base, said)[1], [])
        for said in ('I ran verify without errors.', 'Verify passed.'):
            with self.subTest(said=said):
                self.assertEqual(route_gap(base, said)[1], ['verify'])
        for line in ('Route: implement → verify — verify skipped', 'Route: implement → verify: verify is skipped'):
            with self.subTest(line=line):
                self.assertEqual(route_gap([text(line), skill('implement')]), (['implement', 'verify'], []))

    def test_a_route_in_a_code_block_is_an_example(self):
        events = [text('Route: review'), skill('review'),
                  text('A session starts like this:\n```text\nRoute: plan → implement → verify\n```\nDone.')]
        self.assertEqual(route_gap(events), (['review'], []))

    def test_the_newest_route_counts_and_earlier_loads_still_hold(self):
        events = [text('Route: debug'), skill('debug'), text('Fixed.'), dict(turn=1, kind='user', value='now ship it'),
                  text('Route: debug → deliver'), text('Pushed.')]
        self.assertEqual(route_gap(events), (['debug', 'deliver'], ['deliver']))

    def test_no_route_means_no_gap(self):
        self.assertEqual(route_gap([text('The answer is 4.')]), (None, []))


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

    def test_a_missing_stage_keeps_the_session_going_once(self):
        self.write(words('Route: implement → verify'),
                   use('Skill', skill='implement'),
                   words('All done.'))
        done = self.stop(stop_hook_active=False)
        self.assertEqual(done.returncode, 2)
        self.assertIn('never loaded verify', done.stderr)
        self.assertNotIn('implement,', done.stderr)
        again = self.stop(stop_hook_active=True)
        self.assertEqual((again.returncode, again.stderr), (0, ''))

    def test_the_last_message_can_account_for_a_stage(self):
        self.write(words('Route: implement → verify'),
                   use('Skill', skill='implement'))
        self.assertEqual(self.stop(last_assistant_message='Verify is skipped: nothing to run.').returncode, 0)

    def rows(self, *rows):
        self.path.write_text('\n'.join(json.dumps(row) for row in rows) + '\n')

    def test_a_session_worth_reflecting_on_gets_one_hint(self):
        quiet = (ran('agentic context'), said('Route: implement'), loaded('implement'), ran('make test'), said('Done.'))
        self.rows(*quiet)
        self.assertEqual((self.stop().returncode, self.stop().stderr), (0, ''))
        # One correction can be a change of mind. Two are a pattern.
        self.rows(*quiet, asked('no, that is the wrong file'), said('Fixed.'))
        self.assertEqual(self.stop().returncode, 0)
        self.rows(*quiet, asked('no, that is the wrong file'), said('Fixed.'), asked('stop, I said the other one'), said('Fixed.'))
        done = self.stop()
        self.assertEqual(done.returncode, 2)
        self.assertIn('Reflect hint by agentic-dev', done.stderr)
        self.assertIn('2 corrections from the user', done.stderr)
        self.assertIn('`reflect`', done.stderr)
        self.assertIn('Do not load reflect yourself', done.stderr)
        self.assertEqual(self.stop(stop_hook_active=True).returncode, 0)
        # A broken stack rule counts by itself and is named.
        self.rows(*quiet, ran('git commit -m x'), said('Committed.'))
        done = self.stop()
        self.assertEqual(done.returncode, 2)
        self.assertIn('1 broken stack rule (secrets-scan)', done.stderr)
        self.assertNotIn('correction', done.stderr)

    def test_the_hint_comes_once_and_not_after_a_reflection(self):
        broken = (ran('agentic context'), said('Route: implement'), loaded('implement'), ran('git commit -m x'), said('Done.'))
        self.rows(*broken)
        hint = self.stop().stderr
        self.assertIn('Reflect hint', hint)
        # The harness records what the hook said. A session that carries the hint is not told again.
        feedback = dict(type='user', isMeta=True, message=dict(role='user', content='Stop hook feedback:\n[agentic guard hook]: ' + hint))
        self.rows(*broken, feedback, said('This session broke one rule. Say `reflect` to act on it.'), asked('next task'), said('Done.'))
        self.assertEqual(self.stop().returncode, 0)
        self.rows(*broken, asked('reflect'), loaded('reflect'), said('Three findings.'))
        self.assertEqual(self.stop().returncode, 0)

    def advice(self, route, model, *more):
        self.rows(asked('go'), assistant(words(route), model=model), loaded('implement'), *more,
                  assistant(words('Done.'), model=model))
        return self.stop()

    def test_a_route_that_suits_another_model_gets_one_advisory_line(self):
        done = self.advice('Route: implement → verify', 'claude-fable-5-2')
        self.assertEqual(done.returncode, 2)
        self.assertIn('Model advice by agentic-dev', done.stderr)
        self.assertIn('suits Opus 5.6 throughout', done.stderr)
        self.assertIn('This session runs Fable 5.2', done.stderr)
        self.assertIn("switching the model is the user's choice", done.stderr)
        # Once per route: the harness records what the hook said.
        feedback = dict(type='user', isMeta=True, message=dict(role='user', content='Stop hook feedback:\n' + done.stderr))
        self.rows(asked('go'), assistant(words('Route: implement → verify'), model='claude-fable-5-2'), loaded('implement'),
                  loaded('verify'), feedback, assistant(words('This route suits Opus 5.6.'), model='claude-fable-5-2'))
        self.assertEqual(self.stop().returncode, 0)

    def test_a_route_on_its_model_stays_quiet(self):
        self.assertEqual(self.advice('Route: implement → verify', 'claude-opus-5-6', loaded('verify')).returncode, 0)
        # Without a model in the record there is nothing to compare.
        self.assertEqual(self.advice('Route: implement → verify', None, loaded('verify')).returncode, 0)

    def test_a_route_that_moves_from_deciding_to_building_names_the_switch(self):
        done = self.advice('Route: debug → tdd → implement → review → verify', 'claude-fable-5-2',
                           *map(loaded, ('debug', 'tdd', 'review', 'verify')))
        self.assertIn('suits Fable 5.2 for debug, then Opus 5.6 from tdd on', done.stderr)
        # A cheap stage inside a route follows its neighbour instead of asking for a third model.
        done = self.advice('Route: onboard → architect → review → verify', 'claude-fable-5-2',
                           *map(loaded, ('onboard', 'architect', 'review', 'verify')))
        self.assertIn('suits Fable 5.2 for onboard → architect, then Opus 5.6 from review on', done.stderr)
        # The standard tier runs on Opus too, so an explanation on Opus needs no advice and one on Fable names Opus.
        self.assertEqual(self.advice('Route: explain', 'claude-opus-5-6', loaded('explain')).returncode, 0)
        done = self.advice('Route: explain', 'claude-fable-5-2', loaded('explain'))
        self.assertIn('suits Opus 5.6 throughout', done.stderr)

    def test_the_advice_names_at_most_one_switch(self):
        # A last planning stage stays on the model before it rather than asking for a switch back.
        done = self.advice('Route: architect → review → verify → plan', 'claude-fable-5-2',
                           *map(loaded, ('architect', 'review', 'verify', 'plan')))
        self.assertIn('suits Fable 5.2 for architect, then Opus 5.6 from review on.', done.stderr)
        # One building stage between two deciding stages is no reason to switch twice.
        done = self.advice('Route: discover → implement → plan', 'claude-opus-5-6',
                           *map(loaded, ('discover', 'plan')))
        self.assertIn('suits Fable 5.2 throughout', done.stderr)

    def test_a_missing_stage_and_a_hint_come_in_one_message(self):
        self.rows(ran('agentic context'), said('Route: implement → verify'), loaded('implement'), ran('git commit -m x'), said('Done.'))
        done = self.stop()
        self.assertEqual(done.returncode, 2)
        self.assertIn('never loaded verify', done.stderr)
        self.assertIn('Reflect hint by agentic-dev', done.stderr)
        self.assertLess(done.stderr.index('Route check'), done.stderr.index('Reflect hint'))

    def compacted(self, *blocks):
        """A session that named a route, was compacted and then continued with these blocks."""
        rows = [dict(type='assistant', message=dict(id='a', content=[words('Route: implement')])),
                dict(type='assistant', message=dict(id='b', content=[use('Skill', skill='implement')])),
                dict(type='system', subtype='compact_boundary', compactMetadata=dict(trigger='auto'))]
        rows += [dict(type='assistant', message=dict(id=f'm{index}', content=[block])) for index, block in enumerate(blocks)]
        self.path.write_text('\n'.join(json.dumps(row) for row in rows) + '\n')

    def test_a_route_named_after_a_compaction_needs_the_bootstrap_read_again(self):
        route = words('Route: implement → verify')
        load = use('Skill', skill='verify')
        self.compacted(route, load, words('Done.'))
        done = self.stop(stop_hook_active=False)
        self.assertEqual(done.returncode, 2)
        self.assertIn(str(ROOT / 'BOOTSTRAP.md'), done.stderr)
        self.assertIn('after a compaction', done.stderr)
        self.assertEqual(self.stop(stop_hook_active=True).returncode, 0)
        # Reading it after the compaction settles it, through the read tool or a shell command.
        for read in (use('Read', file_path=str(ROOT / 'BOOTSTRAP.md')),
                     use('Bash', command='cat /x/skills/BOOTSTRAP.md | head -60')):
            self.compacted(read, route, load, words('Done.'))
            self.assertEqual(self.stop().returncode, 0)
        # No new route after the compaction: nothing to choose, nothing to ask.
        self.compacted(words('Done as planned.'))
        self.assertEqual(self.stop().returncode, 0)
        # A read before the compaction was summarized away and does not count.
        rows = self.path.read_text().splitlines()
        early = json.dumps(dict(type='assistant', message=dict(id='r', content=[
            use('Read', file_path=str(ROOT / 'BOOTSTRAP.md'))])))
        later = [json.dumps(dict(type='assistant', message=dict(id=f'z{index}', content=[block])))
                 for index, block in enumerate((route, load))]
        self.path.write_text('\n'.join([early] + rows[:3] + later) + '\n')
        self.assertEqual(self.stop().returncode, 2)

    def start(self, source, **more):
        call = json.dumps(dict(hook_event_name='SessionStart', source=source, transcript_path=str(self.path), **more))
        return subprocess.run(CLI + ['guard', 'hook'], input=call, capture_output=True, text=True, cwd=self.temp.name)

    def test_after_a_compaction_the_standards_and_the_route_come_back(self):
        self.write(words('Route: implement → review → verify'),
                   use('Skill', skill='implement'))
        done = self.start('compact')
        self.assertEqual((done.returncode, done.stderr), (0, ''))
        for phrase in ('COMMUNICATION.md', 'BOOTSTRAP.md', 'implement → review → verify', 'had loaded implement',
                       'horizontal rule'):
            self.assertIn(phrase, done.stdout)
        for name in ('COMMUNICATION.md', 'BOOTSTRAP.md'):
            self.assertIn(str(ROOT / name), done.stdout)
        # The standard itself is printed, so its rules are back without a read. The harness cuts output above 10,000.
        self.assertIn((ROOT / 'COMMUNICATION.md').read_text(), done.stdout)
        self.assertIn('## Section layout', done.stdout)
        self.assertLess(len(done.stdout), 10000)
        self.assertLess(done.stdout.index('implement → review → verify'), done.stdout.index('## Section layout'))
        for source in ('startup', 'resume', 'clear'):
            self.assertEqual(self.start(source).stdout, '')
        self.path.write_text('not json\n')
        plain = self.start('compact')
        self.assertEqual(plain.returncode, 0)
        self.assertIn('COMMUNICATION.md', plain.stdout)
        self.assertIn('For every bug, failed check or unexplained result', plain.stdout)
        self.assertIn('name the route', plain.stdout)
        gone = subprocess.run(CLI + ['guard', 'hook'], input=json.dumps(dict(hook_event_name='SessionStart', source='compact')),
                              capture_output=True, text=True, cwd=self.temp.name)
        self.assertEqual(gone.returncode, 0)
        self.assertIn('COMMUNICATION.md', gone.stdout)

    def test_a_standard_too_long_to_print_is_named_for_reading(self):
        from agentic_dev import hooks
        saved = hooks.STANDARD_LIMIT
        hooks.STANDARD_LIMIT = 10
        try:
            note = hooks.compact_note({})
        finally:
            hooks.STANDARD_LIMIT = saved
        self.assertIn('read ' + str(ROOT / 'COMMUNICATION.md') + ' again', note)
        self.assertNotIn('## Section layout', note)

    def test_a_complete_route_and_unreadable_input_pass(self):
        self.write(words('Route: review'), use('Skill', skill='review'))
        self.assertEqual(self.stop().returncode, 0)
        self.path.write_text('not json\n')
        self.assertEqual(self.stop().returncode, 0)
        missing = json.dumps(dict(hook_event_name='Stop', transcript_path=str(self.path) + '.gone'))
        done = subprocess.run(CLI + ['guard', 'hook'], input=missing, capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ''))


if __name__ == '__main__':
    unittest.main()
