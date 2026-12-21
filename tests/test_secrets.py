import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'scripts/agentic'
sys.path.insert(0, str(ROOT / 'scripts'))
from agentic_dev import secrets as scanner  # noqa: E402
from agentic_dev.display import redact  # noqa: E402

# Pattern-valid but synthetic. Joined at runtime so this file holds no matching string.
GITLAB = 'glpat-' + 'AbCdEfGhIjKlMnOpQrSt12'
AWS = 'AKIA' + 'QWERTYUIOPASDFGH'
WIF = '5HueCGU8rMjxEXxiPuD5BDku4' + 'MkFqeZyd4dZ1jvhTVqvbTLvyTJ'
SEED = ' '.join(['legal', 'winner', 'thank', 'year', 'wave', 'sausage', 'worth', 'useful',
                 'legal', 'winner', 'thank', 'yellow'])
ETH = '0x' + '52908400098527886E0F7030069857D2E4169EE7'
BTC = '1BvBMSEYstWetqTFn5Au4' + 'm4GFg7xJaNVN2'
PEM = '-----BEGIN OPENSSH ' + 'PRIVATE KEY-----'


def rules(path, line, local=None):
    return {(rule, severity) for rule, severity, _, _ in scanner.scan_line(path, line, local or {})}


class RuleTests(unittest.TestCase):
    def test_blocking_formats(self):
        for line, rule in ((f'T = "{GITLAB}"', 'gitlab-token'), (f'k = {AWS}', 'aws-access-key'),
                           (PEM, 'private-key'), (f'w = "{WIF}"', 'wif-private-key'),
                           ('u = "postgres://svc:S3cr3tPassw0rd@db.internal/app"', 'url-password'),
                           (f'seed = "{SEED}"', 'seed-phrase'),
                           ('password = "Tr0ub4dor&3xyzQ"', 'secret-assignment')):
            with self.subTest(rule=rule):
                self.assertIn((rule, 'block'), rules('app.py', line))

    def test_one_finding_per_value(self):
        self.assertEqual(rules('app.py', f'TOKEN = "{GITLAB}"'), {('gitlab-token', 'block')})

    def test_harmless_lines(self):
        for line in ('api_key = os.environ["API_KEY"]', 'password = get_password()', 'token: str = ""',
                     'password = "${DB_PASSWORD}"', 'secret = "<your-secret-here>"', 'def f(token, password):',
                     'sha = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"',
                     'the quick brown fox jumps over the lazy dog and keeps running far away today',
                     'u = "postgres://svc:${PASSWORD}@db/app"', 'x = "5HueCGU8rMjxEXxiPuD5BDku4MkFqeZyd4dZ1jvhTVqvbTLvyTK"',
                     'install skills@1.11.0 from git@github.com:owner/repo.git', 'mail = "dev@example.com"'):
            with self.subTest(line=line):
                self.assertEqual(rules('app.py', line), set())

    def test_bare_values_count_only_in_configuration(self):
        line = 'DB_PASSWORD=Tr0ub4dor&3xyzQ'
        self.assertIn(('secret-assignment', 'block'), rules('.env.production', line))
        self.assertEqual(rules('notes.py', line), set())

    def test_warnings(self):
        self.assertIn(('secret-assignment', 'warning'), rules('a.py', 'password = "sunshine"'))
        self.assertIn(('hex-private-key', 'warning'), rules('a.py', 'priv_key = "' + 'ab' * 32 + '"'))
        unchecked = 'abandon ability able about above absent absorb abstract absurd abuse access accident'
        self.assertIn(('seed-phrase', 'warning'), rules('a.py', unchecked))

    def test_information(self):
        for line, rule in ((f'owner = "{ETH}"', 'ethereum-address'), (f'pay = "{BTC}"', 'bitcoin-address'),
                           ('author: dev@company.io', 'email-address'), ('path = "/home/alex/project"', 'home-directory'),
                           ('ssh-ed25519 ' + 'AAAA' + 'C3NzaC1lZDI1NTE5' * 3 + ' me', 'ssh-public-key'),
                           ('username = "alex.miller"', 'user-name'), ('host = 192.168.1.20', 'private-address')):
            with self.subTest(rule=rule):
                self.assertIn((rule, 'info'), rules('app.py', line))

    def test_local_value(self):
        found = rules('cfg.py', 'conn = "plainword99"', {'plainword99': 'DB_PASSWORD from .env'})
        self.assertIn(('local-secret-value', 'block'), found)

    def test_values_with_brackets_or_common_words_are_still_reported(self):
        for value in ('Xk9(mQ2[vL7pR', 'aB3todoXy9Zk1Q', 'my-Zk9Qw3Er7Ty', 'testZk9Qw3Er7Ty1'):
            with self.subTest(value=value):
                self.assertIn(('secret-assignment', 'block'), rules('app.py', f'password = "{value}"'))
        self.assertIn(('url-password', 'block'), rules('a.py', 'u = "https://bob:Zk9(Qw3@h.io/x"'))

    def test_names_that_only_mention_a_secret(self):
        for line in ('tokenEndpoint = "/api/v1/auth/token/refresh"', 'tokenizer: sentencepiece-bpe-32k',
                     'password_file: /run/secrets/db_password', 'private_key_path = "keys/service-key.pem"',
                     'apiKeyHeader = "X-Custom-Api-Key"', 'credentials_provider: "aws-container-chain"',
                     'SECRET_ARN=arn:aws:secretsmanager:eu-1:123456789012:secret:app',
                     'password_label = "Enter your password here"', 'key = "' + 'AKIA' + 'IOSFODNN7EXAMPLE"',
                     'max_tokens=40960000', 'x = "sk-learn-pipeline-with-a-long-name-and-more-text"'):
            with self.subTest(line=line):
                self.assertEqual(rules('settings.yaml', line), set())

    def test_information_never_shows_a_credential(self):
        found = list(scanner.scan_line('c.py', f'user: "{GITLAB}"', {}))
        self.assertTrue(found)
        self.assertTrue(all(severity != 'info' for _, severity, _, _ in found), found)
        url = 'U = "https://bob:Zq!hunterXXXX@db.internal.io/x"'
        self.assertNotIn('email-address', {rule for rule, _, _, _ in scanner.scan_line('c.py', url, {})})

    def test_redaction_keeps_code_readable(self):
        self.assertEqual(redact('def f(token: str, n: int):'), 'def f(token: str, n: int):')
        self.assertEqual(redact('password=hidden'), 'password=[redacted]')
        self.assertNotIn('hunter2', redact('DATABASE_URL=postgres://user:hunter2@db/x'))
        self.assertNotIn(GITLAB, redact(f'remote said {GITLAB} is invalid'))
        self.assertNotIn('abc.def', redact('Authorization: Bearer abc.def'))
        self.assertEqual(redact('token = os.environ["T"]'), 'token = os.environ["T"]')
        for same in ('"tokens": 1532', 'max_tokens=4096', 'tokenizer: sentencepiece-bpe-32k',
                     'x = sk-learn-pipeline-with-a-long-name-and-more-text', 'password = get_password()'):
            self.assertEqual(redact(same), same)
        value = 'Zq9' + 'xKf72LmPq8Rt'
        for line in (f'https://{value}@github.com/o/r.git', f'''password = "it's{value}"''', f'password="{value}',
                     f'token = getenv("T", "{value}")', f'secret = b"{value}"', f'token: test{value}',
                     f'login --password {value} now', f'curl -u a:{value} https://x',
                     PEM + f'\n{value}\n-----END OPENSSH ' + 'PRIVATE KEY-----'):
            with self.subTest(line=line):
                self.assertNotIn(value, redact(line))


class CommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'repo'
        self.root.mkdir()
        self.env = dict(os.environ, PATH=os.pathsep.join(
            part for part in os.environ['PATH'].split(os.pathsep) if not Path(part, 'gitleaks').exists()))
        # A real-looking identity, so results never depend on this machine's Git configuration.
        self.identity('Test Person', 'test.person@company.dev')
        self.git('init', '-q', '-b', 'main')
        (self.root / 'app.py').write_text('print("hello")\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'initial')

    def git(self, *args, code=0):
        done = subprocess.run(['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', *args],
                              cwd=self.root, capture_output=True, text=True, env=self.env)
        self.assertEqual(done.returncode, code, done.stderr)
        return done

    def scan(self, *args, code=0):
        done = subprocess.run([CLI, 'secrets', '--format', 'json', '--max-chars', '20000', *args], cwd=self.root,
                              capture_output=True, text=True, env=self.env)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return json.loads(done.stdout)

    def test_clean_repository(self):
        data = self.scan()
        self.assertEqual((data['verdict'], data['exit']), ('clean', 0))
        self.assertIn('gitleaks not installed', data['engines'])

    def identity(self, name, email):
        for role in ('AUTHOR', 'COMMITTER'):
            self.env[f'GIT_{role}_NAME'], self.env[f'GIT_{role}_EMAIL'] = name, email

    def test_a_placeholder_identity_warns_before_a_commit_and_a_push(self):
        (self.root / 'app.py').write_text('print("bye")\n')
        self.git('add', 'app.py')
        self.assertEqual(self.scan('--staged')['verdict'], 'clean')
        self.identity('t', 'a@example.com')
        report = self.scan('--staged')
        self.assertEqual((report['verdict'], report['exit']), ('warnings', 0))
        self.assertIn('next commit placeholder-identity t <a@example.com>', report['warning'][0])
        self.assertEqual(self.scan('--staged', '--fail-on', 'warning', code=1)['exit'], 1)
        # Before a push, every outgoing commit is checked, whoever is configured now.
        self.git('commit', '-qm', 'second')
        self.identity('Test Person', 'test.person@company.dev')
        report = self.scan('--base', 'HEAD~1')
        self.assertIn('placeholder-identity t <a@example.com> (1 commit)', report['warning'][0])
        self.assertEqual(self.scan('--base', 'HEAD')['verdict'], 'clean')
        # A reviewed identity can be allowed like any other finding.
        mark = report['warning'][0].rsplit('allow=', 1)[1]
        (self.root / '.agentic-secrets-allow').write_text(f'{mark}  # a bot account\n')
        self.assertEqual(self.scan('--base', 'HEAD~1')['verdict'], 'clean')

    def test_which_identities_count_as_placeholders(self):
        from agentic_dev.repository import placeholder
        for ident in ('t <a@example.com>', 'Test <test@example.invalid>', 'Dev <dev@localhost>', 'Sam <sam@box.(none)>',
                      'Jo <jo@host.local>', 'Someone <someone>', 'Kim <kim@demo.example>'):
            with self.subTest(ident=ident):
                self.assertTrue(placeholder(ident))
        for ident in ('Sam Rivera <sam@company.dev>', 'Bo <bo@company.dev>', 'CI Bot <ci@example-corp.com>'):
            with self.subTest(ident=ident):
                self.assertFalse(placeholder(ident))

    def test_outstanding_staged_and_untracked(self):
        (self.root / 'app.py').write_text(f'print("hello")\nTOKEN = "{GITLAB}"\n')
        (self.root / 'new.py').write_text(f'key = "{AWS}"\n')
        data = self.scan(code=1)
        self.assertEqual(data['verdict'], 'blocked')
        text = json.dumps(data)
        self.assertIn('app.py:2 gitlab-token', text)
        self.assertIn('new.py:1 aws-access-key', text)
        self.assertNotIn(GITLAB, text)
        self.assertNotIn(AWS, text)
        self.assertEqual(self.scan('--staged')['verdict'], 'clean')
        self.git('add', 'app.py')
        self.assertEqual(self.scan('--staged', code=1)['scanned']['files'], 1)

    def test_secret_removed_in_a_later_commit_is_still_found(self):
        (self.root / 'app.py').write_text(f'T = "{GITLAB}"\n')
        self.git('commit', '-qam', 'add')
        (self.root / 'app.py').write_text('T = load()\n')
        self.git('commit', '-qam', 'remove')
        self.assertEqual(self.scan()['verdict'], 'clean')
        data = self.scan('--base', 'HEAD~2', code=1)
        self.assertIn('2 commits', data['scope'])
        self.assertIn('gitlab-token', data['block'][0])

    def test_key_files_local_values_and_allow_list(self):
        (self.root / '.gitignore').write_text('.env\n')
        (self.root / '.env').write_text('DB_PASSWORD=plain-word-99\nAPP_NAME=service-name\n')
        (self.root / 'cfg.py').write_text('conn = connect("plain-word-99")\nname = "service-name"\n')
        (self.root / 'deploy.pem').write_text('not a key\n')
        data = self.scan(code=1)
        self.assertEqual(len(data['block']), 2, data)
        self.assertIn('value of DB_PASSWORD from .env', data['block'][0])
        self.assertIn('deploy.pem secret-file', data['block'][1])
        marks = [row.rsplit('allow=', 1)[1] for row in data['block']]
        (self.root / '.agentic-secrets-allow').write_text(f'{marks[0]}  # reviewed\npath:*.pem\n')
        data = self.scan()
        self.assertEqual((data['verdict'], data['allowed']),
                         ('clean', ['cfg.py local-secret-value x1', 'deploy.pem secret-file x1']))
        self.assertTrue(any('uncommitted changes' in note for note in data['notes']))

    def test_a_known_format_in_a_test_file_warns_and_does_not_block(self):
        for name in ('tests/test_scan.py', 'src/scan.test.ts', 'pkg/scan_test.go', 'spec/fixtures/sample.txt', 'src/__tests__/scan.js'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'TOKEN = "{GITLAB}"\n')
        data = self.scan()
        self.assertEqual((data['verdict'], data['exit']), ('warnings', 0))
        self.assertNotIn('block', data)
        self.assertEqual(len(data['warning']), 1, data)
        self.assertIn('gitlab-token in a test file', data['warning'][0])
        self.assertIn('tests/test_scan.py:1', data['warning'][0])
        self.assertNotIn(GITLAB, json.dumps(data))
        self.scan('--fail-on', 'warning', code=1)
        # The same value outside the tests still blocks.
        (self.root / 'app.py').write_text(f'TOKEN = "{GITLAB}"\n')
        self.assertIn('app.py:1 gitlab-token', self.scan(code=1)['block'][0])

    def test_a_real_local_value_or_a_key_file_blocks_in_a_test_folder_too(self):
        (self.root / '.gitignore').write_text('.env\n')
        (self.root / '.env').write_text('DB_PASSWORD=plain-word-99\n')
        (self.root / 'tests').mkdir()
        (self.root / 'tests' / 'test_db.py').write_text('conn = connect("plain-word-99")\n')
        (self.root / 'tests' / 'server.pem').write_text('not a key\n')
        data = self.scan(code=1)
        self.assertEqual(len(data['block']), 2, data)
        self.assertIn('tests/test_db.py:1 local-secret-value', ' '.join(data['block']))
        self.assertIn('tests/server.pem secret-file', ' '.join(data['block']))

    def test_names_that_only_look_like_tests_still_block(self):
        for name in ('latest/app.py', 'contest.py', 'testing_notes.md'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'TOKEN = "{GITLAB}"\n')
        self.assertEqual(len(self.scan(code=1)['block'][0].split(', ')), 3)

    def test_inline_allow_and_information(self):
        (self.root / 'app.py').write_text(f'T = "{GITLAB}"  # secrets:allow\nowner = "{ETH}"\n')
        data = self.scan()
        self.assertEqual(data['verdict'], 'clean')
        self.assertIn(ETH, data['info'][0])

    def test_warning_threshold(self):
        (self.root / 'app.py').write_text('password = "sunshine"\n')
        self.assertEqual(self.scan()['verdict'], 'warnings')
        self.scan('--fail-on', 'warning', code=1)

    def test_side_branch_of_a_merge_and_commit_messages(self):
        base = self.git('rev-parse', 'HEAD').stdout.strip()
        self.git('checkout', '-q', '-b', 'side')
        (self.root / 'side.py').write_text(f'T = "{GITLAB}"\n')
        self.git('add', '.')
        self.git('commit', '-qm', 'add')
        (self.root / 'side.py').write_text('T = load()\n')
        self.git('commit', '-qam', 'remove')
        self.git('checkout', '-q', 'main')
        self.git('merge', '-q', '--no-ff', '-m', 'merge side', 'side')
        data = self.scan('--base', base, code=1)
        self.assertIn('side.py:1 gitlab-token', data['block'][0])
        self.git('commit', '-q', '--allow-empty', '-m', f'deploy with {AWS}')
        data = self.scan('--range', 'HEAD~1..HEAD', code=1)
        self.assertIn('(commit message):1 aws-access-key', data['block'][0])

    def test_content_that_tries_to_hide(self):
        cases = {
            'plus.md': f'++ token = "{GITLAB}"\n'.encode(),
            'long.js': ('x' * 30000 + f' "{GITLAB}"\n').encode(),
            'nul.cfg': b'\0\0' + f'key = {AWS}\n'.encode(),
            'wide.txt': f'key = {AWS}\n'.encode('utf-16'),
            'attr.bin': f'T = "{GITLAB}"\n'.encode(),
        }
        (self.root / '.gitattributes').write_text('*.bin -diff\n')
        for name, data in cases.items():
            (self.root / name).write_bytes(data)
        untracked = json.dumps(self.scan(code=1)['block'])
        self.git('add', '.')
        staged = json.dumps(self.scan('--staged', code=1)['block'])
        self.git('-c', 'diff.noprefix=true', 'commit', '-qm', 'add')
        self.git('config', 'diff.noprefix', 'true')
        self.git('config', 'log.showRoot', 'false')
        ranged = json.dumps(self.scan('--base', 'HEAD~1', code=1)['block'])
        for name in cases:
            with self.subTest(name=name):
                for report in (untracked, staged, ranged):
                    self.assertIn(name + ':1', report)
        root = json.dumps(self.scan('--range', 'HEAD', code=1))
        self.assertIn('2 commits', root)

    def test_allow_mechanisms_stay_narrow(self):
        (self.root / 'app.py').write_text(
            f'U = "https://h.io/secrets:allow/{GITLAB}"\nK = "{PEM}"  # secrets:allow\nT = "{AWS}"  # secrets:allow\n')
        (self.root / '.agentic-secrets-allow').write_text('path:*\npath:**/*\n')
        data = self.scan(code=1)
        self.assertEqual(len(data['block']), 2, data)
        self.assertEqual(data['allowed'], ['app.py aws-access-key x1'])
        self.assertTrue(any('matches every file' in note for note in data['notes']))

    def test_harmless_environment_values_do_not_block(self):
        (self.root / '.gitignore').write_text('.env\n')
        (self.root / '.env').write_text('AUTH_URL=http://localhost:8080\nAUTH_PROVIDER=github-oauth\n'
                                        'API_KEY_HEADER=X-Api-Key\nPUBLIC_KEY_PATH=keys/pub.pem\nTOKEN_TTL=15minutes\n'
                                        "API_TOKEN='quoted-Value-771' # prod\nexport DB_PASS = \"spaced-Value-882\"\n")
        (self.root / 'cfg.py').write_text('a = "http://localhost:8080"\nb = "github-oauth"\nc = "X-Api-Key"\n'
                                          'd = "keys/pub.pem"\ne = "15minutes"\n')
        self.assertEqual(self.scan()['verdict'], 'clean')
        (self.root / 'cfg.py').write_text('a = "quoted-Value-771"\nb = "spaced-Value-882"\n')
        self.assertEqual(len(self.scan(code=1)['block']), 2)

    def test_large_untracked_file_is_reported(self):
        (self.root / 'big.txt').write_bytes(b'a' * 2_100_000)
        self.assertIn('big.txt', self.scan()['skipped'][0])

    def test_unsupported_range_option(self):
        self.assertTrue(self.scan('--range', 'HEAD --output=/tmp/x', code=1)['errors'])

    def test_push_guard(self):
        remote = self.root.parent / 'origin.git'
        subprocess.run(['git', 'init', '-q', '--bare', str(remote)], check=True)
        self.git('remote', 'add', 'origin', str(remote))
        self.assertEqual(self.scan('--guard', 'status')['guard'], 'not installed')
        self.assertEqual(self.scan('--guard', 'install')['guard'], 'installed')
        self.assertEqual(self.scan('--guard', 'install')['guard'], 'installed')
        self.git('push', '-q', 'origin', 'main')
        (self.root / 'app.py').write_text(f'T = "{GITLAB}"\n')
        self.git('commit', '-qam', 'add')
        (self.root / 'app.py').write_text('T = load()\n')
        self.git('commit', '-qam', 'remove')
        stopped = self.git('push', 'origin', 'main', code=1)
        self.assertIn('gitlab-token', stopped.stderr)
        self.assertNotIn(GITLAB, stopped.stderr)
        self.git('checkout', '-q', '-b', 'topic')
        self.git('push', 'origin', 'topic', code=1)
        self.git('reset', '-q', '--hard', 'origin/main')
        (self.root / 'app.py').write_text('T = load()\n')
        self.git('commit', '-qam', 'clean')
        self.git('push', '-q', 'origin', 'topic')
        self.assertEqual(self.scan('--guard', 'remove')['guard'], 'not installed')

    def test_guard_scans_commits_another_remote_already_has(self):
        first, second = self.root.parent / 'origin.git', self.root.parent / 'public.git'
        for remote in (first, second):
            subprocess.run(['git', 'init', '-q', '--bare', str(remote)], check=True)
        self.git('remote', 'add', 'origin', str(first))
        self.git('remote', 'add', 'public', str(second))
        (self.root / 'app.py').write_text(f'T = "{GITLAB}"\n')
        self.git('commit', '-qam', 'add')
        self.git('push', '-q', 'origin', 'main')
        self.scan('--guard', 'install')
        self.git('push', 'public', 'main', code=1)
        link = self.root / '.git/hooks/pre-push'
        link.unlink()
        link.symlink_to(self.root / 'missing')
        self.assertTrue(self.scan('--guard', 'install', code=1)['errors'])

    def test_guard_leaves_another_hook_alone(self):
        hook = self.root / '.git/hooks/pre-push'
        hook.parent.mkdir(exist_ok=True)
        hook.write_text('#!/bin/sh\nexit 0\n')
        self.assertTrue(self.scan('--guard', 'install', code=1)['errors'])
        self.assertTrue(self.scan('--guard', 'remove', code=1)['errors'])
        self.assertEqual(hook.read_text(), '#!/bin/sh\nexit 0\n')

    def test_example_environment_files_large_files_and_links_are_not_read(self):
        # Only notes.md is staged. The environment files stay local, where the scan reads their values.
        (self.root / 'notes.md').write_text('connect("plain-word-99")\n')
        self.git('add', 'notes.md')
        (self.root / '.env.example').write_text('DB_PASSWORD=plain-word-99\n')
        self.assertEqual(self.scan('--staged')['verdict'], 'clean')  # An example holds no local secret.
        (self.root / '.gitignore').write_text('.env\n')
        (self.root / '.env').write_text('DB_PASSWORD=plain-word-99\n')
        self.assertIn('value of DB_PASSWORD from .env', self.scan('--staged', code=1)['block'][0])
        (self.root / '.env').unlink()
        (self.root / '.env.example').unlink()
        # A scan of the working tree lists a file over the size limit as skipped and never follows a link.
        from agentic_dev.secrets import MAX_FILE
        with open(self.root / 'big.bin', 'wb') as big:
            big.truncate(MAX_FILE + 1)
        (self.root / 'outside.txt').write_text('DB_PASSWORD=plain-word-99\n')
        (self.root / 'link.txt').symlink_to(self.root / 'outside.txt')
        (self.root / '.gitignore').write_text('.env\noutside.txt\n')
        report = self.scan()
        self.assertIn('big.bin: larger than', json.dumps(report))
        self.assertNotIn('link.txt:', json.dumps(report))


@unittest.skipUnless(os.environ.get('AGENTIC_TEST_GITLEAKS'), 'set AGENTIC_TEST_GITLEAKS to a folder holding gitleaks')
class GitleaksTests(CommandTests):
    def setUp(self):
        super().setUp()
        self.env['PATH'] = os.environ['AGENTIC_TEST_GITLEAKS'] + os.pathsep + self.env['PATH']

    def test_clean_repository(self):
        self.assertTrue(self.scan()['engines'].endswith('gitleaks'))

    def test_external_finding_maps_to_file_and_line(self):
        (self.root / 'app.py').write_text('print("hello")\nprint("more")\nvalue = "' + 'ab12' * 16 + '"  # hex key\n'
                                          'api_secret_key = "' + 'Zx9Qw3Er7Ty1' * 3 + '"\n')
        data = self.scan(code=1)
        self.assertTrue(any('app.py:4' in row for row in data['block']), data)


if __name__ == '__main__':
    unittest.main()
