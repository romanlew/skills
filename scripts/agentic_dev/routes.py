"""What a session said about its route: the stages it named, the ones it left open and what a compaction undid."""
import re

from .transcript import ASIDE, FENCE, HEAD_END, ROUTE, expanded, loads, route_in, since_compaction, stages

ACCOUNTED = re.compile(r'(?i)\bskip|\b(?:not|never)\s+(?:re)?(?:loaded|load|run|reached|needed|applied)\b|\bnot\s+yet\b'
                       r'|\bpending\b|\blater\b|\bleft\s+out\b|\bomit|\bstill\s+to\s+come\b|\bdeferred\b|\bpostponed\b')


def route_gap(events, last=''):
    """Return (route, stages that were never loaded and never accounted for) for the newest route of a session."""
    route, start = None, 0
    # A route quoted in a code block is an example, not this session's route.
    events = [dict(event, value=FENCE.sub('', event['value'])) if event['kind'] == 'text' else event for event in events]
    for index, event in enumerate(events):
        named = route_in(event)
        if named:
            route, start = named, index
    if not route:
        return None, []
    loaded = {name for event in events for name in loads(event)}
    said = [event['value'] for event in events[start:] if event['kind'] == 'text'] + [last or '']
    parts = []
    for part in (part for text in said for part in re.split(r'(?<=[.!?])\s|\n', text) if part.strip()):
        if stages(part):
            # The arrow chain names every stage, so only words after it can account for one.
            tail = ROUTE.search(part).group(1)
            # A remark in brackets between two stages accounts for the stage before it and for no other.
            for name, remark in ASIDE.findall(tail):
                parts += ['', f'{name} {remark}', '']
            tail = ASIDE.sub(r'\1', tail)
            cut = HEAD_END.search(tail)
            part = tail[cut.start():] if cut else ''
        parts.append(part)
    missing = []
    for name in route:
        if name in loaded or name in missing:
            continue
        # The stage and the word about it may sit in neighboring sentences or list lines.
        if not any(re.search(rf'(?i)\b{name}\b', part) and any(ACCOUNTED.search(near) for near in parts[max(index - 1, 0):index + 2])
                   for index, part in enumerate(parts)):
            missing.append(name)
    return route, missing


BOOTSTRAP = 'BOOTSTRAP.md'


def unread_bootstrap(events):
    """True when a route was named after the last compaction and the bootstrap was not read after it."""
    after = since_compaction(events)
    if after is None:
        return False
    named = any(map(route_in, after))
    # The read tool or a shell command such as cat both bring the text back.
    return named and not any(event['kind'] in ('read', 'command') and BOOTSTRAP in expanded(event['value'])
                         for event in after)


def routes(events):
    """Every route a session named, in order, with the skills loaded while it was the newest and the stages left open."""
    starts = [index for index, event in enumerate(events) if route_in(event)]
    listed = []
    for start, end in zip(starts, starts[1:] + [len(events)]):
        route, missing = route_gap(events[:end])
        loaded = list(dict.fromkeys(name for event in events[start:end] for name in loads(event)))
        listed.append(dict(route=route, loaded=loaded, missing=missing))
    return listed
