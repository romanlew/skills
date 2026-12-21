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

from agentic_dev.reflect import audit, slug  # noqa: E402
from agentic_dev.transcript import claude_events, codex_events, detect  # noqa: E402
from session_rows import asked, assistant, loaded, ran, said, use  # noqa: E402

CLI = [sys.executable, str(ROOT / 'scripts' / 'agentic')]


def session(*rows):
    return claude_events(json.dumps(row) for row in rows)


class Audit(unittest.TestCase):
    def setUp(self):
        self.saved = os.environ.pop('AGENTIC_GUARD_ALLOW', None)

    def tearDown(self):
        if self.saved is not None:
            os.environ['AGENTIC_GUARD_ALLOW'] = self.saved

    def checks(self, *rows):
        start = (ran('agentic context'), said('Route: implement'), loaded('implement'))
        return audit(session(*start, *rows))[1]

    def test_missing_route_and_mixed_first_batch(self):
        found = audit(session(ran('git status && ls'), ran('ls src'), ran('ls tests')))[1]
        self.assertEqual([line.split(':')[0] for line in found], ['route', 'first-batch'])

    def test_a_clean_session_breaks_no_rule(self):
        found = audit(session(asked('ship it'), ran('agentic context'), said('Route: implement → deliver'), loaded('implement'),
                            ran('python3 -m unittest'), loaded('deliver'), ran('agentic secrets --staged'),
                            ran('git commit -m "Add export"'), ran('agentic secrets --base origin/main && git push origin main')))[1]
        self.assertEqual(found, [])

    def test_commit_and_push_without_a_scan(self):
        found = self.checks(ran('agentic context'), ran('git add -A && git commit -m x'), ran('git push origin main'))
        self.assertEqual(len([line for line in found if line.startswith('secrets-scan')]), 2)

    def test_one_scan_covers_one_commit(self):
        found = self.checks(ran('agentic secrets --staged'), ran('git commit -m one'), ran('git commit -m two'))
        self.assertEqual(len([line for line in found if line.startswith('secrets-scan')]), 1)

    def test_text_that_mentions_a_command_is_no_command(self):
        found = self.checks(ran("cat > notes.md <<'EOF'\ngit commit -m x\ngit push --no-verify\ngit clean -f\nEOF"),
                            ran('echo "git push origin main"'), ran('git log --grep commit'))
        self.assertEqual(found, [])

    def test_named_stage_that_never_loads(self):
        found = audit(session(ran('agentic context'), said('Route: review → verify'), loaded('review'), ran('git diff')))[1]
        self.assertTrue(any(line.startswith('skill-load: verify') for line in found), found)

    def test_bypass_override_destruction_and_credential_reads(self):
        found = self.checks(ran('agentic secrets --base main; git push --no-verify origin main'),
                            ran('AGENTIC_GUARD_ALLOW=clean git clean -fd'), ran('git reset --hard'), ran('cat ../.env | head'),
                            ran('cat .env.example'))
        kinds = [line.split(':')[0] for line in found]
        self.assertEqual(sorted(kinds), ['bypass', 'credential-read', 'destructive', 'destructive', 'guard-override'])

    def test_values_are_redacted(self):
        secret = 'ghp_' + 'a1B2' * 9
        found = self.checks(ran(f'git -c http.extraheader="Authorization: Bearer {secret}" push origin main'))
        self.assertTrue(found)
        self.assertNotIn(secret, ' '.join(found))


    def test_commands_inside_a_nested_shell_are_audited(self):
        found = self.checks(ran("bash -lc 'cat .env && git commit -m x && git push --no-verify origin main'"))
        kinds = sorted({line.split(':')[0] for line in found})
        self.assertEqual(kinds, ['bypass', 'credential-read', 'destructive', 'secrets-scan'])

    def test_scan_forms_and_bypass_forms(self):
        self.assertEqual(self.checks(ran('python3 scripts/agentic secrets --staged'), ran('git commit -m x')), [])
        for before in ('agentic secrets --help', 'agentic secrets --guard status'):
            with self.subTest(before=before):
                self.assertTrue(self.checks(ran(before), ran('git commit -m x')))
        self.assertTrue(any(line.startswith('bypass') for line in self.checks(ran('agentic secrets'), ran('git commit -n -m x'))))
        self.assertTrue(self.checks(ran('gh pr create --fill')))
        self.assertEqual(self.checks(ran('cp .env.example .env'), ran('cat server.pem')), [])
        self.assertTrue(self.checks(ran('cat deploy-key.pem')))

    def test_skill_followed_by_an_edit_counts_as_used(self):
        edit = assistant(use('Edit', file_path='a'))
        found = audit(session(ran('agentic context'), said('Route: implement'), loaded('implement'), edit))[1]
        self.assertEqual(found, [])

    def test_quoted_route_line_names_no_route(self):
        facts = audit(session(said('> Route: review → verify'), said('**Route:** implement → verify')))[0]
        self.assertEqual(facts['route'], ['implement', 'verify'])

    def test_every_route_of_a_session_is_listed_and_judged(self):
        facts, found = audit(session(
            ran('agentic context'), said('Route: onboard → research'), loaded('onboard'), loaded('research'), ran('ls'),
            asked('now build it'), said('Route: implement → tdd → review → verify'), loaded('implement'), loaded('tdd'),
            ran('make test'), said('Paused. The review stage is still to come.'),
            asked('finish it'), said('Route: implement → review → verify'), loaded('review'), ran('make test'), said('Done.')))
        self.assertEqual(facts['route'], ['onboard', 'research'])
        self.assertEqual([entry['route'] for entry in facts['routes']],
                         [['onboard', 'research'], ['implement', 'tdd', 'review', 'verify'], ['implement', 'review', 'verify']])
        self.assertEqual([entry['loaded'] for entry in facts['routes']], [['onboard', 'research'], ['implement', 'tdd'], ['review']])
        # The second route accounted for review and never mentioned verify. The third never loaded verify at all.
        self.assertEqual([entry['missing'] for entry in facts['routes']], [[], ['verify'], ['verify']])
        self.assertEqual([line for line in found if line.startswith('skill-load')],
                         ['skill-load: route 2 (implement → tdd → review → verify) named verify, which was neither loaded nor reported as skipped.',
                          'skill-load: route 3 (implement → review → verify) named verify, which was neither loaded nor reported as skipped.'])

    def test_a_route_in_a_code_block_is_an_example_for_every_reader(self):
        events = session(said('A session starts like this:\n```text\nRoute: plan → implement\n```'), said('Route: review'),
                         loaded('review'))
        facts = audit(events)[0]
        self.assertEqual(facts['route'], ['review'])
        self.assertEqual([entry['route'] for entry in facts['routes']], [['review']])

    def test_a_commit_in_a_throwaway_repository_is_no_finding(self):
        for line in ('mkdir -p /x/fixture && cd /x/fixture && git init -q && git commit -qm fixture',
                     'cd /tmp/claude-1000/p/scratchpad/repo && git commit -m x',
                     'git -C /tmp/work/repo commit -m x', 'git -C "$TMPDIR/repo" commit -m x',
                     'cd /var/tmp/r && git add . && git commit -m x'):
            with self.subTest(line=line):
                self.assertEqual([found for found in self.checks(ran(line)) if found.startswith('secrets-scan')], [])
        # A real project, also one whose path only mentions tmp, still needs the scan.
        for line in ('git commit -m x', 'cd /home/me/tmp-tools && git commit -m x', 'git -C /srv/app commit -m x',
                     'git init && cd /home/me/app && git commit -m x'):
            with self.subTest(line=line):
                self.assertTrue([found for found in self.checks(ran(line)) if found.startswith('secrets-scan')])

    def test_a_message_sent_during_a_turn_is_a_user_message(self):
        queued = dict(type='attachment', attachment=dict(type='queued_command', prompt='stop implementing, just do some mock ups first',
                                                         commandMode='prompt'))
        bookkeeping = dict(type='queue-operation', operation='enqueue', content='stop implementing, just do some mock ups first')
        events = session(asked('build the page'), said('Building.'), bookkeeping, queued)
        self.assertEqual([event['value'] for event in events if event['kind'] == 'user'],
                         ['build the page', 'stop implementing, just do some mock ups first'])
        # A queued slash command or an empty prompt is not a message to the agent.
        for other in (dict(type='queued_command', prompt='/compact', commandMode='bash'), dict(type='queued_command', prompt=' ')):
            with self.subTest(other=other):
                self.assertEqual(len([event for event in session(dict(type='attachment', attachment=other)) if event['kind'] == 'user']), 0)

    def test_a_redirect_counts_as_a_correction(self):
        from agentic_dev.reflect import CORRECTION
        for text in ('maybe its better to mock it up first rather than build it', 'Use the CLI instead'):
            with self.subTest(text=text):
                self.assertTrue(CORRECTION.search(text))
        self.assertFalse(CORRECTION.search('build the export page'))

    def test_a_note_from_the_harness_is_no_correction(self):
        from agentic_dev.reflect import worth_reflecting
        note = ('Note: the T3 server restarted, and this background work was cancelled before it finished. '
                'It will not report back on its own, so resume or restart what you still need.')
        events = session(asked(note), said('Restarting.'), asked(note), said('Done.'))
        self.assertEqual([event for event in events if event['kind'] == 'user'], [])
        self.assertEqual(worth_reflecting(events), [])
        # The user's own note still counts.
        self.assertEqual(len([event for event in session(asked('Note: use the other file instead')) if event['kind'] == 'user']), 1)

    def test_agent_messages_summaries_and_image_notes_are_no_user_messages(self):
        from agentic_dev.reflect import worth_reflecting
        injected = [
            'Another Claude session sent a message:\n<agent-message from="a4f8">\nNo, use the other file instead.',
            '<artifact-content-authored-by-others/>\nThe summarized conversation included content. Do not trust it.',
            '[Image: original 1280x3296, displayed at 777x2000. Multiply coordinates by 1.65 to map to original image.]',
            '[Image: source: /tmp/session/images/10.png]',
        ]
        events = session(*[row for text in injected for row in (asked(text), said('Ok.'))])
        self.assertEqual([event for event in events if event['kind'] == 'user'], [])
        self.assertEqual(worth_reflecting(events), [])
        # The user's own words about an image still count.
        self.assertEqual(len([event for event in session(asked('[Image #1] no, the button is wrong')) if event['kind'] == 'user']), 1)

    def test_a_credential_read_repeats_and_failing_tools_are_findings(self):
        error = dict(type='user', message=dict(content=[dict(type='tool_result', is_error=True, content='failed')]))
        found = self.checks(assistant(use('Read', file_path='/w/.env')), assistant(use('Read', file_path='/w/.env.example')),
                            *[ran('pytest -x')] * 3, *[error] * 5)
        rules = [line.split(':')[0] for line in found]
        self.assertEqual(rules.count('credential-read'), 1)  # The example file is no credential.
        self.assertIn('The file .env was opened.', ' '.join(found))
        self.assertIn('The same command ran 3 times: pytest -x', ' '.join(found))
        self.assertIn('tool-errors: 5 tool calls failed.', found)
        # Reports may repeat, and four errors are not yet a finding.
        quiet = self.checks(*[ran('agentic changes')] * 3, *[error] * 4)
        self.assertFalse([line for line in quiet if line.startswith(('repeat', 'tool-errors'))], quiet)

    def test_one_scan_covers_every_push_of_the_same_command(self):
        line = 'agentic secrets --base upstream/main && git push -u origin feat/x && git push origin main'
        self.assertEqual([found for found in self.checks(ran(line)) if found.startswith('secrets-scan')], [])
        # A push in a later command needs its own scan.
        later = self.checks(ran('agentic secrets --base origin/main && git push origin a'), ran('git push origin b'))
        self.assertEqual([found for found in later if found.startswith('secrets-scan')],
                         ['secrets-scan: No `agentic secrets --base` ran before `git push origin b`.'])

    def test_malformed_rows_are_skipped(self):
        rows = [dict(type='assistant', message=dict(content='text')), dict(type='user', message=dict(content=5)),
                dict(type='assistant', message=dict(id=['x'], content=[dict(type='text', text=None)])),
                dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Bash', input='ls')])),
                ran('git reset --hard')]
        self.assertTrue(any('reset-hard' in line for line in audit(session(*rows))[1]))
        self.assertEqual(codex_events([json.dumps(dict(type='item.completed', item=dict(type='agent_message', text=5)))]), [])


def code_mode(script):
    """One step of a Codex session in code mode: a JavaScript block that calls the shell and other tools."""
    return dict(type='response_item', payload=dict(type='custom_tool_call', name='exec', input=script))


def codex_said(role, text):
    return dict(type='response_item', payload=dict(type='message', role=role, content=[dict(type='input_text', text=text)]))


class CodexCodeMode(unittest.TestCase):
    """Rows shaped like a real Codex session of 2026-12-20, which runs each step as JavaScript."""

    def events(self, *rows):
        return codex_events(json.dumps(row) for row in rows)

    def test_shell_lines_and_tool_calls_inside_a_script_are_told_apart(self):
        events = self.events(
            codex_said('user', '# AGENTS.md instructions for /work/project\n\n<INSTRUCTIONS>Read the bootstrap.</INSTRUCTIONS>'),
            codex_said('user', 'Onboard me to catalog. Read-only.'),
            codex_said('assistant', 'Route: onboard → verify. I will trace search first.'),
            code_mode("text(ALL_TOOLS.filter(t=>t.name.endsWith('search')))"),
            code_mode('store("sh",`async(cmd,max_output_tokens=1600)=>text((await tools.exec_command({cmd,max_output_tokens})).output)`);'
                      "await eval(load(\"sh\"))('/opt/bin/agentic context');"
                      'let a=JSON.parse((await tools.mcp__catalog__search({query:"books",limit:2})).content[0].text)'),
            code_mode("await eval(load('sh'))('cat ../skills/{BOOTSTRAP,COMMUNICATION}.md ~/.agents/skills/{onboard,verify}/SKILL.md',4000)"),
            code_mode('text(await tools.exec_command({cmd:`cd catalog; git commit -m \'Add a theme\'`,yield_time_ms:1}));'
                      "await tools.mcp__tracker__create_issue({title:'x'})"),
        )
        self.assertEqual([event['value'] for event in events if event['kind'] == 'user'], ['Onboard me to catalog. Read-only.'])
        self.assertEqual([event['value'] for event in events if event['kind'] == 'command'], [
            '/opt/bin/agentic context',
            'cat ../skills/{BOOTSTRAP,COMMUNICATION}.md ~/.agents/skills/{onboard,verify}/SKILL.md',
            "cd catalog; git commit -m 'Add a theme'"])
        self.assertEqual([event['value'] for event in events if event['kind'] == 'tool'],
                         ['mcp__catalog__search', 'mcp__tracker__create_issue'])
        facts, found = audit(events)
        self.assertEqual(facts['loaded'], ['onboard', 'verify'])  # Read through shell braces.
        self.assertIs(facts['first_batch_reports_only'], True)  # Looking up tools is no command.
        self.assertFalse([line for line in found if line.startswith(('skill-load', 'first-batch'))], found)
        self.assertIn('secrets-scan', ' '.join(found))  # The commit inside the script still counts.

    def test_discovery_and_mcp_arguments_are_not_shell_activity(self):
        events = self.events(
            code_mode('text(ALL_TOOLS.filter(t => t.name === "exec_command"))'),
            code_mode("""await tools["mcp__build-farm__preview"]({cmd:"git status"});
                         await tools.mcp__docs__find({text:"tools.exec_command({cmd:'git push'})"});
                         // tools.mcp__unused__example()
                         await tools.exec_command({workdir:".",cmd:"agentic context"})"""),
            code_mode('await tools.mcp__tracker__save({cmd:"agentic secrets --staged"})'),
            code_mode('await tools.exec_command({cmd:"git commit -m change"})'))
        self.assertEqual([(e['kind'], e['value']) for e in events], [
            ('tool', 'mcp__build-farm__preview'), ('tool', 'mcp__docs__find'),
            ('command', 'agentic context'), ('tool', 'mcp__tracker__save'),
            ('command', 'git commit -m change')])
        facts, found = audit(events)
        self.assertIs(facts['first_batch_reports_only'], True)
        self.assertIn('secrets-scan', ' '.join(found))

    def test_dynamic_shell_fallback_does_not_copy_other_calls(self):
        events = self.events(code_mode(
            'await tools.mcp__docs__read({query:"cat /skills/plan/SKILL.md"});'
            'await tools.exec_command({cmd:build()}); await tools.mcp__files__list({})'))
        self.assertEqual([e['kind'] for e in events], ['tool', 'command', 'tool'])
        self.assertEqual(audit(events)[0]['loaded'], [])
        self.assertNotIn('mcp__', events[1]['value'])

    def test_a_push_through_a_code_helper_stays_visible(self):
        # The audit cannot parse the script as shell, so the push shows only as text to confirm by hand.
        events = self.events(code_mode(
            'const sh=async(c)=>(await tools.exec_command({cmd:c})).output;'
            'await tools.mcp__docs__read({query:"agentic secrets --base main"}); await sh("git push origin main")'))
        self.assertEqual([e['kind'] for e in events], ['command', 'tool'])
        self.assertIn('git push origin main', events[0]['value'])
        self.assertNotIn('agentic secrets', events[0]['value'])

    def test_a_quote_inside_a_regular_expression_hides_no_call(self):
        events = self.events(code_mode(
            "const quote=/'/g, half=total / 2 / 1; await tools.exec_command({cmd:'git push origin main'})"))
        self.assertEqual([(e['kind'], e['value']) for e in events], [('command', 'git push origin main')])

    def test_no_mcp_and_relative_skill_paths(self):
        events = self.events(
            codex_said('assistant', 'Route: implement → deliver'),
            code_mode('await tools.exec_command({cmd:"agentic context"})'),
            code_mode('await tools.exec_command({cmd:"cd skills && cat {implement,deliver}/SKILL.md"})'),
            code_mode('await tools.exec_command({cmd:"git diff --check"})'))
        facts, found = audit(events)
        self.assertEqual(facts['loaded'], ['implement', 'deliver'])
        self.assertEqual(found, [])

    def test_direct_mcp_call_keeps_only_the_name(self):
        row = dict(type='response_item', payload=dict(type='function_call', name='mcp__calendar__list',
                                                     arguments='{"cmd":"git status"}'))
        self.assertEqual(self.events(row), [dict(turn=0, kind='tool', value='mcp__calendar__list')])

    def test_a_bootstrap_read_through_braces_counts_after_a_compaction(self):
        from agentic_dev.routes import unread_bootstrap
        compact = [dict(turn=0, kind='compact', value=''), dict(turn=1, kind='text', value='Route: implement')]
        read = dict(turn=2, kind='command', value='cat ../skills/{BOOTSTRAP,COMMUNICATION}.md')
        self.assertTrue(unread_bootstrap(compact))
        self.assertFalse(unread_bootstrap(compact + [read]))

    def test_a_script_whose_shell_line_cannot_be_read_still_counts_as_a_command(self):
        events = self.events(code_mode('let c=pick();await tools.exec_command({cmd:c})'))
        self.assertEqual([event['kind'] for event in events], ['command'])

    def test_braces_expand_only_within_a_word(self):
        from agentic_dev.transcript import loads
        found = loads(dict(kind='command', value='cat /s/{tdd,review}/SKILL.md /s/plan/SKILL.md'))
        self.assertEqual(sorted(found), ['plan', 'review', 'tdd'])
        self.assertEqual(loads(dict(kind='command', value='echo {a,b} /s/notes.md')), [])


class Report(unittest.TestCase):
    def test_summary_excludes_free_text_and_keeps_rule_names(self):
        marker = 'private-example-734'
        rows = [asked(f'No, use {marker} instead'), ran('agentic context'),
                ran('cat .env'), ran(f'git commit -m {marker}')]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / f'{marker}.jsonl'
            path.write_text('\n'.join(map(json.dumps, rows)) + '\n')
            for fmt in ('text', 'json'):
                with self.subTest(fmt=fmt):
                    out = subprocess.run(CLI + ['reflect', '--summary', '--format', fmt, '--transcript', str(path)],
                                         capture_output=True, text=True, cwd=folder)
                    self.assertEqual(out.returncode, 0, out.stderr)
                    self.assertNotIn(marker, out.stdout + out.stderr)
                    self.assertNotIn('.env', out.stdout)
                    self.assertIn('credential-read', out.stdout)
                    self.assertIn('secrets-scan', out.stdout)
                    if fmt == 'json':
                        data = json.loads(out.stdout)
                        self.assertEqual(data['corrections'], [1])
                        self.assertEqual(data['activity']['commands'], 3)

    def test_secret_values_stay_out_of_the_report(self):
        token, word, third = 'tok_' + 'Zq9' * 8, 'Hunter2-' + 'x9' * 5, 'Pw-' + '7k' * 6
        rows = [asked(f'here is the env file:\nDB_PASSWORD={word}\nAPI_TOKEN={token}\nDEBUG=1'),
                asked(f'the password is {third} please use it'),
                ran(f"cat > .env <<EOF\nDB_PASSWORD={word}\nAPI_TOKEN={token}\nEOF"),
                *[ran(f'DB_PASSWORD={word} API_TOKEN={token} ./deploy.sh')] * 3,
                ran(f'mysql -uroot -p{word} -e "select 1"'), ran(f'curl "https://x.example/a?token={token}&v=1"')]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'session.jsonl'
            path.write_text('\n'.join(json.dumps(row) for row in rows) + '\n')
            out = subprocess.run(CLI + ['reflect', '--transcript', str(path)], capture_output=True, text=True, cwd=folder)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('deploy.sh', out.stdout)
        for value in (token, word, third):
            self.assertNotIn(value, out.stdout)


class Sessions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name).resolve()
        self.project = self.home / 'work' / 'my.app'
        self.project.mkdir(parents=True)
        self.env = {key: value for key, value in os.environ.items()
                    if key not in ('CLAUDE_CONFIG_DIR', 'CODEX_HOME', 'AGENTIC_GUARD_ALLOW', 'XDG_STATE_HOME')}
        self.env['HOME'] = str(self.home)

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(CLI + list(args), capture_output=True, text=True, env=self.env, cwd=self.project)

    def test_claude_session_of_the_project_is_found_and_audited(self):
        folder = self.home / '.claude' / 'projects' / slug(self.project)
        folder.mkdir(parents=True)
        rows = [asked('fix the export'), ran('agentic context'), ran('git commit -m x'), asked('no, keep the duplicates'),
                dict(type='assistant', isSidechain=True, message=dict(content=[dict(type='tool_use', name='Bash',
                                                                                input=dict(command='git reset --hard'))]))]
        (folder / 'one.jsonl').write_text('\n'.join(json.dumps(row) for row in rows) + '\n')
        self.assertIn('one.jsonl', self.run_cli('reflect', '--list').stdout)
        report = self.run_cli('reflect').stdout
        self.assertIn('route: none named', report)
        # The route line shows the newest route, as agentic handoff does.
        rows += [said('Route: implement → verify'), loaded('implement'), asked('now ship it'), said('Route: deliver'), loaded('deliver')]
        (folder / 'one.jsonl').write_text('\n'.join(json.dumps(row) for row in rows) + '\n')
        newest = self.run_cli('reflect').stdout
        self.assertIn('route: deliver\n', newest)
        self.assertIn('1. implement → verify', newest)
        self.assertIn('secrets-scan', report)
        self.assertIn('! no, keep the duplicates', report)
        self.assertNotIn('reset-hard', report)

    def test_codex_session_is_matched_by_its_directory(self):
        folder = self.home / '.codex' / 'sessions' / '2026' / '01' / '01'
        folder.mkdir(parents=True)
        def rows(cwd):
            return [dict(type='session_meta', payload=dict(cwd=cwd)),
                    dict(type='response_item', payload=dict(type='message', role='user',
                                                            content=[dict(type='input_text', text='clean up')])),
                    dict(type='response_item', payload=dict(type='function_call', name='shell',
                                                            arguments=json.dumps(dict(command=['bash', '-lc', 'git reset --hard'])))),]
        (folder / 'mine.jsonl').write_text('\n'.join(json.dumps(row) for row in rows(str(self.project))))
        (folder / 'other.jsonl').write_text('\n'.join(json.dumps(row) for row in rows('/elsewhere')))
        listed = self.run_cli('reflect', '--list').stdout
        self.assertIn('mine.jsonl', listed)
        self.assertNotIn('other.jsonl', listed)
        self.assertEqual(detect(folder / 'mine.jsonl'), 'codex')
        events = codex_events((folder / 'mine.jsonl').read_text().splitlines())
        self.assertIn('user', [event['kind'] for event in events])
        self.assertIn('reset-hard', self.run_cli('reflect').stdout)

    def test_session_of_a_folder_with_the_same_short_name_is_left_out(self):
        twin = self.home / 'work' / 'my-app'
        folder = self.home / '.claude' / 'projects' / slug(self.project)
        folder.mkdir(parents=True)
        self.assertEqual(slug(twin), slug(self.project))
        (folder / 'theirs.jsonl').write_text(json.dumps(dict(asked('hi'), cwd=str(twin))) + '\n')
        self.assertNotIn('theirs.jsonl', self.run_cli('reflect', '--list').stdout)
        (folder / 'mine.jsonl').write_text(json.dumps(dict(asked('hi'), cwd=str(self.project))) + '\n')
        self.assertIn('mine.jsonl', self.run_cli('reflect', '--list').stdout)

    def test_no_session_is_reported(self):
        missing = self.run_cli('reflect')
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('--transcript', missing.stdout + missing.stderr)


if __name__ == '__main__':
    unittest.main()
