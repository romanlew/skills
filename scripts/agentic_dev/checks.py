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
    head, status = out('rev-parse', 'HEAD'), out('status', '--porcelain', '-z')
    if head is None or status is None:
        return None
    digest = hashlib.sha256(status + b'\0' + (out('diff', 'HEAD') or b''))
    for name in (out('ls-files', '--others', '--exclude-standard', '-z') or b'').split(b'\0'):
        path = Path(os.fsdecode(root), os.fsdecode(name))
        if name and path.is_file() and not path.is_symlink() and path.stat().st_size < 1_000_000:
            digest.update(name + b'\0' + path.read_bytes())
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


def record(argv, code, before):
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
    folder = Path(tempfile.mkdtemp(prefix='agentic-', dir='/tmp'))
    log = folder / 'output.log'
    before = fingerprint('.')
    with os.fdopen(os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as stream:
        try:
            code = subprocess.run(args.argv[1:], stdout=stream, stderr=subprocess.STDOUT).returncode
        except OSError as exc:
            stream.write(f'ERROR: {exc.strerror}\n'.encode())
            code = 127 if isinstance(exc, FileNotFoundError) else 126
    code = code if code >= 0 else 128 - code
    at = record(args.argv[1:], code, before)
    return dict(summarize(log, code), **(dict(recorded=f'for revision {at}, read by agentic handoff') if at else {}))
