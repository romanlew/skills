"""The Claude Code hook of this stack: its entry point, its registration and the checks it runs.

Before a Bash call it asks the command guard and scans what a commit would record. At the end of a turn it may
hint at a reflection. After a compaction it names the skills to load again.
"""
import calendar
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time
import traceback

from .guard import check, commands, folder, git_parts, given, message
from .reflect import worth_reflecting
from .repository import git
from .transcript import claude_events, loads

CLI = Path(__file__).resolve().parents[1] / 'agentic'
# Git commands that leave the index as it is. Any other one before a commit can change what gets committed.
READ_ONLY = {'status', 'diff', 'log', 'show', 'rev-parse', 'branch', 'config', 'remote', 'fetch', 'ls-files', 'describe',
             'blame', 'shortlog', 'rev-list', 'cat-file', 'merge-base', 'for-each-ref', 'symbolic-ref', 'worktree', 'tag',
             'check-ignore', 'grep', 'version', 'help', 'var', 'ls-remote', 'ls-tree', 'name-rev', 'reflog', 'count-objects'}
COMMIT_VALUE = {'--message', '--file', '--reuse-message', '--reedit-message', '--template', '--author', '--date',
                '--fixup', '--squash', '--cleanup', '--trailer', '--pathspec-from-file'}
ELSEWHERE = {'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE'}


def commit_options(arguments):
    """Return (options, has paths) of a `git commit`. A value such as a message is never read as an option."""
    found, rest = set(), list(arguments)
    while rest:
        word = rest.pop(0)
        if word == '--':
            return found, bool(rest)
        if word.startswith('--'):
            name = word.split('=', 1)[0]
            found.add(name)
            if '=' not in word and any(len(name) > 2 and long.startswith(name) for long in COMMIT_VALUE):
                rest[:1] = []
        elif word.startswith('-') and len(word) > 1:
            for index, letter in enumerate(word[1:], 2):
                if letter in 'mFCct':  # These take a value: the rest of the word, or the next word.
                    if index > len(word) - 1:
                        rest[:1] = []
                    break
                if letter in 'uS':  # These take an optional value in the same word.
                    break
                found.add('-' + letter)
        else:
            return found, True
    return found, False


def commits(text, base):
    """Return [(folder, staged_only)] for each `git commit` in a command text."""
    found, staging = [], False
    try:
        for assignments, words, state in commands(text, state=dict(values={}, piped=False, cwd=None, base=base)):
            if os.path.basename(words[0]) != 'git':
                continue
            sub, arguments = git_parts(words)
            if sub != 'commit':
                staging = staging or sub not in READ_ONLY
                continue
            has, paths = commit_options(arguments)
            if given(has, '--dry-run', '--help') or '-h' in has:
                continue
            wider = staging or paths or given(has, '--all', '--include', '--only') or bool({'-a', '-i', '-o'} & has)
            place = None if ELSEWHERE & set(assignments) else folder(words, state)
            if place:
                found.append((place, not wider))
    except Exception:
        return []  # Text the reader cannot follow is left to the harness.
    return found


def commit_scan(text, base):
    """Scan what each commit in the text would record. Returns the message that stops it, or None."""
    for place, staged in list(dict.fromkeys(commits(text, base)))[:2]:
        try:
            done = subprocess.run([sys.executable, str(CLI), 'secrets', *(['--staged'] if staged else [])],
                                  cwd=place, capture_output=True, text=True, timeout=25)
        except (OSError, subprocess.TimeoutExpired):
            continue
        # Exit 1 with a verdict is a finding. Anything else means the scan could not run, such as outside a repository.
        if done.returncode == 1 and 'verdict: blocked' in done.stdout:
            scope = '' if staged else ('\nThis command stages and commits together, so every outstanding change was '
                                       'scanned. Stage first and commit in a second command to scan the index only.')
            return (f'Stopped by the agentic-dev commit scan in {place}. Nothing was committed.\n{done.stdout.strip()}{scope}\n'
                    'Do not work around this scan. Tell the user what was found.')
    return None


HINT = 'Reflect hint by agentic-dev'


def stop_check(data):
    """Claude Code Stop entry. Returns the message that keeps the session going once, or None."""
    if data.get('stop_hook_active'):
        return None  # The agent was already told once. A second stop always goes through.
    path = data.get('transcript_path')
    if not isinstance(path, str) or not os.path.isfile(path):
        return None
    with open(path, errors='replace') as lines:
        record = lines.read()
    events = claude_events(record.splitlines())
    return reflect_hint(events, record)


def reflect_hint(events, record):
    """One line for the user, once per session, when the session holds something a reflection could turn into a rule."""
    if HINT in record:
        return None  # The harness records what a hook said, so this session was told already.
    reasons = worth_reflecting(events)
    if not reasons:
        return None
    context = f"{HINT}: this session had {' and '.join(reasons)}."
    if any('broken stack rule' in reason for reason in reasons):
        context += ' Mention the missed rule even if no suggestion is warranted. Offer `reflect` once.'
    if any('possible correction' in reason for reason in reasons):
        context += (' Check the visible exchange. Use `reflect` briefly only for a genuine correction. '
                    'Suggest at most one useful safeguard. For changed preferences or no lasting lesson, '
                    'stay silent about the correction. Do not edit or save anything without approval.')
    return context + ' Then finish.'


def compact_note(data):
    """Claude Code SessionStart entry after a compaction. Names the skills whose text the summary dropped, or None."""
    path = data.get('transcript_path')
    if not isinstance(path, str) or not os.path.isfile(path):
        return None
    try:
        with open(path, errors='replace') as lines:
            loaded = list(dict.fromkeys(name for event in claude_events(lines) for name in loads(event)))
    except Exception:
        return None
    return ('Note from agentic-dev after compaction. The summary dropped the text of the skills this session had loaded: '
            f"{', '.join(loaded)}. Load one again before you continue its work.") if loaded else None


def hook():
    """Claude Code hook entry: event JSON on stdin, exit 2 with the reason on stderr to block.

    Before a Bash call it judges the command and scans what a commit would record. At the end of a turn it may
    hint at a reflection. After a compaction it names the skills to load again.
    """
    try:
        data = json.load(sys.stdin)
        if data.get('hook_event_name') == 'SessionStart':
            # What a session start hook prints is added to the context. It never blocks.
            note = compact_note(data) if data.get('source') == 'compact' else None
            if note:
                print(note)
            return 0
        if data.get('hook_event_name') == 'Stop':
            said = stop_check(data)
        else:
            command = (data.get('tool_input') or {}).get('command') or ''
            start = data.get('cwd') if isinstance(data.get('cwd'), str) and data.get('cwd') else None
            # A command the guard cannot read is left to the harness and its own permission rules.
            found = check(command, start) if isinstance(command, str) and command else []
            said = message(found) if found else commit_scan(command, start or os.getcwd()) \
                if isinstance(command, str) and command else None
    except Exception as error:
        record_failure(error)  # The command still runs. doctor and selftest show the line.
        return 0
    if not said:
        return 0
    print(said, file=sys.stderr)
    return 2


FAILURES = 'agentic-dev/hook-errors.log'
KEPT = 50  # Lines the log keeps.
RECENT = 7 * 86400  # Seconds a failure stays in the reports.


def failure_log():
    return Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local' / 'state') / FAILURES


def record_failure(error):
    """Append one line for a failed hook: time, error type and where it was raised. Never the input."""
    frames = traceback.extract_tb(error.__traceback__)
    where = f'{os.path.basename(frames[-1].filename)}:{frames[-1].lineno}' if frames else 'unknown'
    line = f'{time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())} {type(error).__name__} at {where}'
    try:
        path = failure_log()
        path.parent.mkdir(parents=True, exist_ok=True)
        old = path.read_text().splitlines() if path.is_file() else []
        path.write_text('\n'.join((old + [line])[-KEPT:]) + '\n')
    except OSError:
        pass


def recent_failures(now=None):
    """The logged hook failures of the last seven days, oldest first."""
    now = time.time() if now is None else now
    try:
        lines = failure_log().read_text().splitlines()
    except OSError:
        return []
    kept = []
    for line in lines:
        try:
            when = calendar.timegm(time.strptime(line.split(' ', 1)[0], '%Y-%m-%dT%H:%M:%SZ'))
        except ValueError:
            continue
        if now - when <= RECENT:
            kept.append(line)
    return kept


def failure_summary():
    """One sentence on recent hook failures, or None."""
    found = recent_failures()
    if not found:
        return None
    times = 'time' if len(found) == 1 else 'times'
    return (f'the guard hook failed {len(found)} {times} in the last 7 days and let those calls through unchecked, '
            f'newest: {found[-1]}. See {failure_log()}')


def settings_path(args):
    if args.project:
        top = subprocess_top()
        return Path(top or Path.cwd()) / '.claude/settings.json'
    return Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'settings.json'


def subprocess_top():
    return git('.', 'rev-parse', '--show-toplevel', optional=True)


def ours(item):
    """True for a hook entry this command wrote: exactly `<path to agentic> guard hook`."""
    try:
        parts = shlex.split(str(item.get('command', '')))
    except ValueError:
        return False
    return len(parts) == 3 and os.path.basename(parts[0]) == 'agentic' and parts[1:] == ['guard', 'hook']


def guard(args):
    # Words after the action arrive in one remainder. Read the options here so none is silently ignored.
    rest, line = list(args.argv), None
    if args.action == 'check':
        if '--' in rest:
            cut = rest.index('--')
            rest, line = rest[:cut], rest[cut + 1:]
        elif rest and not rest[0].startswith('-'):
            rest, line = [], rest
    while rest:
        word = rest.pop(0)
        if word == '--project' and args.action != 'check':
            args.project = True
        elif word in ('--format', '--max-chars') and rest:
            value = rest.pop(0)
            if word == '--format' and value not in ('text', 'json'):
                raise ValueError(f'Unknown format {value}')
            args.format, args.max_chars = (value, args.max_chars) if word == '--format' else (args.format, int(value))
        else:
            raise ValueError(f'Unexpected argument {word}')
    if args.action == 'hook':
        raise SystemExit(hook())
    if args.action == 'check':
        if not line:
            raise ValueError('Give the command line to check after --')
        found = check(line[0] if len(line) == 1 else ' '.join(shlex.quote(word) for word in line))
        return dict(verdict='needs approval' if found else 'allowed',
                    **(dict(findings=[f'{rule}: {reason}' for rule, reason, _ in found], next=message(found).split('\n')[-1])
                       if found else {}), exit=2 if found else 0)
    # Uninstall names the settings file of each installation itself.
    path = getattr(args, 'settings', None) or settings_path(args)
    path = path.resolve() if path.is_symlink() else path
    try:
        data = json.loads(path.read_text()) if path.is_file() else {}
    except ValueError:
        raise ValueError(f'{path} is not valid JSON. Fix it before changing hooks.')
    hooks = data.get('hooks', {}) if isinstance(data, dict) else None
    # One command serves every event: Bash calls before they run, the end of a session and the start after a compaction.
    events = dict(PreToolUse='Bash', Stop=None, SessionStart='compact')
    if not isinstance(hooks, dict) or not all(isinstance(hooks.get(event, []), list) for event in events):
        raise ValueError(f'{path} holds settings or hooks in a form this command does not edit. Change it by hand.')
    present = {event: [(group, item) for group in hooks.get(event, [])
                       if isinstance(group, dict) and isinstance(group.get('hooks'), list)
                       and (matcher is None or group.get('matcher') == matcher)  # The Stop event ignores matchers.
                       for item in group['hooks'] if isinstance(item, dict) and ours(item)]
               for event, matcher in events.items()}
    if args.action == 'status':
        state = dict(guard='installed' if present['PreToolUse'] else 'not installed',
                     reflect_hint='installed' if present['Stop'] else 'not installed',
                     compact_note='installed' if present['SessionStart'] else 'not installed', settings=str(path))
        if len({bool(found) for found in present.values()}) > 1:
            state['next'] = 'Run `agentic guard install` again to register the missing part.'
        return state
    # A project file is shared, so it names the command and each user needs `agentic` on PATH.
    wanted = 'agentic guard hook' if args.project else \
        f"{shlex.quote(str(Path(__file__).resolve().parents[1] / 'agentic'))} guard hook"
    changed = False
    for event, matcher in events.items():
        if args.action == 'install':
            for _, item in present[event]:
                if item.get('command') != wanted:
                    item['command'], changed = wanted, True
            if not present[event]:
                group = dict(hooks=[dict(type='command', command=wanted)])
                data.setdefault('hooks', {}).setdefault(event, []).append(dict(matcher=matcher, **group) if matcher else group)
                changed = True
        elif present[event]:
            changed = True
            groups = hooks[event]
            for group, item in present[event]:
                group['hooks'].remove(item)
                if not group['hooks']:
                    groups.remove(group)
            if not groups:
                hooks.pop(event)
    if changed and args.action == 'remove' and not hooks:
        data.pop('hooks', None)
    if changed:
        try:
            text = json.dumps(data, indent=2, allow_nan=False, ensure_ascii=False) + '\n'
        except ValueError:
            raise ValueError(f'{path} holds a number that cannot be written back. Change it by hand.')
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(dir=path.parent, prefix='.settings-')
        try:
            with os.fdopen(handle, 'w') as out:
                out.write(text)
            os.chmod(name, path.stat().st_mode & 0o777 if path.exists() else 0o644)
            os.replace(name, path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    state = 'installed' if args.action == 'install' else 'not installed'
    return dict(guard=state, reflect_hint=state, settings=str(path),
                next='Start a fresh session so the harness loads the hook.' if changed else 'Nothing changed.')
