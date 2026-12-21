"""What a recorded Claude Code session carries in its context, and a self-test of the installation built on it.

The session file is the only source. Its entries for attachments and compactions are not documented, so every reader
here answers "not found in this record" for a part it cannot see and never reports that part as fine.
"""
from argparse import Namespace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .inventory import ROOT
from . import hooks, installs
from .display import short
from .installs import doctor
from .reflect import sessions
from .repository import git
from .transcript import SKILLS, compaction, detect, json_lines

PER_TOKEN = 3.9  # Characters per token, measured on one rebuilt request. Group sizes are estimates, the total is not.
WIDTH = 24
OURS = 'agentic guard hook'
STANDARDS = ('BOOTSTRAP.md', 'COMMUNICATION.md')


def rows(path):
    with open(path, errors='replace') as lines:
        yield from (row for row in json_lines(lines) if not row.get('isSidechain'))


def size(value):
    return len(value) if isinstance(value, str) else len(json.dumps(value, ensure_ascii=False))


def read(path):
    """Facts about the context of one session, counted from its last compaction on."""
    found = list(rows(path))
    cuts = [index for index, row in enumerate(found) if compaction(row)]
    start = cuts[-1] if cuts else 0
    meta = found[start].get('compactMetadata') if cuts and isinstance(found[start].get('compactMetadata'), dict) else {}
    facts = dict(compactions=len(cuts), trigger=meta.get('trigger'), before=meta.get('preTokens'), after=meta.get('postTokens'),
                 tokens=None, model=None, listed=None, skills=[], read=[], instructions={}, block=None, hooks=set(),
                 blocked=False, version=None)
    groups = dict.fromkeys(('system prompt and tools', 'instruction files', 'skill list', 'summary of earlier work',
                            'hook notes', 'tool and connector notes', 'skills loaded', 'conversation',
                            'reasoning kept', 'tool calls and output'), 0)
    snapshot = None
    for index, row in enumerate(found):
        kind = row.get('type')
        facts['version'] = row.get('version') or facts['version']
        attachment = row.get('attachment') if kind == 'attachment' and isinstance(row.get('attachment'), dict) else {}
        if attachment.get('type') == 'prompt_snapshot':
            snapshot = size(attachment.get('systemPrompt') or []) + size(attachment.get('tools') or [])
        if kind == 'system' and row.get('subtype') == 'stop_hook_summary' and OURS in json.dumps(row.get('hookInfos') or []):
            facts['hooks'].add('Stop')
        if attachment.get('type') == 'hook_success' and OURS in str(attachment.get('command')):
            facts['hooks'].add(str(attachment.get('hookName')))
            if index >= start:
                # The compact note prints a standard in full. That puts it into the context like a read does.
                facts['read'] += [str(ROOT / name) for name in STANDARDS if f'--- {ROOT / name} ---' in str(attachment.get('stdout'))]
        if index < start:
            continue
        message = row.get('message') if isinstance(row.get('message'), dict) else {}
        if attachment.get('type') == 'instructions':
            for item in attachment.get('files') or []:
                if isinstance(item, dict) and isinstance(item.get('content'), str):
                    facts['instructions'][str(item.get('path'))] = len(item['content'])
                    if str(ROOT / 'BOOTSTRAP.md') in item['content']:
                        facts['block'] = str(item.get('path'))
        elif attachment.get('type') == 'skill_listing':
            names = [str(name) for name in attachment.get('names') or []]
            facts['listed'] = names if attachment.get('isInitial') or facts['listed'] is None else facts['listed'] + names
            groups['skill list'] += size(attachment.get('content') or '')
        elif attachment.get('type') == 'hook_additional_context':
            groups['hook notes'] += size(attachment.get('content') or '')
        elif attachment.get('type') in ('deferred_tools_delta', 'mcp_instructions_delta', 'agent_listing_delta'):
            groups['tool and connector notes'] += size(attachment)
        elif kind == 'user' and row.get('isCompactSummary'):
            groups['summary of earlier work'] += size(message.get('content') or '')
        elif kind == 'user':
            content = message.get('content')
            for block in [dict(type='text', text=content)] if isinstance(content, str) else content or []:
                if not isinstance(block, dict):
                    continue
                if block.get('type') == 'tool_result':
                    text = json.dumps(block.get('content'), ensure_ascii=False)
                    groups['tool calls and output'] += len(text)
                    facts['blocked'] = facts['blocked'] or 'Stopped by the agentic-dev' in text
                elif str(block.get('text', '')).startswith('Base directory for this skill:'):
                    groups['skills loaded'] += len(block['text'])
                else:
                    groups['conversation'] += size(block.get('text') or '')
        elif kind == 'assistant':
            usage = message.get('usage') if isinstance(message.get('usage'), dict) else None
            if usage:
                facts['tokens'] = sum(int(usage.get(key) or 0) for key in
                                      ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))
                facts['model'] = message.get('model') or facts['model']
            for block in message.get('content') or []:
                if not isinstance(block, dict):
                    continue
                if block.get('type') == 'text':
                    groups['conversation'] += size(block.get('text') or '')
                elif block.get('type') == 'thinking':
                    groups['reasoning kept'] += size(block.get('thinking') or '') + size(block.get('signature') or '')
                elif block.get('type') == 'tool_use':
                    data = block.get('input') if isinstance(block.get('input'), dict) else {}
                    groups['tool calls and output'] += size(data)
                    if block.get('name') == 'Skill':
                        facts['skills'].append(str(data.get('skill', '')).rsplit(':', 1)[-1])
                    elif block.get('name') == 'Read':
                        facts['read'].append(str(data.get('file_path', '')))
                    elif block.get('name') == 'Bash':
                        # A command that names the full path of a standard, such as cat, counts as reading it.
                        facts['read'] += [str(ROOT / name) for name in STANDARDS if str(ROOT / name) in str(data.get('command'))]
    groups['system prompt and tools'] = snapshot or 0
    groups['instruction files'] = sum(facts['instructions'].values())
    facts['skills'] = list(dict.fromkeys(facts['skills']))
    facts['groups'] = {name: round(count / PER_TOKEN) for name, count in groups.items()}
    return facts


def count(tokens):
    return '?' if tokens is None else f'{tokens / 1000:.1f}k' if tokens >= 1000 else str(tokens)


def newest(args):
    """(path, harness) of the session to read: the named one, or the newest recorded for this project."""
    if getattr(args, 'transcript', None):
        path = Path(args.transcript).expanduser()
        if not path.is_file():
            raise ValueError(f'No transcript at {path}')
        return path, detect(path)
    root = Path(git('.', 'rev-parse', '--show-toplevel', optional=True) or Path.cwd())
    listed = sessions(root.resolve(), Path.cwd().resolve())
    return (listed[0][2], listed[0][1]) if listed else (None, None)


def loaded(args):
    """The report behind `agentic context --loaded`."""
    path, harness = newest(args)
    if not path:
        raise ValueError('No recorded session found for this project. Pass --transcript PATH.')
    if harness != 'claude':
        raise ValueError('This report reads Claude Code session files. A Codex file records the size only.')
    facts = read(path)
    groups, total = facts['groups'], facts['tokens']
    known = sum(groups.values())
    rest = max((total or 0) - known, 0)
    scale = max(list(groups.values()) + [rest, 1])
    notes = {
        'instruction files': ', '.join(Path(name).name for name in facts['instructions']),
        'skill list': f"{len(facts['listed'])} skills" if facts['listed'] is not None else '',
        'skills loaded': ', '.join(facts['skills']),
        'summary of earlier work': 'written by the last compaction' if facts['compactions'] else '',
    }
    stack = [name for name in STANDARDS if any(item == str(ROOT / name) for item in facts['read'])]
    squeeze = (f"{facts['compactions']} compaction{'s' * (facts['compactions'] != 1)}, the last one {facts['trigger'] or 'unknown'}"
               f" from {count(facts['before'])} to {count(facts['after'])} tokens") if facts['compactions'] else 'no compaction'
    data = dict(session=short(path), version=facts['version'], model=facts['model'], tokens=total, compaction=squeeze,
                since='the last compaction' if facts['compactions'] else 'the start of the session',
                groups=dict(groups, **({'not attributed': rest} if rest else {})),
                instruction_block=facts['block'] or 'not found in this record', skills_loaded=facts['skills'],
                standards_read=stack or 'none since ' + ('the last compaction' if facts['compactions'] else 'the start'),
                hooks_seen=sorted(facts['hooks']) or 'none recorded')
    if args.format != 'text':
        return data
    lines = [f"context   {count(total)} tokens in the last request · {squeeze}",
             f"session   {short(path)} · counted since {data['since']}", '']
    for name, tokens in data['groups'].items():
        bar = '█' * round(WIDTH * tokens / scale)
        lines.append(f"{name:<24} {bar:<{WIDTH}} {('~' + count(tokens)):>7}  {notes.get(name, '')}".rstrip())
    lines += ['', f"instruction block  {data['instruction_block']}",
              f"standards read     {', '.join(stack) if stack else data['standards_read']}",
              f"hooks seen         {', '.join(data['hooks_seen']) if facts['hooks'] else 'none recorded'}",
              'The total is exact. Group sizes are estimates from the recorded text.']
    return dict(content='\n'.join(lines))


def probe():
    """Ask a fresh headless session what it sees. Returns (mark, detail). Costs one real session."""
    if not shutil.which('claude'):
        return '?', 'the claude command was not found'
    question = ('Use no tool. Answer with one JSON object and nothing else: {"bootstrap": the path of the BOOTSTRAP.md file '
                'your instructions tell you to read, or null, "skills": the names of the skills you can load}.')
    try:
        # An empty folder of its own: the probe then tests the user-level installation, and its record does not
        # become the newest session of this project.
        with tempfile.TemporaryDirectory(prefix='agentic-probe-') as folder:
            done = subprocess.run(['claude', '-p', question, '--output-format', 'json', '--allowedTools', ''],
                                  capture_output=True, text=True, timeout=180, cwd=folder)
        answer = str(json.loads(done.stdout).get('result'))
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired) as error:
        return '?', f'the session gave no readable answer ({type(error).__name__})'
    missing = [name for name in SKILLS if f'"{name}"' not in answer]
    if str(ROOT / 'BOOTSTRAP.md') not in answer:
        return '✗', 'a fresh session does not name this checkout\'s BOOTSTRAP.md'
    return ('✗', f"a fresh session does not see {', '.join(missing)}") if missing else \
        ('✓', f'a fresh session names the bootstrap and all {len(SKILLS)} skills')


def selftest(args):
    """A checklist: is the stack installed, and did the newest session load it."""
    checks = []

    def add(part, mark, text):
        checks.append((part, mark, text))

    report = doctor(args)
    add('installed', '✗' if report['errors'] else '✓',
        '; '.join(report['errors']) or f"checkout complete, {report['skills']} skills and {len(report['roles'])} role briefs")
    add('installed', '✓' if sys.version_info >= (3, 10) else '✗', f'Python {sys.version_info[0]}.{sys.version_info[1]}, 3.10 or newer needed')
    add('installed', '✓' if shutil.which('git') else '✗', 'git found' if shutil.which('git') else 'git not found')
    link = installs.link_state()
    add('installed', '✓' if link == 'current' else '✗', f'CLI link {link}')
    try:
        found = installs.inspect()
    except (OSError, ValueError) as error:
        found = []
        add('installed', '✗', f'installations unreadable: {error}')
    if not found:
        add('installed', '✗', 'no installation found. Run the installer.')
    for row in found:
        add('installed', '✗' if row['stale'] else '✓', installs.describe(row) + (' → run agentic sync' if row['stale'] else ''))
        settings = Path(row['folder']) / 'settings.json'
        if Path(row['folder']).name.startswith('.claude'):
            try:
                state = hooks.guard(Namespace(action='status', argv=[], project=False, settings=settings,
                                              format='json', max_chars=4000))
                parts = {key: state[key] for key in ('guard', 'route_check', 'compact_note')}
                absent = [key for key, value in parts.items() if value != 'installed']
                add('installed', '✗' if absent else '✓', f"{short(row['folder'])} hooks: " + (
                    f"{', '.join(absent)} not registered → run agentic guard install" if absent else 'guard, route check and compact note registered'))
            except (ValueError, OSError, KeyError) as error:
                add('installed', '?', f"{short(row['folder'])} hooks: {error}")
    failed = hooks.failure_summary()
    add('installed', '✗' if failed else '✓', failed[0].upper() + failed[1:] if failed else 'no hook failure in the last 7 days')
    if not shutil.which('gitleaks'):
        add('installed', '?', 'gitleaks not found, so the secrets scan uses the built-in rules only')

    path, harness = newest(args)
    if not path or harness != 'claude':
        add('loaded', '?', 'no recorded Claude Code session for this project, so nothing shows what a session loads')
    else:
        facts = read(path)
        where = 'since the last compaction' if facts['compactions'] else 'in this session'
        add('loaded', '✓', f"session {short(path)}, {count(facts['tokens'])} tokens, {facts['compactions']} compaction(s)")
        add('loaded', '✓' if facts['block'] else '?' if not facts['instructions'] else '✗',
            f"instruction block in {Path(facts['block']).name}" if facts['block'] else
            'no instruction file recorded' if not facts['instructions'] else
            'the recorded instruction files do not point at this checkout → choose registration in the installer')
        if facts['listed'] is None:
            add('loaded', '?', 'no skill list found in this record')
        else:
            missing = [name for name in SKILLS if name not in facts['listed']]
            add('loaded', '✗' if missing else '✓', f"skills not offered to the session: {', '.join(missing)}" if missing
                else f'all {len(SKILLS)} skills offered to the session')
        seen = [name for name in STANDARDS if str(ROOT / name) in facts['read']]
        note = 'SessionStart:compact' in facts['hooks']
        absent = [name for name in STANDARDS if name not in seen]
        add('loaded', '✓' if not absent else '?' if not facts['compactions'] else '✗',
            f"{' and '.join(seen)} read {where}" if not absent else
            f"{' and '.join(absent)} not read {where}" + (', and no compact note was recorded' if facts['compactions'] and not note else ''))
        add('loaded', '✓' if facts['skills'] else '?', f"skills loaded {where}: {', '.join(facts['skills'])}" if facts['skills']
            else f'no skill loaded {where}')
        add('loaded', '✓' if 'Stop' in facts['hooks'] else '?', 'route check ran at the end of a turn' if 'Stop' in facts['hooks']
            else 'no route check recorded yet. It runs when a turn ends.')
        add('loaded', '✓' if facts['blocked'] else '?', 'the command guard stopped a command in this session' if facts['blocked']
            else 'the command guard leaves no trace unless it stops a command')
        if facts['compactions']:
            add('loaded', '✓' if note else '?', 'compact note delivered after the last compaction' if note else
                'no compact note recorded. A session started before the hook was installed has none.')
    if getattr(args, 'probe', False):
        add('live', *probe())
    failed = [check for check in checks if check[1] == '✗']
    unknown = [check for check in checks if check[1] == '?']
    verdict = 'failed' if failed else 'passed with open points' if unknown else 'passed'
    if args.format != 'text':
        return dict(verdict=verdict, checks=[f'{mark} {part}: {text}' for part, mark, text in checks], exit=int(bool(failed)))
    lines, last = [f'self-test {verdict}: {len(checks) - len(failed) - len(unknown)} passed, {len(failed)} failed, {len(unknown)} unknown'], None
    for part, mark, text in checks:
        if part != last:
            lines += ['', part.upper()]
            last = part
        lines.append(f'  {mark} {text}')
    lines += ['', '✓ passed   ✗ failed   ? not shown by the files or the record']
    return dict(content='\n'.join(lines), exit=int(bool(failed)))
