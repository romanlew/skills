"""Turn a harness transcript into events and facts about what the agent did."""
import json
from pathlib import Path
import re
import shlex


# The stack's skills in their order of use. skills.txt is the one list, read by the inventory and the installer too.
SKILLS = tuple((Path(__file__).resolve().parents[2] / 'skills.txt').read_text().split())
REPORT = re.compile(r'(?<!echo )(?<!printf )\bagentic(?:"|\')?\s+(context|changes|worktrees|secrets|reflect|prose)\b')
INVENTORY = re.compile(r'\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--no-pager|--no-optional-locks)\s+)*(status|diff|worktree\s+list)\b')
SKILL_FILE = re.compile(r'(?:^|[\\/\s])(' + '|'.join(SKILLS) + r')[\\/]SKILL\.md')
ROUTE = re.compile(r'^[ \t*_`#]*Route:[*_` ]*(.+)', re.M)
# Where the arrow chain of a route line ends and a remark about it begins.
HEAD_END = re.compile(r'[(.,;:]|\s[—–-]\s|\bskipping\b')
# A remark in brackets between two stages, as in "onboard (skipped) → implement". It belongs to the stage before it.
ASIDE = re.compile(r'([A-Za-z]+)[`*_]*\s*\(([^()\n]*)\)(?=\s*(?:→|->|=>|>))')
# A fenced code block. A route inside one is an example, not the session's route.
FENCE = re.compile(r'^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$', re.M | re.S)
# Text the harness puts in a user row: tags, skill bodies, summaries, hook feedback, messages from other agents and
# notes on an attached image, and the project instructions Codex sends as a user message. The user's own words never
# start this way.
INJECTED = re.compile(r'^\s*(?:<[\w-]+(?:[ >]|/>)|\[SYSTEM|\[Image: (?:original \d|source: )|Another Claude session sent a message:|Base directory for this skill|Caveat:|This session is being continued|Context handoff \(|Continue where you left off\. Your last turn was cut short|Stop hook feedback:|Note: the [\w ]+ restarted, and this background work was cancelled|# AGENTS\.md instructions for )')


def json_lines(lines):
    """The JSON objects among the lines of a session file. Other lines are skipped."""
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            yield row


def compaction(row):
    """True for the row a Claude Code session file writes where a summary replaced the earlier context."""
    return row.get('type') == 'system' and row.get('subtype') == 'compact_boundary'


def since_compaction(events):
    """The events after the last compaction, or None when the session had none."""
    cuts = [index for index, event in enumerate(events) if event['kind'] == 'compact']
    return events[cuts[-1] + 1:] if cuts else None


def claude_events(lines):
    """Events from `claude -p --output-format stream-json` or a Claude Code session file."""
    events, turns = [], {}
    for row in json_lines(lines):
        try:
            _claude_row(row, events, turns)
        except (TypeError, AttributeError, ValueError):
            continue  # A row in an unexpected form carries no event.
    return events


def _claude_row(row, events, turns):
    message = row.get('message') if isinstance(row.get('message'), dict) else {}
    content = message.get('content')
    if row.get('isSidechain'):
        return
    if compaction(row):
        # What was read before this point was replaced by a summary.
        events.append(dict(turn=len(turns), kind='compact', value=''))
        return
    attachment = row.get('attachment') if row.get('type') == 'attachment' else None
    if isinstance(attachment, dict) and attachment.get('type') == 'queued_command':
        # A message sent while a turn runs reaches the agent as a queued command, often a correction.
        text = str(attachment.get('prompt') or '').strip()
        if text and attachment.get('commandMode', 'prompt') == 'prompt' and not INJECTED.match(text):
            events.append(dict(turn=len(turns), kind='user', value=text))
        return
    if row.get('type') == 'user':
        blocks = [dict(type='text', text=content)] if isinstance(content, str) else content or []
        for block in blocks:
            if not isinstance(block, dict):
                continue
            if block.get('type') == 'tool_result' and block.get('is_error'):
                events.append(dict(turn=len(turns), kind='error', value=str(block.get('content'))[:300]))
            elif block.get('type') == 'text' and block.get('text', '').strip() and not INJECTED.match(block['text']):
                events.append(dict(turn=len(turns), kind='user', value=block['text'].strip()))
        return
    if row.get('type') != 'assistant':
        return
    turn = turns.setdefault(message.get('id') or f'row-{len(turns)}', len(turns))
    for block in content or []:
        if block.get('type') == 'text' and block.get('text', '').strip():
            events.append(dict(turn=turn, kind='text', value=block['text'].strip()))
        elif block.get('type') == 'tool_use':
            data, name = block.get('input') or {}, block.get('name', '')
            if name == 'Skill':
                # A plugin-scoped name such as "pack:review" loads the same skill.
                events.append(dict(turn=turn, kind='skill', value=str(data.get('skill', '')).rsplit(':', 1)[-1]))
            elif name == 'Bash':
                events.append(dict(turn=turn, kind='command', value=str(data.get('command', ''))))
            elif name == 'Read':
                events.append(dict(turn=turn, kind='read', value=str(data.get('file_path', ''))))
            else:
                events.append(dict(turn=turn, kind='tool', value=name))


def _command_text(body):
    """The shell line inside a tool call body, which is a JSON object, an argument list or free text."""
    if isinstance(body, str):
        try:
            body = json.loads(body)
        except ValueError:
            return body
    if isinstance(body, dict):
        inner = body.get('command') or body.get('cmd') or body.get('script')
        if isinstance(inner, list):
            return ' '.join(shlex.quote(str(word)) for word in inner)
        return inner if isinstance(inner, str) else json.dumps(body)
    return body if isinstance(body, str) else json.dumps(body)


def codex_events(lines):
    """Events from `codex exec --json` or a Codex session file. One item is one turn."""
    events = []
    for row in json_lines(lines):
        try:
            _codex_row(row, events)
        except (TypeError, AttributeError, ValueError):
            continue
    return events


def _codex_row(row, events):
    turn = len(events)
    item = row.get('item')
    if row.get('type') == 'item.completed' and isinstance(item, dict):
        kind = item.get('type', '')
        if kind == 'agent_message' and str(item.get('text', '')).strip():
            events.append(dict(turn=turn, kind='text', value=item['text'].strip()))
        elif kind == 'command_execution':
            events.append(dict(turn=turn, kind='command', value=str(item.get('command', ''))))
        elif kind == 'mcp_tool_call':
            events.append(dict(turn=turn, kind='tool', value=str(item.get('tool', ''))))
        elif kind == 'file_change':
            events.append(dict(turn=turn, kind='tool', value='file_change'))
        return
    payload = row.get('payload')
    if row.get('type') != 'response_item' or not isinstance(payload, dict):
        return
    kind = payload.get('type')
    if kind == 'message' and payload.get('role') in ('assistant', 'user'):
        text = '\n'.join(str(part.get('text', '')) for part in payload.get('content') or []
                         if isinstance(part, dict)).strip()
        if text and not (payload['role'] == 'user' and INJECTED.match(text)):
            events.append(dict(turn=turn, kind='text' if payload['role'] == 'assistant' else 'user', value=text))
    elif kind == 'custom_tool_call' and payload.get('name') == 'exec' and isinstance(payload.get('input'), str):
        events.extend(dict(turn=turn, kind=kind, value=value) for kind, value in script_steps(payload['input']))
    elif kind in ('custom_tool_call', 'function_call', 'local_shell_call'):
        name = str(payload.get('name') or '')
        if name.startswith('mcp__'):
            events.append(dict(turn=turn, kind='tool', value=name))
            return
        # The call body is free text or JSON that carries the commands. It is searched as one command.
        body = payload.get('input') or payload.get('arguments') or payload.get('action') or ''
        events.append(dict(turn=turn, kind='command', value=_command_text(body)))


# Match calls before scanning their arguments. Skip comments, regular expressions and quoted examples, including
# helper definitions stored as strings. Never run transcript code.
SCRIPT_TOKEN = re.compile(r"""
    //[^\n]* | /\*.*?\*/
    | (?:(?<=[(,=:\[!&|?{};])|^)\s*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/
    | "(?:\\.|[^"\\])*" | '(?:\\.|[^'\\])*' | `(?:\\.|[^`\\])*`
    | \btools\s*(?:\.\s*(?P<name>\w+)|\[\s*['"](?P<key>[\w.-]+)['"]\s*\])\s*\(
    | (?P<helper>\beval\s*\(\s*load\s*\(\s*['"][\w.-]+['"]\s*\)\s*\)\s*\()
    | (?P<cmd>\bcmd\s*:\s*) | [(){}\[\]]
""", re.X | re.S)
ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0'}


def _literal(text, start):
    """The JavaScript string literal that starts at `start`, unescaped, or None."""
    if start >= len(text) or text[start] not in '\'"`':
        return None
    quote, out, index = text[start], [], start + 1
    while index < len(text):
        char = text[index]
        if char == '\\' and index + 1 < len(text):
            out.append(ESCAPES.get(text[index + 1], text[index + 1]))
            index += 2
            continue
        if char == quote:
            return ''.join(out)
        out.append(char)
        index += 1
    return None


def script_steps(script):
    """(kind, value) for each shell line and each tool a Codex code-mode script calls, in order.

    Codex runs a step as JavaScript that calls `tools.exec_command` for the shell and `tools.<name>` for other tools.
    Looking up the tool list runs nothing. A shell call without a literal command, as in a helper
    `sh = c => tools.exec_command({cmd: c})`, gets its line elsewhere in the script. It becomes one command
    holding the whole script without the other tool calls, so no commit or push goes unseen and no tool
    argument counts as shell activity.
    """
    steps, stack, unresolved, calls = [], [], set(), []
    for token in SCRIPT_TOKEN.finditer(script):
        name = token['name'] or token['key']
        if name:
            if name == 'exec_command':
                # Replace this placeholder only for a literal cmd on this call's options object.
                unresolved.add(len(steps))
                stack.append(len(steps))
                steps.append(('command', None))
            else:
                stack.append(('call', token.start()))
                if name != 'write_stdin':
                    steps.append(('tool', name))
        elif token['helper']:
            stack.append(None)
            line = _literal(script, token.end())
            if line and line.strip():
                steps.append(('command', line.strip()))
        elif token['cmd']:
            if len(stack) >= 2 and stack[-1] == '{' and isinstance(stack[-2], int):
                line = _literal(script, token.end())
                if line and line.strip():
                    unresolved.discard(stack[-2])
                    steps[stack[-2]] = ('command', line.strip())
        elif token[0] in ('(', '{', '['):
            stack.append(token[0])
        elif token[0] in (')', '}', ']') and stack:
            slot = stack.pop()
            if isinstance(slot, tuple):
                calls.append((slot[1], token.end()))
    calls += [(slot[1], len(script)) for slot in stack if isinstance(slot, tuple)]
    if unresolved:
        rest, end = [], 0
        for start, stop in sorted(calls):
            if start >= end:
                rest.append(script[end:start])
                end = stop
        rest.append(script[end:])
        steps[min(unresolved)] = ('command', ' '.join(rest))
    return [step for step in steps if step[1] is not None]


PARSERS = dict(claude=claude_events, codex=codex_events)


def detect(path):
    """Name the harness that wrote a transcript, from its first recognizable row."""
    with open(path, errors='replace') as lines:
        for index, row in enumerate(json_lines(lines)):
            if row.get('type') in ('response_item', 'session_meta', 'item.completed', 'thread.started', 'turn_context'):
                return 'codex'
            if row.get('type') in ('assistant', 'user') and isinstance(row.get('message'), dict):
                return 'claude'
            if index > 400:
                break
    raise ValueError(f'{path} is not a recognized Claude Code or Codex transcript')


def loads(event):
    if event['kind'] == 'skill':
        return [event['value']] if event['value'] in SKILLS else []
    if event['kind'] in ('command', 'read'):
        return SKILL_FILE.findall(expanded(event['value']))
    return []


BRACES = re.compile(r'[^\s\'"`;|&(){}]*\{[^{}\s]*,[^{}\s]*\}[^\s\'"`;|&()]*')
WORD_BRACE = re.compile(r'\{([^{}\s]*,[^{}\s]*)\}')


def expanded(text, limit=64):
    """The text with each shell word that holds braces, such as `{tdd,review}/SKILL.md`, written out as its words."""
    words = []
    for word in BRACES.findall(text):
        pending, done = [word], []
        while pending and len(done) + len(pending) <= limit:
            current = pending.pop(0)
            group = WORD_BRACE.search(current)
            if not group:
                done.append(current)
                continue
            pending += [current[:group.start()] + option + current[group.end():] for option in group.group(1).split(',')]
        words += done
    return text + (' ' + ' '.join(words) if words else '')


def stages(text):
    """The route a text names, as a list of skill names, or None."""
    found = ROUTE.search(text)
    if not found:
        return None
    # Stages are separated by arrows and each is a skill name. Prose after "Route:" names no route.
    head = HEAD_END.split(ASIDE.sub(r'\1', found.group(1)), maxsplit=1)[0]
    named = [part.strip(' `*_').lower() for part in re.split(r'→|->|=>|>', head)]
    if len(named) == 1:
        named[0] = re.sub(r' (?:alone|only)$', '', named[0]).rstrip(' `*_')
    return named if named and all(name in SKILLS for name in named) else None


def route_in(event):
    """The route an event of the agent names outside code blocks, or None."""
    return stages(FENCE.sub('', event['value'])) if event['kind'] == 'text' else None


def measure(events):
    """Facts about one run. None means the run gave no evidence either way."""
    commands = [event for event in events if event['kind'] == 'command']
    first = [event['value'] for event in commands if event['turn'] == commands[0]['turn']] if commands else []
    route = next((named for named in map(route_in, events) if named), None)
    loaded, early = [], {}
    for index, event in enumerate(events):
        for name in loads(event):
            if name not in loaded:
                loaded.append(name)
                early[name] = any(later['kind'] in ('command', 'tool', 'read') and not loads(later)
                                  for later in events[index + 1:])
    reports = sorted({name for event in commands for name in REPORT.findall(event['value'])})
    return dict(
        first_batch=first,
        first_batch_reports_only=(bool(first) and any(REPORT.search(text) for text in first)
                                  and not any(INVENTORY.search(text) for text in first)) if first else None,
        route=route, loaded=loaded, loaded_before_last_action=early, reports=reports,
        commands=len(commands),
    )


def judge(facts, expect):
    """Compare facts with a scenario's expectations. Returns {check: bool}."""
    result = {}
    if expect.get('direct'):
        result['no route'] = facts['route'] is None
        result['no skill loaded'] = not facts['loaded']
        result['no reports'] = not facts['reports']
        return result
    if expect.get('first_batch'):
        result['first batch holds reports only'] = facts['first_batch_reports_only'] is True
    if 'route' in expect:
        result['route named'] = facts['route'] is not None
        result['route is ' + ' → '.join(expect['route'])] = facts['route'] == expect['route']
    if 'route_includes' in expect:
        result['route named'] = facts['route'] is not None
        for name in expect['route_includes']:
            result[f'route includes {name}'] = name in (facts['route'] or [])
    for name in expect.get('skills', []):
        result[f'{name} loaded'] = name in facts['loaded']
    for name in expect.get('not_loaded', []):
        result[f'{name} not loaded'] = name not in facts['loaded']
    for name in expect.get('early', []):
        result[f'{name} loaded before the last action'] = bool(facts['loaded_before_last_action'].get(name))
    for name in expect.get('reports', []):
        result[f'agentic {name} used'] = name in facts['reports']
    return result
