import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / 'scripts' / 'agentic')]


class Prose(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve() / 'repo'
        self.root.mkdir()
        self.env = dict(os.environ, HOME=self.temp.name)
        self.git('init', '-q', '-b', 'main')
        (self.root / 'guide.md').write_text('# Guide\n\nWe leverage the old text in order to stay untouched.\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'initial')

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=T', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                        *args], cwd=self.root, check=True, capture_output=True)

    def run_cli(self, *args):
        done = subprocess.run(CLI + ['prose', '--format', 'json', *args], capture_output=True, text=True, env=self.env,
                              cwd=self.root)
        return done.returncode, json.loads(done.stdout)

    def rules(self, report, key):
        return [line.split(' ', 1)[1].split(':')[0] for line in report.get(key, [])]

    def test_only_added_lines_are_judged(self):
        code, report = self.run_cli()
        self.assertEqual((code, report['verdict']), (0, 'clean'))
        with (self.root / 'guide.md').open('a') as out:
            out.write('\nWe utilize the new text.\n')
        code, report = self.run_cli()
        self.assertEqual(report['notes'], ['guide.md:5 vocabulary: utilize'])
        self.assertEqual(code, 0)
        self.assertEqual(self.run_cli('--fail-on', 'note')[0], 1)
        self.git('add', '.')
        self.assertEqual(self.run_cli('--staged')[1]['notes'], ['guide.md:5 vocabulary: utilize'])
        self.git('commit', '-qm', 'more')
        self.assertEqual(self.run_cli('--base', 'HEAD~1')[1]['notes'], ['guide.md:5 vocabulary: utilize'])
        self.assertEqual(len(self.run_cli('guide.md')[1]['notes']), 3)

    def test_a_missing_link_target_fails(self):
        (self.root / 'docs').mkdir()
        (self.root / 'docs' / 'a.md').write_text(
            'See [the guide](../guide.md), [the site](https://example.com), [a part](#part) and [gone](missing.md).\n'
            'An image ![shot](shot.png) and code `[x](nowhere.md)`.\n'
            'A page that comes [later](later.md). <!-- prose:allow -->\n')
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(report['fix'], ['docs/a.md:1 link: missing.md', 'docs/a.md:2 link: shot.png'])

    def test_glossary_words_to_avoid(self):
        (self.root / 'GLOSSARY.md').write_text('# Reporting\n\n**Export**:\nA file with every row.\n_Avoid_: download, dump\n')
        (self.root / 'new.md').write_text('Start the download from the page. `download` in code is fine.\nDumps are large.\n')
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(report['fix'], ['new.md:1 glossary: download → Export', 'new.md:2 glossary: Dumps → Export'])
        self.assertIn('2 words', report['glossary'])

    def test_patterns_and_where_they_do_not_apply(self):
        (self.root / 'new.md').write_text('\n'.join([
            '---', 'description: we leverage front matter', '---', '# Getting Started With The Export Tool', '',
            'It is not just fast but also small. I hope this helps!', 'The first part works — the second fails.',
            '[CLI first](guide.md) — Use the report.', 'Click [here](guide.md).', 'All eleven skills load.', '',
            '1. Simply run the command.', '', '```sh', 'echo utilize leverage in order to', '```', '',
            'This sentence ' + 'goes on and on ' * 14 + 'until it ends.', '']))
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(self.rules(report, 'fix'), ['chatbot'])
        self.assertEqual(sorted(self.rules(report, 'notes')),
                         ['contrast', 'count', 'dash', 'dash', 'easy', 'heading', 'link_text', 'long'])
        self.assertNotIn('leverage', json.dumps(report))

    def test_inflated_verbs_vague_sources_metaphors_and_curly_quotes(self):
        (self.root / 'new.md').write_text('\n'.join([
            'The cache serves as the store and boasts a fast path.', '', 'Experts believe the queue is safe.', '',
            'Paging is the paradigm here.', '', 'Run \u201cagentic context\u201d first.', '',
            'The cache is the store. Paging uses two numbers. Run "agentic context" first.', '']))
        code, report = self.run_cli('new.md')
        self.assertEqual(sorted(self.rules(report, 'notes')), ['quotes', 'source', 'verb', 'vocabulary'])
        self.assertEqual(len(report['notes']), 4, report['notes'])

    def test_every_dash_between_words_is_noted_and_ranges_are_not(self):
        (self.root / 'new.md').write_text('\n'.join([
            '- **Agent** \u2014 Codex or Claude Code.', '', '[Guide](guide.md) \u2014 Use the report.', '',
            'The export\u2014the old one\u2014is gone.', '', 'Aim for 500\u2013800 words. Pages 2\u20134 load.', '',
            'Moreover, the cache holds. Additionally, it is fast.', '',
            '| Mode | Note |', '|---|---|', '| local | \u2014 |', '']))
        code, report = self.run_cli('new.md')
        notes = report.get('notes', [])
        self.assertEqual([line.split(' ')[0].split(':')[1] for line in notes if ' dash:' in line], ['1', '3', '5'], notes)
        self.assertEqual([line.split(' ')[0].split(':')[1] for line in notes if ' connector:' in line], ['9'], notes)

    def test_an_unexplained_abbreviation_is_noted_once(self):
        (self.root / 'new.md').write_text('\n'.join([
            'Record it in an ADR. The ADR stays.', '', 'WP01 is next. Then WP02 follows.', '',
            'A decision record (DR) is short. The DR names a trade-off.', '',
            'The CLI and the CI job read the JSON file.', '', 'Read [AGENTS.md](guide.md) first.', '']))
        code, report = self.run_cli('new.md')
        found = [line.split(' ', 2)[2] for line in report.get('notes', []) if ' abbreviation:' in line]
        self.assertEqual(found, ['ADR', 'WP01', 'WP02'], report.get('notes'))

    def test_staged_and_base_read_what_they_name(self):
        (self.root / 'new.md').write_text('One.\n\nTwo.\n\nSee [gone](missing.md).\n')
        self.git('add', '.')
        (self.root / 'new.md').write_text('Zero.\n\nMore.\n\nOne.\n\nTwo.\n\nSee [there](guide.md).\n')
        code, report = self.run_cli('--staged')
        self.assertEqual((code, report['fix']), (1, ['new.md:5 link: missing.md']))
        self.git('commit', '-qm', 'broken')
        code, report = self.run_cli('--base', 'HEAD~1')
        self.assertEqual((code, report['fix']), (1, ['new.md:5 link: missing.md']))
        self.assertEqual(self.run_cli()[1]['verdict'], 'clean')

    def test_link_and_glossary_forms_that_are_fine(self):
        (self.root / 'my dir').mkdir()
        (self.root / 'my dir' / 'b c.md').write_text('x\n')
        (self.root / 'foo_(bar).md').write_text('x\n')
        (self.root / 'GLOSSARY.md').write_text('**Skill guide**:\nA page.\n_Avoid_: guide, fuss\n\nThings to avoid: n/a\n')
        (self.root / 'new.md').write_text('\n'.join([
            '[a](my%20dir/b%20c.md) and [b](foo_(bar).md) and arr[i](x) and ``[t](p2.md)``.', '<!-- [c](hidden.md) -->',
            'Read the skill guide first. A fuſs follows.', '', '````md', '```bash', 'echo guide [d](inner.md)', '```',
            '````', '', '~~~', '```', 'guide [e](tilde.md)', '~~~', '', 'After the block the guide is judged.', '']))
        code, report = self.run_cli()
        self.assertEqual(report.get('fix'), ['new.md:16 glossary: guide → Skill guide'])

    def test_a_path_or_command_in_code_font_has_to_exist(self):
        (self.root / 'docs').mkdir()
        (self.root / 'docs' / 'a.md').write_text('x\n')
        (self.root / 'new.md').write_text('\n'.join([
            'Read `docs/gone.md` and `docs/a.md`, then `src/app.py`, `docs/<name>.md`, `docs/*.md` and `~/docs/x.md`.',
            'Run `agentic changes --staged`, `agentic changes --stagd` and `agentic nosuch --base main`.',
            'Also `agentic checks -- make --anything`, `agentic <command>`, `agentic resolve lead --parent x` and',
            '`agentic prose --fail-on=note docs`. Later `docs/later.md` arrives. <!-- prose:allow -->',
            '', '```sh', 'agentic changes --nope docs/none.md', '```', '']))
        (self.root / 'docs' / 'b.md').write_text('See `a.md`, `docs/a.md` and `docs/gone.md`.\n')
        code, report = self.run_cli()
        self.assertEqual(code, 1)
        self.assertEqual(report['fix'], ['new.md:2 command: agentic changes --stagd', 'new.md:2 command: agentic nosuch'])
        self.assertEqual(report['notes'], ['docs/b.md:1 path: docs/gone.md', 'new.md:1 path: docs/gone.md'])

    def test_outside_a_repository_files_must_be_named(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'a.md').write_text('We utilize it.\n')
            bare = subprocess.run(CLI + ['prose'], capture_output=True, text=True, env=self.env, cwd=folder)
            self.assertNotEqual(bare.returncode, 0)
            self.assertNotIn('usage: git', bare.stdout + bare.stderr)
            named = subprocess.run(CLI + ['prose', 'a.md'], capture_output=True, text=True, env=self.env, cwd=folder)
            self.assertIn('vocabulary', named.stdout)

    def test_the_standard_and_the_stack_documents_pass(self):
        done = subprocess.run(CLI + ['prose', '--format', 'json', '--max-chars', '20000', 'WRITING.md', 'README.md',
                                     'RULES.md', 'DELEGATION.md', 'docs', 'skills'], capture_output=True, text=True, cwd=ROOT)
        report = json.loads(done.stdout)
        self.assertEqual(report.get('fix', []), [])
        self.assertEqual(done.returncode, 0)


if __name__ == '__main__':
    unittest.main()
