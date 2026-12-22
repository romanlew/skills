"""The Claude Code hook of this stack: its entry point, its registration and the checks it runs.

Before a Bash call it asks the command guard and scans what a commit would record. At the end of a turn it checks the
route, advises a model and hints at a reflection. After a compaction it prints a note that restores the standards.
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
from .routes import BOOTSTRAP, route_gap, unread_bootstrap
from .transcript import claude_events, loads

CLI = Path(__file__).resolve().parents[1] / 'agentic'
# Git commands that leave the index as it is. Any other one before a commit can change what gets committed.
READ_ONLY = {'status', 'diff', 'log', 'show', 'rev-parse', 'branch', 'config', 'remote', 'fetch', 'ls-files', 'describe',
             'blame', 'shortlog', 'rev-list', 'cat-file', 'merge-base', 'for-each-ref', 'symbolic-ref', 'worktree', 'tag',
             'check-ignore', 'grep', 'version', 'help', 'var', 'ls-remote', 'ls-tree', 'name-rev', 'reflog', 'count-objects'}
COMMIT_VALUE = {'--message', '--file', '--reuse-message', '--reedit-message', '--template', '--author', '--date',
                '--fixup', '--squash', '--cleanup', '--trailer', '--pathspec-from-file'}
STANDARD_LIMIT = 8500  # Leaves room for the note itself below the harness limit for hook output.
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
    last = data.get('last_assistant_message')
    said = [text for text in (route_check(events, last if isinstance(last, str) else ''), model_advice(events, record),
                              reflect_hint(events, record)) if text]
    return ' '.join(said) or None


def route_check(events, last=''):
    """What the route of a session still owes: a stage never loaded, or the bootstrap unread after a compaction."""
    route, missing = route_gap(events, last)
    said = []
    if missing:
        said.append(f"this session named the route {' → '.join(route)} and never loaded {', '.join(missing)}. Load each of "
                    'them now and apply it, or tell the user in one sentence that the stage is skipped or still to come.')
    if unread_bootstrap(events):
        said.append(f'this session named a route after a compaction and has not read {CLI.parents[1] / BOOTSTRAP} since. '
                    'The summary dropped its rules. Read it now and check the route and the remaining stages against it.')
    return 'Route check by agentic-dev: ' + ' Also, '.join(said) + ' Then finish.' if said else None


ADVICE = 'Model advice by agentic-dev'


def model_advice(events, record):
    """One line for the user, once per route, when the newest route suits another model than the session runs."""
    route = route_gap(events)[0]
    current = session_model(record)
    if not route or not current:
        return None
    named = ' → '.join(route)
    said = f'{ADVICE}: the route {named} '
    if said in record or json.dumps(said)[1:-1] in record:
        return None  # The harness records what a hook said, so this route was advised already.
    try:
        parts = model_plan(route)
    except Exception:
        return None  # Without the configuration or PyYAML there is nothing to compare.
    if not parts or (len(parts) == 1 and parts[0][0] == current):
        return None
    if len(parts) == 1:
        plan = f'{label(parts[0][0])} throughout'
    else:
        plan = f"{label(parts[0][0])} for {' → '.join(parts[0][1])}" + ''.join(
            f', then {label(model)} from {stages[0]} on' for model, stages in parts[1:])
    return (f'{ADVICE}: the route {named} suits {plan}. This session runs {label(current)}. Add one line to your reply '
            "that says so and that switching the model is the user's choice. Do not switch or delegate because of it. "
            'Then finish.')


def model_plan(route):
    """[(model, stages)] for a route, from the session table of the delegation policy and the Claude tier models."""
    sys.path.insert(0, str(CLI.parent))
    import resolve  # Needs PyYAML. Reads config/local.yaml too, so personal tier models apply.
    policy, providers = resolve.settings(CLI.parents[1])
    tier_of = {stage: tier for tier, stages in (policy.get('sessions') or {}).items() for stage in stages}
    tiers = [tier_of.get(stage) for stage in route]
    if any(tier not in (None, 'standard') for tier in tiers):
        # A standard stage, such as onboard before architect, follows its neighbour instead of asking for a third model.
        tiers = [None if tier == 'standard' else tier for tier in tiers]
        for index in list(range(1, len(tiers))) + list(range(len(tiers) - 2, -1, -1)):
            neighbour = tiers[index - 1] if index and tiers[index - 1] else tiers[index + 1] if index + 1 < len(tiers) else None
            tiers[index] = tiers[index] or neighbour
        tiers[0] = tiers[0] or next((tier for tier in tiers if tier), None)
    wanted = [providers.get('claude', {}).get(tier, {}).get('model') if tier else None for tier in tiers]
    if not all(wanted):
        return []
    parts = []
    for stage, model in zip(route, one_switch(wanted)):
        if parts and parts[-1][0] == model:
            parts[-1][1].append(stage)
        else:
            parts.append((model, [stage]))
    return parts


def one_switch(wanted):
    """The models per stage with at most one switch, keeping as many stages on their own model as possible.

    A switch costs a new prompt cache and the user's attention, so it counts as half a stage on the wrong model.
    """
    options = []
    for cut in range(len(wanted) + 1):
        for first in dict.fromkeys(wanted):
            for second in dict.fromkeys(wanted):
                if (cut in (0, len(wanted))) != (first == second):
                    continue
                models = [first] * cut + [second] * (len(wanted) - cut)
                wrong = sum(1 for have, want in zip(models, wanted) if have != want)
                options.append((wrong + (0.5 if first != second else 0), models))
    return min(options, key=lambda option: option[0])[1]


def session_model(record):
    """The model of the newest reply in a session record, or None."""
    for line in reversed(record.splitlines()):
        if '"assistant"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        message = row.get('message') if isinstance(row, dict) else None
        model = message.get('model') if isinstance(message, dict) and row.get('type') == 'assistant' else None
        if isinstance(model, str) and model.startswith('claude-'):
            return model
    return None


def label(model):
    """claude-opus-5-6 reads as Opus 5.6."""
    name, *version = model.removeprefix('claude-').split('-')
    return f"{name.capitalize()} {'.'.join(version)}".strip()


def reflect_hint(events, record):
    """One line for the user, once per session, when the session holds something a reflection could turn into a rule."""
    if HINT in record:
        return None  # The harness records what a hook said, so this session was told already.
    reasons = worth_reflecting(events)
    if not reasons:
        return None
    return (f"{HINT}: this session had {' and '.join(reasons)}. Add one line to your reply that says so and that the user "
            'can say `reflect` to turn them into lasting changes. Do not load reflect yourself. Then finish.')


def compact_note(data):
    """Claude Code SessionStart entry after a compaction. Returns text for the context: the summary drops what was read."""
    root = CLI.parents[1]
    route, loaded = None, []
    path = data.get('transcript_path')
    try:
        if isinstance(path, str) and os.path.isfile(path):
            with open(path, errors='replace') as lines:
                events = claude_events(lines)
            route = route_gap(events)[0]
            loaded = list(dict.fromkeys(name for event in events for name in loads(event)))
    except Exception:
        pass  # The standing part of the note needs no session file.
    lines = ['Note from agentic-dev after compaction. The summary replaced the standards and skills this session had read, '
             'so their rules are gone from your context.']
    try:
        standard = (root / 'COMMUNICATION.md').read_text()
    except OSError:
        standard = ''
    # The harness cuts hook output above 10,000 characters. A standard that fits is printed, so its rules are back
    # without the agent having to act. One that does not fit is named for reading.
    if standard and len(standard) <= STANDARD_LIMIT:
        lines.append(f'The communication standard follows in full, from {root}/COMMUNICATION.md. It applies from your '
                     'next reply on.')
    else:
        standard = ''
        lines.append(f'Before your next reply, read {root}/COMMUNICATION.md again and follow it: for a substantial report '
                     'an opening state line, numbered sections with one icon each and a horizontal rule between sections.')
    lines.append(f'Read {root}/BOOTSTRAP.md again before you choose or continue a route. It is too long to print here.')
    if route:
        lines.append(f"This session named the route {' → '.join(route)}"
                     + (f" and had loaded {', '.join(loaded)}" if loaded else '')
                     + '. Load the skill of the stage you are in again before you continue it, and each later stage when it starts.')
    else:
        lines.append('For every bug, failed check or unexplained result, however easy it looks, and for other work beyond a '
                     'simple answer, name the route and load the skill of each stage when it starts.')
    return '\n'.join(lines) + (f'\n\n--- {root}/COMMUNICATION.md ---\n{standard}' if standard else '')


def hook():
    """Claude Code hook entry: event JSON on stdin, exit 2 with the reason on stderr to block.

    Before a Bash call it judges the command and scans what a commit would record. At the end of a turn it checks the route and hints at a reflection.
    After a compaction it prints a note that restores the route and the standards.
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
                     route_check='installed' if present['Stop'] else 'not installed',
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
    return dict(guard=state, route_check=state, settings=str(path),
                next='Start a fresh session so the harness loads the hook.' if changed else 'Nothing changed.')
