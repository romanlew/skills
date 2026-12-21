import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / 'scripts' / 'agentic')]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

from agentic_dev.transcript import SKILLS  # noqa: E402
from session_rows import use  # noqa: E402


def attachment(**fields):
    return dict(type='attachment', attachment=fields)


def assistant(*blocks, tokens=None):
    usage = dict(input_tokens=10, cache_read_input_tokens=tokens - 10, cache_creation_input_tokens=0) if tokens else None
    return dict(type='assistant', version='9.9.9', message=dict(model='m', content=list(blocks), **(dict(usage=usage) if usage else {})))


class Loaded(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve() / 'home'
        self.work = Path(self.temp.name).resolve() / 'work'
        self.home.mkdir()
        self.work.mkdir()
        self.env = {key: value for key, value in os.environ.items() if key not in ('CLAUDE_CONFIG_DIR', 'CODEX_HOME', 'XDG_STATE_HOME')}
        self.env['HOME'] = str(self.home)
        self.folder = self.home / '.claude' / 'projects' / re.sub(r'[^A-Za-z0-9]', '-', str(self.work))
        self.folder.mkdir(parents=True)

    def write(self, *rows):
        path = self.folder / 'one.jsonl'
        path.write_text('\n'.join(json.dumps(dict(row, cwd=str(self.work))) for row in rows) + '\n')
        return path

    def run_cli(self, *args):
        return subprocess.run(CLI + list(args), capture_output=True, text=True, env=self.env, cwd=self.work)

    def start(self, skills=SKILLS, block=True):
        text = f'Read `{ROOT}/BOOTSTRAP.md`.' if block else 'Nothing of ours.'
        return [attachment(type='prompt_snapshot', systemPrompt=['s' * 3900], tools=[]),
                attachment(type='instructions', files=[dict(path='/h/CLAUDE.md', type='User', content=text)]),
                attachment(type='skill_listing', isInitial=True, names=list(skills), content='x' * 390)]

    def test_groups_come_from_the_last_compaction_on(self):
        self.write(*self.start(),
                   assistant(use('Read', file_path=str(ROOT / 'BOOTSTRAP.md')), dict(type='text', text='old ' * 3900), tokens=90000),
                   dict(type='system', subtype='compact_boundary', compactMetadata=dict(trigger='auto', preTokens=90000, postTokens=8000)),
                   dict(type='user', isCompactSummary=True, message=dict(content='s' * 7800)),
                   *self.start(),
                   dict(type='user', message=dict(content=[dict(type='tool_result', content='o' * 39000)])),
                   assistant(use('Skill', skill='review'), dict(type='text', text='t' * 390), tokens=30000),
                   dict(type='system', subtype='stop_hook_summary', hookInfos=[dict(command='/x/agentic guard hook')]))
        done = self.run_cli('context', '--loaded', '--format', 'json')
        report = json.loads(done.stdout)
        self.assertEqual(report['tokens'], 30000)
        self.assertIn('1 compaction, the last one auto from 90.0k to 8.0k', report['compaction'])
        groups = report['groups']
        self.assertEqual((groups['summary of earlier work'], groups['system prompt and tools'], groups['skill list']), (2000, 1002, 100))
        self.assertEqual(groups['conversation'], 100)
        self.assertGreater(groups['tool calls and output'], 9000)
        self.assertEqual(report['skills_loaded'], ['review'])
        self.assertEqual(report['hooks_seen'], ['Stop'])
        self.assertIn('none since the last compaction', report['standards_read'])
        text = self.run_cli('context', '--loaded').stdout
        self.assertIn('█', text)
        self.assertIn('30.0k tokens', text)
        self.assertLess(len(text.splitlines()), 22)

    def test_without_a_session_the_report_says_so(self):
        done = self.run_cli('context', '--loaded')
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('No recorded session', done.stdout)
        self.assertEqual(self.run_cli('context').returncode, 0)

    def checks(self, *args):
        done = self.run_cli('selftest', '--format', 'json', '--max-chars', '9000', *args)
        report = json.loads(done.stdout)
        return done.returncode, report, [line for line in report['checks'] if ' loaded: ' in line]

    def test_selftest_reads_what_the_session_loaded(self):
        self.write(*self.start(), assistant(use('Read', file_path=str(ROOT / 'BOOTSTRAP.md')),
                                            use('Bash', command=f'cat {ROOT}/COMMUNICATION.md'), use('Skill', skill='verify'), tokens=5000))
        _, _, loaded = self.checks()
        self.assertTrue(all(line.startswith(('✓', '?')) for line in loaded), loaded)
        self.assertTrue(any(f'all {len(SKILLS)} skills offered' in line and line.startswith('✓') for line in loaded))
        self.assertTrue(any('BOOTSTRAP.md and COMMUNICATION.md read' in line for line in loaded))

    def test_selftest_fails_on_a_missing_skill_a_foreign_block_and_lost_standards(self):
        self.write(*self.start(skills=SKILLS[:-2], block=False), assistant(tokens=5000),
                   dict(type='system', subtype='compact_boundary', compactMetadata={}), *self.start(skills=SKILLS[:-2], block=False),
                   assistant(tokens=900))
        code, report, loaded = self.checks()
        failed = [line for line in loaded if line.startswith('✗')]
        self.assertEqual(len(failed), 3, loaded)
        self.assertIn(SKILLS[-1], ' '.join(failed))
        self.assertIn('not read since the last compaction', ' '.join(failed))
        self.assertEqual((code, report['verdict']), (1, 'failed'))

    def test_selftest_names_hooks_that_are_not_registered(self):
        self.write(*self.start(), assistant(tokens=900))
        # An installation as the installer leaves it: the skills and the instruction block.
        for name in SKILLS:
            shutil.copytree(ROOT / 'skills' / name, self.home / '.claude' / 'skills' / name)
        page = self.home / '.claude' / 'CLAUDE.md'
        page.write_text('# Mine\n')
        subprocess.run([sys.executable, str(ROOT / 'scripts' / 'install_tools.py'), '--apply', str(page)], check=True, env=self.env)
        settings = self.home / '.claude' / 'settings.json'

        def hooks():
            return [line for line in self.checks()[1]['checks'] if ' hooks: ' in line]
        self.assertTrue(hooks() and hooks()[0].startswith('✗') and 'agentic guard install' in hooks()[0], hooks())
        subprocess.run(CLI + ['guard', 'install'], capture_output=True, env=self.env, cwd=self.work)
        self.assertTrue(settings.is_file())
        self.assertTrue(hooks()[0].startswith('✓') and 'compact note registered' in hooks()[0], hooks())

    def test_a_standard_printed_by_the_compact_note_counts_as_read(self):
        note = attachment(type='hook_success', hookName='SessionStart:compact', command='/x/agentic guard hook',
                          stdout=f'Note.\n\n--- {ROOT}/COMMUNICATION.md ---\n# Agentic Dev communication')
        self.write(*self.start(), assistant(tokens=5000), dict(type='system', subtype='compact_boundary', compactMetadata={}),
                   *self.start(), note, assistant(tokens=900))
        _, _, loaded = self.checks()
        line = next(line for line in loaded if 'BOOTSTRAP.md' in line)
        self.assertTrue(line.startswith('✗') and 'BOOTSTRAP.md not read' in line and 'COMMUNICATION.md not' not in line, line)
        self.assertTrue(any(line.startswith('✓') and 'compact note delivered' in line for line in loaded))

    def test_selftest_without_a_record_passes_nothing_silently(self):
        code, report, loaded = self.checks()
        self.assertEqual(len(loaded), 1)
        self.assertTrue(loaded[0].startswith('?'))
        self.write(assistant(tokens=100))
        _, _, bare = self.checks()
        self.assertTrue(any(line.startswith('?') and 'no skill list' in line for line in bare))
        self.assertFalse(any('offered' in line for line in bare))

    def test_the_probe_reads_the_answer_of_a_fresh_session(self):
        tools = Path(self.temp.name) / 'bin'
        tools.mkdir()
        fake = tools / 'claude'
        self.env['PATH'] = f"{tools}{os.pathsep}{self.env['PATH']}"
        for skills, mark in ((SKILLS, '✓'), (SKILLS[:3], '✗')):
            answer = json.dumps(dict(bootstrap=str(ROOT / 'BOOTSTRAP.md'), skills=list(skills)))
            fake.write_text('#!/bin/sh\npwd > "' + str(tools / 'where') + '"\ncat <<\'EOF\'\n' + json.dumps(dict(result=answer)) + '\nEOF\n')
            fake.chmod(0o755)
            _, report, _ = self.checks('--probe')
            live = [line for line in report['checks'] if ' live: ' in line]
            self.assertTrue(live[0].startswith(mark), live)
            self.assertNotEqual((tools / 'where').read_text().strip(), str(self.work))
        fake.write_text('#!/bin/sh\necho not json\n')
        _, report, _ = self.checks('--probe')
        self.assertTrue([line for line in report['checks'] if ' live: ' in line][0].startswith('?'))


if __name__ == '__main__':
    unittest.main()
