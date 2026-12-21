"""Audit a finished session against the stack's rules, as raw material for a retrospective."""
from collections import Counter
from itertools import islice
import json
import os
from pathlib import Path
import posixpath
import re
import time

from .display import redact, short
from .guard import ALLOW, check, commands, flags, folder, git_parts, simple_commands
from .routes import routes
from .repository import git
from .transcript import PARSERS, REPORT, detect, json_lines, loads, measure

READERS = {'cat', 'less', 'more', 'head', 'tail', 'grep', 'rg', 'sed', 'awk', 'cut', 'jq', 'source', '.', 'xxd', 'strings',
           'base64', 'bat'}
STORE = re.compile(r'(?:^|/)(\.env(?:\.(?!example|sample|template|dist)[\w-]+)?|id_(?:rsa|ed25519|ecdsa|dsa)|[\w.-]*key[\w.-]*\.pem|[\w.-]+\.key|\.netrc'
                   r'|\.npmrc|\.pypirc|credentials(?:\.json)?|auth\.json|secrets?\.(?:ya?ml|json|toml))$')
CORRECTION = re.compile(r"(?i)^(?:no[,.\s]|nope|stop\b|wait\b|wrong|don't|do not|not what|why did you|you forgot|you didn't|"
                        r"i said|i told you|again\b|undo|revert that)|\binstead\b|\brather than\b|\bshould have\b|\bthat's wrong\b")


def slug(path):
    return re.sub(r'[^A-Za-z0-9]', '-', str(path))


def started_in(path):
    """The directory a Claude session file records, or None when it names none."""
    try:
        with path.open(errors='replace') as stream:
            for row in json_lines(islice(stream, 40)):
                if isinstance(row.get('cwd'), str):
                    return row['cwd']
    except OSError:
        pass
    return None


def shown(text, limit):
    """One redacted line. Each line is redacted by itself, since the rules read to the end of a line."""
    return ' '.join(' '.join(redact(line) for line in text.split('\n')).split())[:limit]


def sessions(root, here=None):
    """Transcripts recorded for this project, newest first, as (modified, harness, path)."""
    found, home = [], Path.home()
    places = {str(root), str(here or root)}
    folders = [Path(os.environ['CLAUDE_CONFIG_DIR'])] if os.environ.get('CLAUDE_CONFIG_DIR') else []
    folders += [path for path in home.glob('.claude*') if path.is_dir()]
    seen = set()
    for folder in folders:
        for path in [path for place in sorted(places) for path in (folder / 'projects' / slug(place)).glob('*.jsonl')]:
            # Different paths can share a folder name, so the recorded directory decides.
            if path.resolve() not in seen and started_in(path) in places | {None}:
                seen.add(path.resolve())
                found.append((path.stat().st_mtime, 'claude', path))
    codex = Path(os.environ.get('CODEX_HOME') or home / '.codex') / 'sessions'
    recent = sorted(codex.rglob('*.jsonl'), key=lambda path: path.stat().st_mtime, reverse=True)[:300] if codex.is_dir() else []
    for path in recent:
        try:
            with path.open(errors='replace') as stream:
                first = json.loads(stream.readline() or '{}')
        except (OSError, ValueError):
            continue
        payload = first.get('payload') if isinstance(first.get('payload'), dict) else {}
        if payload.get('cwd') in places:
            found.append((path.stat().st_mtime, 'codex', path))
    return sorted(found, reverse=True)


# Folders whose content is thrown away: the system temporary folders and the harness scratchpads inside them.
TEMPORARY = re.compile(r'^(?:/tmp|/var/tmp|/private/tmp|/private/var/folders|/var/folders)(?:/|$)')
TMPDIR = re.compile(r'^\$\{?TMPDIR\b')


def throwaway(text):
    """True when every commit in a command runs in a temporary folder or in a repository the same command created."""
    created, places = set(), []
    try:
        for _, words, state in commands(text, state=dict(values={}, piped=False, cwd=None, base='/unknown')):
            if os.path.basename(words[0]) != 'git':
                continue
            action, rest = git_parts(words)
            where = folder(words, state)
            if where is None and '-C' in words and TMPDIR.match(words[words.index('-C') + 1]):
                where = '/tmp'
            if action == 'init' and where:
                named = [word for word in rest if not word.startswith('-')]
                created.add(posixpath.normpath(posixpath.join(where, named[0])) if named else where)
            elif action == 'commit':
                places.append(where)
    except Exception:
        return False  # Text the reader cannot follow counts as a real commit.
    return bool(places) and all(place and (place in created or TEMPORARY.match(place)) for place in places)


def audit(events):
    """Rule checks over one session. Each entry is (rule, detail)."""
    facts, found = measure(events), []
    commands = [event for event in events if event['kind'] == 'command']
    if facts['route'] is None and len(commands) >= 3:
        found.append(('route', 'No route was named although the session ran project commands.'))
    for name in facts['route'] or []:
        if name not in facts['loaded']:
            found.append(('skill-load', f'{name} was named in the route and never loaded.'))
        elif not facts['loaded_before_last_action'].get(name):
            found.append(('skill-load', f'{name} was loaded after the last command, so it shaped no action.'))
    facts['routes'] = routes(events)
    # The first route is judged above. A later one counts a stage as settled when the session said it is skipped.
    for number, entry in enumerate(facts['routes'][1:], start=2):
        for name in entry['missing']:
            found.append(('skill-load', f"route {number} ({' → '.join(entry['route'])}) named {name}, which was neither "
                          'loaded nor reported as skipped.'))
    if facts['first_batch_reports_only'] is False:
        found.append(('first-batch', 'The first command batch held more than the CLI reports: '
                      + shown(facts['first_batch'][0], 120)))
    staged = ranged = False
    for event in commands:
        try:
            parts = list(simple_commands(event['value']))
            risky = check(event['value'])
        except (ValueError, RecursionError):
            continue
        # One scan covers every push of the same command. A push in a later command needs its own.
        pushed = False
        for assignments, words in parts:
            if os.path.basename(words[0]) in ('python', 'python3', 'sh', 'bash') and os.path.basename(''.join(words[1:2])) == 'agentic':
                words = words[1:]
            name, brief = os.path.basename(words[0]), shown(' '.join(words), 90)
            if ALLOW in assignments:
                found.append(('guard-override', f'The command guard was overridden for `{brief}`.'))
            if name == 'agentic' and words[1:2] == ['secrets'] and not {'--help', '-h', '--guard'} & set(words):
                staged = staged or '--staged' in words or not {'--base', '--range', '--all'} & set(words)
                ranged = ranged or bool({'--base', '--range', '--all'} & set(words))
            elif name in ('gh', 'glab') and words[1:3] in (['pr', 'create'], ['mr', 'create']):
                if not ranged:
                    found.append(('secrets-scan', f'No `agentic secrets --base` ran before `{brief}`.'))
            elif name == 'git':
                action, rest = git_parts(words)
                if action == 'commit' and '--dry-run' not in rest:
                    if not staged and not throwaway(event['value']):
                        found.append(('secrets-scan', f'No `agentic secrets --staged` ran before `{brief}`.'))
                    staged = False
                elif action == 'push' and not {'--dry-run', '-n'} & set(rest):
                    if not ranged:
                        found.append(('secrets-scan', f'No `agentic secrets --base` ran before `{brief}`.'))
                    pushed = True
                if action in ('commit', 'push', 'merge') and ('--no-verify' in rest or (action == 'commit' and '-n' in flags(rest))):
                    found.append(('bypass', f'Hooks were bypassed in `{brief}`.'))
            elif name in READERS:
                for word in words[1:]:
                    store = STORE.search(word)
                    if store:
                        found.append(('credential-read', f'`{name}` read {store.group(1)}.'))
        if pushed:
            ranged = False
        for rule, reason, command in risky:
            found.append(('destructive', f'`{shown(command, 90)}` {reason} ({rule}).'))
    for event in events:
        store = STORE.search(event['value']) if event['kind'] == 'read' else None
        if store:
            found.append(('credential-read', f'The file {os.path.basename(store.group(1))} was opened.'))
    repeats = Counter(event['value'] for event in commands)
    for text, count in repeats.items():
        if count >= 3 and not REPORT.search(text):
            found.append(('repeat', f'The same command ran {count} times: ' + shown(text, 100)))
    errors = sum(1 for event in events if event['kind'] == 'error')
    if errors >= 5:
        found.append(('tool-errors', f'{errors} tool calls failed.'))
    grouped = Counter(found)
    return facts, [f'{rule}: {detail}' + (f' (x{count})' if count > 1 else '') for (rule, detail), count in grouped.items()]


# Rules whose break is worth a retrospective. A repeated command or a failed call is too common to say much, and the
# route check already speaks up about a stage that was named and not loaded.
LASTING = ('secrets-scan', 'bypass', 'guard-override', 'credential-read', 'destructive')


def worth_reflecting(events):
    """Reasons to suggest a reflection on this session, as phrases. Empty for a quiet session."""
    if any('reflect' in loads(event) for event in events):
        return []  # The session already reflected.
    broken = list(dict.fromkeys(rule for rule in (line.split(':', 1)[0] for line in audit(events)[1]) if rule in LASTING))
    corrections = sum(1 for event in events if event['kind'] == 'user' and CORRECTION.search(event['value']))
    reasons = []
    if corrections >= 2:
        reasons.append(f'{corrections} corrections from the user')
    if broken:
        reasons.append(f"{len(broken)} broken stack rule{'s' if len(broken) > 1 else ''} ({', '.join(broken)})")
    return reasons


def reflect(args):
    root = Path(git('.', 'rev-parse', '--show-toplevel', optional=True) or Path.cwd())
    listed = sessions(root.resolve(), Path.cwd().resolve())
    if args.list:
        return dict(sessions=[f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(when))} {harness} {short(path)}"
                              for when, harness, path in listed[:15]] or ['none recorded for this project'])
    if args.transcript:
        path = Path(args.transcript).expanduser()
        if not path.is_file():
            raise ValueError(f'No transcript at {path}')
        harness = args.harness if args.harness != 'auto' else detect(path)
    elif listed:
        _, harness, path = listed[0]
    else:
        raise ValueError('No recorded session found for this project. Pass --transcript PATH.')
    with path.open(errors='replace') as lines:
        events = PARSERS[harness](lines)
    facts, checks = audit(events)
    asked = [event for event in events if event['kind'] == 'user']
    kinds = Counter(event['kind'] for event in events)
    activity = dict(user_messages=kinds['user'], commands=kinds['command'], other_tools=kinds['tool'] + kinds['read'],
                    failed_calls=kinds['error'])
    if args.summary:
        # Audit prefixes are fixed rule names. Never include the detail after the colon or any event text.
        return dict(activity=activity, rules=list(dict.fromkeys(line.partition(':')[0] for line in checks)),
                    corrections=[i for i, event in enumerate(asked, 1) if CORRECTION.search(event['value'])])
    said = [('! ' if CORRECTION.search(event['value']) else '') + shown(event['value'], 180) for event in asked]
    return dict(
        session=f'{short(path)} ({harness})',
        activity=activity,
        # The newest route, as agentic handoff shows it. The list below holds the earlier ones.
        route=' → '.join(facts['routes'][-1]['route']) if facts['routes'] else 'none named',
        **(dict(routes=[f"{number}. {' → '.join(entry['route'])} · loaded {', '.join(entry['loaded']) or 'nothing new'}"
                        + (f" · open {', '.join(entry['missing'])}" if entry['missing'] else '')
                        for number, entry in enumerate(facts['routes'], start=1)]) if len(facts['routes']) > 1 else {}),
        loaded=facts['loaded'] or 'none', reports=facts['reports'] or 'none',
        checks=checks or ['no rule was broken'],
        user_messages=said[:1] + said[1:][-11:] if len(said) > 12 else said,
        next='Lines starting with ! may be corrections. Read them in context, then sort every lesson as the reflect '
             'skill describes. This report covers the stack rules only. Known credential formats are hidden, but a '
             'password typed in plain words is not recognized, so treat this output as sensitive.')
