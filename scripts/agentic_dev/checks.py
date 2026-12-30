"""Run an explicit command once and summarize its private raw log."""
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import time

from .display import redact


FAILURE = re.compile(r'\b(FAIL(?:ED|URE|URES)?|ERROR|AssertionError|Traceback|Exception)\b', re.I)
SUMMARY = re.compile(r'^(Ran \d+ tests? in |OK\b|FAILED \()|\b\d+ (passed|failed|skipped|errors?)\b|no tests ran', re.I)
ZERO = re.compile(r'^(Ran 0 tests? in |no tests ran\b)', re.I)


def summarize(log, code):
    failures = []
    summaries = deque(maxlen=4)
    tail = deque(maxlen=4)
    count = 0
    clipped = False
    zero = False
    with log.open('rb') as stream:
        while chunk := stream.readline(65536):
            # Do not expose a continuation that might begin inside a secret.
            if len(chunk) == 65536 and not chunk.endswith(b'\n'):
                clipped = True
                while chunk and not chunk.endswith(b'\n'):
                    chunk = stream.readline(65536)
                continue
            line = chunk.decode(errors='replace').strip()
            if not line:
                continue
            line = re.sub(r'\x1b\[[0-9;]*m', '', line)
            line = redact(line)
            count += 1
            clipped |= len(line) > 240
            item = (count, line[:240])
            if FAILURE.search(line) and len(failures) < 4:
                failures.append(item)
            if SUMMARY.search(line):
                summaries.append(item)
                zero |= bool(ZERO.search(line))
            tail.append(item)
    selected = dict([*failures, *summaries, *tail])
    return dict(exit=code, log=str(log), tests='zero' if zero else 'summary' if summaries else 'unknown',
                omitted=clipped or count > len(selected), output=list(selected.values()))


KEPT = 20


def fingerprint(root):
    """(revision, digest of every outstanding change) of a checkout, or None outside a repository."""
    def out(*words):
        done = subprocess.run(['git', '-C', str(root), *words], capture_output=True)
        return done.stdout if done.returncode == 0 else None
    top = out('rev-parse', '--show-toplevel')
    if not top:
        return None
    root = os.fsdecode(top.removesuffix(b'\n'))
    head, status = out('rev-parse', 'HEAD'), out('status', '--porcelain', '-z')
    if head is None or status is None:
        return None
    diff = out('diff', '--binary', '--no-ext-diff', 'HEAD')
    index = out('diff', '--cached', '--binary', '--no-ext-diff', 'HEAD')
    untracked = out('ls-files', '--others', '--exclude-standard', '-z')
    if diff is None or index is None or untracked is None:
        return None
    digest = hashlib.sha256(status + b'\0' + diff)
    if index:
        digest.update(b'index\0' + index)
    for name in untracked.split(b'\0'):
        if not name:
            continue
        path = Path(os.fsdecode(root), os.fsdecode(name))
        digest.update(name + b'\0')
        if path.is_symlink():
            digest.update(b'link\0' + os.fsencode(os.readlink(path)))
        elif path.is_file():
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(65536), b''):
                    digest.update(chunk)
    return head.decode().strip(), digest.hexdigest()


def store(root):
    done = subprocess.run(['git', '-C', str(root), 'rev-parse', '--absolute-git-dir'], capture_output=True, text=True)
    return Path(done.stdout.strip(), 'agentic', 'checks.json') if done.returncode == 0 and done.stdout.strip() else None


def recorded(root):
    """Check results stored for this clone, newest last. Each says which revision and files it ran on."""
    path = store(root)
    try:
        rows = json.loads(path.read_text()) if path and path.is_file() and not path.is_symlink() else []
    except (OSError, ValueError):
        return []
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def record(argv, code, before, *, zero_tests=False):
    """Remember the result with the state it ran on, so a later report can tell a current result from a stale one."""
    try:
        after = fingerprint('.')
        path = store('.')
        if not path or not after or path.is_symlink() or path.parent.is_symlink():
            return None
        rows = recorded('.') + [dict(command=redact(' '.join(shlex.quote(word) for word in argv))[:200], exit=code,
                                     head=after[0], state=after[1], when=int(time.time()),
                                     # A check that changes tracked files has judged a state that no longer exists.
                                     changed=before != after)]
        if zero_tests:
            rows[-1]['zero_tests'] = True
        path.parent.mkdir(exist_ok=True)
        handle, name = tempfile.mkstemp(dir=path.parent, prefix='.checks-')
        with os.fdopen(handle, 'w') as out:
            json.dump(rows[-KEPT:], out)
        os.replace(name, path)
        return after[0][:7]
    except (OSError, ValueError):
        return None


def checks(args):
    if len(args.argv) < 2 or args.argv[0] != '--':
        raise ValueError('Use checks -- COMMAND [ARG ...]')
    before = fingerprint('.')
    result = execute(args.argv[1:])
    if test_evidence(result['log']) == 'zero':
        result['tests'] = 'zero'
    at = record(args.argv[1:], result['exit'], before, zero_tests=result['tests'] == 'zero')
    if at:
        result['recorded'] = f'for revision {at}, read by agentic handoff'
    return result


def execute(words):
    folder = Path(tempfile.mkdtemp(prefix='agentic-', dir='/tmp'))
    log = folder / 'output.log'
    with os.fdopen(os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as stream:
        try:
            code = subprocess.run(words, stdout=stream, stderr=subprocess.STDOUT).returncode
        except OSError as exc:
            stream.write(f'ERROR: {exc.strerror}\n'.encode())
            code = 127 if isinstance(exc, FileNotFoundError) else 126
    code = code if code >= 0 else 128 - code
    return summarize(log, code)


GATES = ('lint', 'types', 'tests', 'build')


def test_evidence(log):
    """Recognize common test runner summaries. A bare exit code cannot prove discovery."""
    count = skipped = 0
    with Path(log).open(errors='replace') as stream:
        for line in stream:
            line = re.sub(r'\x1b\[[0-9;]*m', '', line).strip()
            if re.match(r'^FAILED(?: |$)', line) or re.search(r'\b[1-9]\d* (failed|errors?)\b', line, re.I):
                return 'failed'
            if ZERO.search(line) or re.search(r'\b0 passed\b|\bno tests found\b', line, re.I):
                return 'zero'
            ran = re.match(r'Ran (\d+) tests? in ', line)
            if ran:
                count += int(ran[1])
            elif line.startswith('OK ('):
                skip = re.search(r'skipped=(\d+)', line)
                if skip:
                    skipped += int(skip[1])
            elif re.match(r'^(?:=+\s*|Tests?:?\s+|\d+ )', line, re.I):
                passed = re.search(r'\b(\d+) passed\b', line)
                if passed:
                    count += int(passed[1])
    return f'{count - skipped} executed' if count > skipped else 'zero' if count else 'unknown'


def gate(args):
    """Only explicit commands, with a single verdict for the supplied set."""
    jobs = [(key, getattr(args, key)) for key in GATES]
    jobs.extend((f'extra-{i}', cmd) for i, cmd in enumerate(args.extra, 1))
    commands, results = {}, {}
    for key, command in jobs:
        if key in GATES and command.startswith('n/a:') and command[4:].strip():
            results[key] = dict(status='not configured', reason=redact(command[4:].strip()))
            continue
        words = shlex.split(command)
        if not words or command.startswith('n/a:') or any(w in {'|', '&&', '||', ';'} for w in words):
            raise ValueError(f'{key}: supply one explicit command')
        commands[key] = words
    if not commands:
        raise ValueError('At least one check must run')
    start = fingerprint('.')
    if not start:
        raise ValueError('Run the gate in a Git checkout with a commit')
    stale = False
    for key, words in commands.items():
        result = execute(words)
        stale |= fingerprint('.') != start
        status = 'failed' if result['exit'] else 'passed'
        item = dict(command=redact(shlex.join(words)), exit=result['exit'], log=result['log'])
        if key == 'tests':
            item['tests'] = test_evidence(result['log'])
            if item['tests'] == 'failed':
                status = 'failed'
            elif not result['exit'] and item['tests'] in ('unknown', 'zero'):
                status = 'blocked'
        results[key] = dict(status=status, **item)
    states = {item['status'] for item in results.values()}
    verdict = 'stale' if stale else 'failed' if 'failed' in states else 'blocked' if 'blocked' in states else 'pass'
    code = int(verdict != 'pass')
    record(['agentic', 'gate', verdict, *commands], code, start)
    return dict(verdict=verdict, head=start[0], state=start[1], checks=results, exit=code)
