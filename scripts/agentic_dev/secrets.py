"""Find credentials in content that is about to leave the machine. Values are never printed."""
import fnmatch
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess

from .repository import git, identity, placeholder, project

B58 = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
BLOCK, WARNING, INFO = 'block', 'warning', 'info'
MAX_LINE = 20000
MAX_FILE = 2_000_000
ALLOW_FILE = '.agentic-secrets-allow'
# Honored only as a trailing comment, so the words inside a URL or a string allow nothing.
INLINE_ALLOW = re.compile(r'(?:#|//|--|/\*|<!--|;)\s*(?:secrets|gitleaks):allow\b[^\n]{0,40}$')
NEVER_INLINE = ('private-key', 'seed-phrase', 'wif-private-key', 'extended-private-key', 'local-secret-value')
ZERO = '0' * 40


def entropy(text):
    counts = {char: text.count(char) for char in set(text)}
    return -sum(n / len(text) * math.log2(n / len(text)) for n in counts.values()) if text else 0.0


def classes(text):
    return sum(bool(re.search(pattern, text)) for pattern in ('[a-z]', '[A-Z]', '[0-9]', '[^A-Za-z0-9]'))


def base58check(text):
    number = 0
    for char in text:
        if char not in B58:
            return None
        number = number * 58 + B58.index(char)
    raw = number.to_bytes((number.bit_length() + 7) // 8, 'big')
    raw = b'\0' * (len(text) - len(text.lstrip('1'))) + raw
    if len(raw) < 5 or hashlib.sha256(hashlib.sha256(raw[:-4]).digest()).digest()[:4] != raw[-4:]:
        return None
    return raw[:-4]


def wif(value):
    raw = base58check(value)
    return raw is not None and raw[0] in (0x80, 0xef) and len(raw) in (33, 34)


def bitcoin_address(value):
    raw = base58check(value)
    return raw is not None and len(raw) == 21


_WORDS = None


def words():
    global _WORDS
    if _WORDS is None:
        listed = Path(__file__).with_name('bip39_english.txt').read_text().split()
        _WORDS = {word: index for index, word in enumerate(listed)}
    return _WORDS


def mnemonic_valid(phrase):
    index = words()
    bits = ''.join(format(index[word], '011b') for word in phrase)
    size = len(bits) * 32 // 33
    data = int(bits[:size], 2).to_bytes(size // 8, 'big')
    check = format(hashlib.sha256(data).digest()[0], '08b')[:len(bits) - size]
    return bits[size:] == check


def mnemonics(line):
    """Yield (severity, phrase) for runs of twelve or more seed words."""
    index, run = words(), []
    tokens = re.findall(r'[A-Za-z]+|[^A-Za-z\s,]+', line) + ['|']
    for token in tokens:
        if token.lower() in index and (token.islower() or token.isupper()):
            run.append(token.lower())
            continue
        if len(run) >= 12:
            for size in (24, 21, 18, 15, 12):
                valid = [run[start:start + size] for start in range(len(run) - size + 1)
                         if mnemonic_valid(run[start:start + size])]
                if valid:
                    yield BLOCK, ' '.join(valid[0])
                    break
            else:
                if len(set(run)) >= 10:
                    yield WARNING, ' '.join(run)
        run = []


# A value that stands for a secret instead of being one. Anchored, so a real password that merely
# contains a bracket or the word "todo" is still reported.
PLACEHOLDER = re.compile(r"""(?ix)
    ^\$\{?[\w.:-]+\}?$|\$\{|\$\(|\{\{|^<[^<>]*>$|^\{[^{}]*\}$|^%\(?\w+\)?s?%?$|^\*+$|^x+$|^\.+$|^-+$|^\d+$
    |example|changeme|change[-_]me|placeholder|redacted
    |^(?:dummy|todo|null|none|nil|true|false|password|secret|token|string)$|^your[-_ ]
""")
# A bare value that is code referring to a secret, such as a call or an attribute.
REFERENCE = re.compile(r"""(?ix)
    [()\[\]]|^(?:env|os|self|this|config|settings|args|opts?|secrets?|vars?|process|ctx|context|req|request)[.:\[]
    |environ|getenv|^[a-z_][\w]*\.[a-z_][\w.]*$
""")
# A value that points at a secret or describes one.
POINTER = re.compile(r'(?i)^(?:[~.]?/|[a-z]:\\|https?://[^:@\s]*$|arn:|file:|vault:|op://|aws-?kms:|projects/)')
ASSIGNMENT = re.compile(r"""(?ix)
    (?P<key>(?<![\w.-])[\w.-]{0,40}?(?:passw(?:or)?d|passphrase|pwd|secret|token|api[_-]?key|private[_-]?key|access[_-]?key
        |auth[_-]?key|signing[_-]?key|encryption[_-]?key|credential)[\w.-]{0,40})
    ["']?\s*(?::=|=>|[:=])\s*
    (?:"(?P<double>[^"\n]{8,})"|'(?P<single>[^'\n]{8,})'|(?P<bare>[^\s"',;]{8,}))
""")
# Names that mention a secret and hold something else.
DESCRIPTIVE = re.compile(r"""(?ix)
    tokeni[sz]|(?:file|path|dir|folder|url|uri|endpoint|header|name|id|arn|provider|type|ttl|expiry|expires?(?:_?(?:in|at))?
    |timeout|length|size|count|field|label|title|prefix|suffix|regex|pattern|env|var|policy|hint|prompt|placeholder|limit
    |max|min|version|algorithm|algo|scheme|format|location|ref|reference|param|parameter|required|enabled|rotation)s?$
""")
CONFIG = re.compile(r'(?i)(^|/)(\.env[^/]*|[^/]*\.(env|ya?ml|toml|ini|cfg|conf|properties|json|tfvars|sh|envrc))$')
NOISY = re.compile(r'(?i)(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|[^/]*\.lock|go\.sum|[^/]*\.min\.(js|css)|[^/]*\.map|[^/]*\.svg)$')
KEY_FILE = re.compile(r'''(?ix)(^|/)(
    \.env(\.(?!example|sample|template|dist|defaults)[^/]+)?|id_(rsa|dsa|ecdsa|ed25519)|[^/]*\.(pem|key|p12|pfx|jks|keystore|kdbx|ppk)
    |wallet\.dat|\.npmrc|\.pypirc|\.netrc|\.htpasswd|credentials(\.json)?|secrets?\.(ya?ml|json|toml)|[^/]*keystore[^/]*\.json
)$''')
EXAMPLE_DOMAIN = re.compile(r'(?i)@(example\.(com|org|net)|[\w.-]*\.(invalid|test|example|local)|users\.noreply\.github\.com|noreply\.[\w.-]+)$')

# (rule, severity, pattern, group, validator). Patterns are specific enough to stand without context.
RULES = [
    ('private-key', BLOCK, r'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----', 0, None),
    ('aws-access-key', BLOCK, r'\b(?:AKIA|ASIA|AGPA|AIDA|AROA)[0-9A-Z]{16}\b', 0, None),
    ('github-token', BLOCK, r'\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})', 0, None),
    ('gitlab-token', BLOCK, r'\bgl(?:pat|dt|rt|cbt|ptt|ft|soat)-[A-Za-z0-9_-]{20,}', 0, None),
    ('slack-token', BLOCK, r'\bxox[abeoprs]-[A-Za-z0-9-]{10,}', 0, None),
    ('slack-webhook', BLOCK, r'https://hooks\.slack\.com/services/[A-Za-z0-9/+_-]{20,}', 0, None),
    ('stripe-key', BLOCK, r'\b[sr]k_(?:live|test)_[A-Za-z0-9]{20,}', 0, None),
    ('anthropic-key', BLOCK, r'\bsk-ant-[A-Za-z0-9_-]{20,}', 0, None),
    ('openai-key', BLOCK, r'\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}', 0,
     lambda value: bool(re.search('[0-9]', value) and re.search('[A-Z]', value))),
    ('google-api-key', BLOCK, r'\bAIza[0-9A-Za-z_-]{35}\b', 0, None),
    ('npm-token', BLOCK, r'\bnpm_[A-Za-z0-9]{36}\b', 0, None),
    ('pypi-token', BLOCK, r'\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{50,}', 0, None),
    ('sendgrid-key', BLOCK, r'\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b', 0, None),
    ('telegram-bot-token', BLOCK, r'\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b', 0, None),
    ('discord-webhook', BLOCK, r'https://discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]{30,}', 0, None),
    ('url-password', BLOCK, r'\b[a-z][a-z0-9+.-]*://[^/\s:@]*:([^@\s/]{3,})@[\w.-]', 1,
     None),
    ('extended-private-key', BLOCK, r'\b[xyzvtu]prv[1-9A-HJ-NP-Za-km-z]{100,112}\b', 0, None),
    ('wif-private-key', BLOCK, r'(?<![1-9A-HJ-NP-Za-km-z])[5KLc9][1-9A-HJ-NP-Za-km-z]{50,51}(?![1-9A-HJ-NP-Za-km-z])', 0, wif),
    ('jwt', WARNING, r'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}', 0, None),
    ('hex-private-key', WARNING,
     r'(?i)(?:priv|secret|seed|signing|mnemonic)[\w.-]{0,40}["\']?\s*(?::=|=>|[:=])\s*["\']?((?:0x)?[0-9a-f]{64})\b', 1, None),
    ('public-key', INFO, r'-----BEGIN (?:[A-Z0-9]+ )*(?:PUBLIC KEY|CERTIFICATE)(?: BLOCK)?-----', 0, None),
    ('ssh-public-key', INFO, r'\b(?:ssh-(?:rsa|ed25519|dss)|ecdsa-sha2-nistp\d+) AAAA[A-Za-z0-9+/]{40,}', 0, None),
    ('extended-public-key', INFO, r'\b[xyzvtu]pub[1-9A-HJ-NP-Za-km-z]{100,112}\b', 0, None),
    ('ethereum-address', INFO, r'(?<![0-9a-fA-Fx])0x[0-9a-fA-F]{40}(?![0-9a-fA-F])', 0,
     lambda value: len(set(value[2:].lower())) > 4),
    ('bitcoin-address', INFO, r'\bbc1[02-9ac-hj-np-z]{11,71}\b', 0, None),
    ('bitcoin-address', INFO, r'(?<![1-9A-HJ-NP-Za-km-z])[13][1-9A-HJ-NP-Za-km-z]{25,34}(?![1-9A-HJ-NP-Za-km-z])', 0,
     bitcoin_address),
    ('email-address', INFO, r'(?<![\w/:.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){0,6}\.[A-Za-z]{2,24}\b(?![:/])', 0,
     lambda value: not EXAMPLE_DOMAIN.search(value) and not value.startswith('git@')),
    ('home-directory', INFO, r'(?:/home/|/Users/|[A-Z]:\\Users\\)([A-Za-z][\w.-]{1,31})(?=[/\\])', 1,
     lambda value: value.lower() not in ('user', 'username', 'me', 'you', 'name', 'shared', 'public', 'runner')),
    ('user-name', INFO, r'(?i)\b(?:user(?:name)?|login)["\']?\s*[:=]\s*["\']([\w.@-]{3,40})["\']', 1, None),
    ('private-address', INFO, r'\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b', 0, None),
]
RULES = [(rule, severity, re.compile(pattern), group, check) for rule, severity, pattern, group, check in RULES]
# Severity alone decides masking: anything that is not information stays hidden.
SPECIFIC = [row for row in RULES if row[1] != INFO]


def fingerprint(rule, value):
    return hashlib.sha256(f'{rule}:{value}'.encode()).hexdigest()[:16]


def assignment(path, line):
    for found in ASSIGNMENT.finditer(line):
        key, bare = found.group('key'), found.group('bare')
        value = found.group('double') or found.group('single') or bare
        if DESCRIPTIVE.search(key) or PLACEHOLDER.search(value) or POINTER.search(value):
            continue
        if value.lower() == key.lower() or (' ' in value and 'passphrase' not in key.lower()):
            continue
        if bare and (not CONFIG.search(path) or REFERENCE.search(value)):
            continue
        strong = len(value) >= 12 and entropy(value) >= 3.0 and classes(value) >= 2
        yield ('secret-assignment', BLOCK if strong else WARNING, value, key)


def looks_secret(value):
    """True when a value reported as information could itself be a credential."""
    if any(pattern.search(value) for _, _, pattern, _, _ in SPECIFIC):
        return True
    return len(value) >= 20 and entropy(value) >= 3.5 and classes(value) >= 3


FREE_FORM = ('user-name', 'email-address', 'home-directory')
# Tests hold key-shaped samples on purpose. A known format there needs a look and does not block.
# A value from a local environment file and a key file are real wherever they lie.
TEST_PATH = re.compile(r'''(?ix)(^|/)(
    (tests?|__tests__|specs?|testdata|fixtures|__fixtures__|__snapshots__)/
    | test_[^/]*\.py$ | conftest\.py$ | [^/]*_test\.[a-z0-9]+$ | [^/]*\.(test|spec)\.[a-z0-9]+$
)''')
REAL_ANYWHERE = ('local-secret-value', 'secret-file')
USERINFO = re.compile(r'://[^/\s@]*@')


def scan_line(path, line, local):
    """Yield (rule, severity, value, note) for one added line."""
    line = line.replace('\0', '')
    noisy = bool(NOISY.search(path))
    plain = USERINFO.sub('://', line)
    seen = []
    for rule, severity, pattern, group, check in RULES:
        if noisy and severity == INFO:
            continue
        for found in pattern.finditer(plain if severity == INFO else line):
            value = found.group(group)
            if PLACEHOLDER.search(value) and rule not in ('private-key', 'public-key'):
                continue
            if check is None or check(value):
                if severity != INFO:
                    seen.append(value)
                elif rule in FREE_FORM and looks_secret(value):
                    # A token stored under a harmless name must not be printed as information.
                    severity = WARNING
                    rule += '-looks-secret'
                yield rule, severity, value, ''
    short = line[:MAX_LINE]
    if not noisy:
        for row in assignment(path, short):
            if not any(row[2] in value or value in row[2] for value in seen):
                yield row
        for severity, phrase in mnemonics(short):
            yield 'seed-phrase', severity, phrase, ''
    for value, source in local.items():
        if value in line:
            yield 'local-secret-value', BLOCK, value, f'value of {source}'


def local_values(root):
    """Secret-looking values in ignored or untracked environment files of this checkout."""
    listed = git(root, 'ls-files', '--others', '-z', optional=True) or ''
    found = {}
    for name in listed.split('\0'):
        base = os.path.basename(name)
        if not (base == '.env' or base.startswith('.env.') or base.endswith('.env')):
            continue
        if re.search(r'(?i)example|sample|template|dist$|defaults', base):
            continue
        path = Path(root, name)
        try:
            if path.stat().st_size > 200_000:
                continue
            text = path.read_text(errors='replace')
        except OSError:
            continue
        for row in text.splitlines():
            match = re.match(r"""\s*(?:export\s+)?([A-Za-z_][\w.]*)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s#]*))""", row)
            if not match:
                continue
            value = next((group for group in match.groups()[1:] if group is not None), '')
            if len(value) < 8 or PLACEHOLDER.search(value) or POINTER.search(value) or '://localhost' in value:
                continue
            named = re.search(r'(?i)pass|pwd|secret|token|key|credential|auth', match.group(1))
            digit = bool(re.search('[0-9]', value))
            if DESCRIPTIVE.search(match.group(1)):
                continue
            if (named and digit and classes(value) >= 3) or (len(value) >= 16 and entropy(value) >= 3.5
                                                             and classes(value) >= 3):
                found.setdefault(value, f'{match.group(1)} from {name}')
    return found


MARK = '\0\1'
MESSAGE = '(commit message)'


def added_lines(patch):
    """Yield (commit, path, line number, text) for every added line and commit message line of a patch."""
    commit = path = None
    number, hunk, message = 0, False, False
    for row in patch.split('\n'):
        if row.startswith(MARK + 'commit '):
            commit, path, hunk, message, number = row[9:16], None, False, True, 0
        elif row.startswith(MARK + 'end'):
            message = False
        elif message:
            number += 1
            yield commit, MESSAGE, number, row
        elif row.startswith('diff --git '):
            rest = row[11:]
            half = (len(rest) - 1) // 2
            path, hunk = rest[half + 1:][2:], False
            yield commit, path, 0, None
        elif row.startswith('@@ ') and path:
            match = re.match(r'@@ -\S+ \+(\d+)', row)
            number, hunk = (int(match.group(1)) if match else 0), True
        elif hunk and row.startswith('+'):
            # Inside a hunk every leading plus is content, including a line that itself starts with "++".
            yield commit, path, number, row[1:]
            number += 1


def file_lines(root, names, skipped):
    for name in names:
        path = Path(root, name)
        yield None, name, 0, None
        try:
            if path.is_symlink() or not path.is_file():
                continue
            if path.stat().st_size > MAX_FILE:
                skipped.append(f'{name}: larger than {MAX_FILE // 1_000_000} MB, not scanned')
                continue
            data = path.read_bytes()
        except OSError as error:
            skipped.append(f'{name}: {error.strerror or error}')
            continue
        # Text stored with NUL bytes, such as UTF-16, still has to be read.
        for number, text in enumerate(data.replace(b'\0', b'').decode(errors='replace').split('\n'), 1):
            yield None, name, number, text


# Fixed prefixes and --text keep the patch readable whatever the user's Git configuration or attributes say.
PATCH = ('-U0', '--no-color', '--no-ext-diff', '--no-renames', '--no-textconv', '--text', '--src-prefix=a/',
         '--dst-prefix=b/')
DIFF = ('-c', 'core.quotePath=false', 'diff', *PATCH)


REVISION_OPTION = re.compile(r'--not|--all|--branches|--remotes(?:=[\w./-]+)?')


def outgoing(root, args):
    """The revision arguments of a --range or --base scan, or None for a scan of the working tree."""
    if args.range:
        revisions = args.range.split()
        for token in revisions:
            if token.startswith('-') and not REVISION_OPTION.fullmatch(token):
                raise ValueError(f'Unsupported revision option {token}')
        return revisions
    if args.base:
        return [git(root, 'rev-parse', '--verify', '--end-of-options', args.base + '^{commit}') + '..HEAD']
    return None


def identities(root, args):
    """[(place, identity)] for each placeholder name and address that a commit in this scope records or would record."""
    if args.all:
        return []  # Tracked files say nothing about who commits next.
    revisions = None if args.staged else outgoing(root, args)
    if not revisions:
        found = identity(root)
        return [('next commit', found)] if found and placeholder(found) else []
    log = git(root, 'log', '--format=%an <%ae>%x00%cn <%ce>', *revisions, '--', optional=True) or ''
    counts = {}
    for row in log.splitlines():
        for ident in dict.fromkeys(row.split('\0')):
            if placeholder(ident):
                counts[ident] = counts.get(ident, 0) + 1
    return [(f"({count} commit{'s' if count > 1 else ''})", ident) for ident, count in counts.items()]


def collect(root, args, skipped):
    """Return (scope label, iterator of added lines)."""
    def names(*command):
        return [name for name in (git(root, *command) or '').split('\0') if name]

    if args.all:
        return 'all tracked files', file_lines(root, names('ls-files', '-z'), skipped)
    if args.staged:
        return 'staged', added_lines(git(root, *DIFF, '--cached'))
    revisions = None
    revisions = outgoing(root, args)
    if revisions:
        # Every commit that would be sent, side branches of merges included, plus what each merge itself changed.
        log = git(root, '-c', 'core.quotePath=false', '-c', 'log.showRoot=true', 'log', '-p', '--root',
                  '--diff-merges=first-parent', *PATCH, '--format=%x00%x01commit %H%n%B%n%x00%x01end', *revisions, '--')
        count = log.count(MARK + 'commit ')
        return f"{args.range or args.base + '..HEAD'} ({count} commits)", added_lines(log)
    head = git(root, 'rev-parse', '--verify', '-q', 'HEAD', optional=True)

    def working():
        # Before the first commit, compare the working files with the empty tree so unstaged edits count too.
        yield from added_lines(git(root, *DIFF, head and 'HEAD' or git(root, 'hash-object', '-t', 'tree', os.devnull)))
        yield from file_lines(root, names('ls-files', '--others', '--exclude-standard', '-z'), skipped)
    return 'outstanding changes', working()


def allowed(root):
    """Return (fingerprints, path patterns, notes). A pattern that matches everything is refused."""
    prints, globs, notes = set(), [], []
    path = Path(root, ALLOW_FILE)
    if path.is_file():
        for row in path.read_text(errors='replace').splitlines():
            entry = row.split('#', 1)[0].strip()
            if entry.startswith('path:'):
                glob = entry[5:].strip()
                if not glob.strip('*/.? '):
                    notes.append(f'{ALLOW_FILE}: ignored the pattern "{glob}" because it matches every file')
                else:
                    globs.append(glob)
            elif entry:
                prints.add(entry)
        if git(root, 'status', '--porcelain', '--', ALLOW_FILE, optional=True):
            notes.append(f'{ALLOW_FILE} has uncommitted changes. Review what it allows.')
    return prints, globs, notes


def external(root, records):
    """Run gitleaks over the same lines when it is installed. Returns (label, findings)."""
    tool = shutil.which('gitleaks')
    if not tool:
        return 'gitleaks not installed', []
    if not records:
        return 'gitleaks', []
    stream = '\n'.join(text.replace('\0', '') for _, _, _, text in records) + '\n'
    try:
        done = subprocess.run([tool, 'stdin', '--no-banner', '--report-format', 'json', '--report-path', '-',
                               '--exit-code', '0', '--log-level', 'error', '--timeout', '120'],
                              input=stream.encode(), capture_output=True, cwd=root, timeout=150)
        rows = json.loads(done.stdout or b'[]') if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        rows = None
    if rows is None:
        return 'gitleaks found but not usable', []
    found = []
    for row in rows:
        index = int(row.get('StartLine', 0)) - 1
        if 0 <= index < len(records) and row.get('Secret'):
            commit, path, number, _ = records[index]
            found.append((commit, path, number, 'gitleaks:' + str(row.get('RuleID', 'secret')), BLOCK,
                          str(row['Secret']), '', index))
    return 'gitleaks', found


def secrets(args):
    root = project()
    if getattr(args, 'guard', None):
        return guard(root, args.guard)
    skipped = []
    scope, lines = collect(root, args, skipped)
    local = local_values(root)
    prints, globs, notes = allowed(root)
    records, raw, files, inline = [], [], set(), set()
    for commit, path, number, text in lines:
        if text is None:
            files.add(path)
            if path == ALLOW_FILE and not args.all:
                notes.append(f'{ALLOW_FILE} changes in this scope. Review what it allows.')
            if KEY_FILE.search(path):
                raw.append((commit, path, 0, 'secret-file', BLOCK if os.path.basename(path).startswith('.env')
                            or re.search(r'(?i)\.(pem|key|p12|pfx|ppk|kdbx)$|id_(rsa|dsa|ecdsa|ed25519)$|wallet\.dat$', path)
                            else WARNING, path, 'file name'))
            continue
        if INLINE_ALLOW.search(text):
            inline.add(len(records))
        for rule, severity, value, note in scan_line(path, text, local):
            raw.append((commit, path, number, rule, severity, value, note, len(records)))
        records.append((commit, path, number, text))
    engine, extra = external(root, records) if not args.builtin_only else ('gitleaks skipped', [])
    covered = {(path, number) for _, path, number, _, severity, *_ in raw if severity == BLOCK}
    raw += [row for row in extra if (row[1], row[2]) not in covered]

    groups, suppressed = {}, {}
    for commit, path, number, rule, severity, value, note, *index in raw:
        mark = fingerprint(rule, value)
        by_comment = bool(index) and index[0] in inline and rule not in NEVER_INLINE
        if mark in prints or by_comment or any(fnmatch.fnmatch(path, glob) for glob in globs):
            if severity != INFO:
                suppressed[(path, rule)] = suppressed.get((path, rule), 0) + 1
            continue
        if severity == BLOCK and rule not in REAL_ANYWHERE and TEST_PATH.search(path):
            severity, rule = WARNING, rule + ' in a test file'
        place = f"{commit + ' ' if commit else ''}{path}" + (f':{number}' if number else '')
        entry = groups.setdefault((severity, rule, mark), dict(places=[], value=value, note=note))
        if place not in entry['places']:
            entry['places'].append(place)
    report = {BLOCK: [], WARNING: [], INFO: []}
    for (severity, rule, mark), entry in groups.items():
        places = entry['places']
        where = ', '.join(places[:6]) + (f' (+{len(places) - 6} more)' if len(places) > 6 else '')
        shown = entry['value'] if severity == INFO else f"{len(entry['value'])} characters"
        detail = f" {entry['note']}" if entry['note'] and entry['note'] != 'file name' else ''
        if entry['note'] == 'file name':
            report[severity].append(f'{where} {rule} allow={mark}')
        else:
            report[severity].append(f'{where} {rule}{detail} [{shown}] allow={mark}')
    for place, ident in identities(root, args):
        # A commit records its author and committer for good. A placeholder there is no secret, so it is shown.
        mark = fingerprint('placeholder-identity', ident)
        if mark in prints:
            suppressed[('(identity)', 'placeholder-identity')] = 1
            continue
        where = f'placeholder-identity {ident} {place}' if place.startswith('(') else f'{place} placeholder-identity {ident}'
        report[WARNING].append(f'{where}: set user.name and user.email before it is recorded allow={mark}')
    verdict = 'blocked' if report[BLOCK] else 'warnings' if report[WARNING] else 'clean'
    fail = bool(report[BLOCK]) or (args.fail_on == WARNING and bool(report[WARNING]))
    data = dict(verdict=verdict, scope=scope, scanned=dict(files=len(files), lines=len(records)),
                engines='built-in rules' + (f', {engine}' if engine else ''))
    if suppressed:
        data['allowed'] = [f'{path} {rule} x{count}' for (path, rule), count in sorted(suppressed.items())]
    if notes:
        data['notes'] = sorted(set(notes))
    if skipped:
        data['skipped'] = skipped
    for severity in (BLOCK, WARNING, INFO):
        if report[severity]:
            data[severity] = report[severity]
    if fail:
        data['next'] = ('Remove the value from every listed commit before it leaves this machine and rotate it if it '
                        f'was ever shared. Add a false positive to {ALLOW_FILE} by its allow value only after the user confirmed it.')
    data['exit'] = 1 if fail else 0
    return data


HOOK_MARK = '# agentic-dev push guard'
HOOK = '''#!/bin/sh
{mark}
# Scans the commits of each pushed ref and stops the push when a credential is found.
agentic='{fallback}'
[ -x "$agentic" ] || agentic=$(command -v agentic 2>/dev/null || true)
remote=$1
case "$remote" in *[!A-Za-z0-9._/-]*|"") known="" ;; *) known="--not --remotes=$remote" ;; esac
if [ ! -x "$agentic" ]; then
  echo "Push guard: agentic was not found, so the push was not scanned. Reinstall it or remove this hook." >&2
  exit 1
fi
status=0
while read -r local_ref local_sha remote_ref remote_sha; do
  [ "$local_sha" = {zero} ] && continue
  if [ "$remote_sha" = {zero} ]; then range="$local_sha $known"; else range="$remote_sha..$local_sha"; fi
  "$agentic" secrets --range "$range" --max-chars 6000 >&2 || status=1
done
[ "$status" = 0 ] || echo "Push stopped by the agentic-dev push guard." >&2
exit $status
'''


def guard(root, action):
    hooks = Path(root, git(root, 'rev-parse', '--git-path', 'hooks'))
    hook = hooks / 'pre-push'
    shared = bool(git(root, 'config', '--get', 'core.hooksPath', optional=True))
    if hook.is_symlink():
        raise ValueError(f'{hook} is a symbolic link. Leaving it in place.')
    ours = hook.is_file() and HOOK_MARK in hook.read_text(errors='replace')
    if action == 'status':
        return dict(guard='installed' if ours else 'another pre-push hook exists' if hook.exists() else 'not installed',
                    hook=str(hook))
    if action == 'remove':
        if hook.exists() and not ours:
            raise ValueError(f'{hook} is not the agentic-dev push guard. Leaving it in place.')
        if ours:
            hook.unlink()
        return dict(guard='not installed', hook=str(hook))
    if hook.exists() and not ours:
        raise ValueError(f'{hook} already exists. Call `agentic secrets --range "<range>"` from it instead.')
    hooks.mkdir(parents=True, exist_ok=True)
    fallback = str(Path(__file__).resolve().parents[1] / 'agentic')
    hook.write_text(HOOK.format(mark=HOOK_MARK, fallback=fallback.replace("'", "'\\''"), zero=ZERO))
    hook.chmod(0o755)
    return dict(guard='installed', hook=str(hook),
                scope='every repository that uses this shared hooks folder.' if shared
                else 'this clone only. Git never copies hooks to other clones.')
