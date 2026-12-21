"""Text shown to the user: best-effort filtering of common secrets, which prefers hiding too much over leaking, and short paths."""
import os
from pathlib import Path
import re

from .secrets import DESCRIPTIVE, PLACEHOLDER, REFERENCE, SPECIFIC

MASK = '[redacted]'
HEADER = re.compile(r'''(?i)(\b(?:authorization|cookie|set-cookie|x-api-key)\b["']?[ \t]*[:=][ \t]*|\bbearer\s+)\S.*''')
KEY_BLOCK = re.compile(r'(-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----).*?(-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|\Z)',
                       re.S)
USERINFO = re.compile(r'(://)[^/\s@]+@')
OPTION = re.compile(r'''(?i)((?:^|\s)--?(?:password|passwd|pass|passphrase|token|secret|api-?key|access-?key|private-?key)(?:=|\s+))(\S+)''')
# Tools that take the password as a short option, and values inside a query string or a literal.
TOOL = re.compile(r'''(?i)(\b(?:sshpass\s+-p\s*|docker\s+login\b[^|;&\n]*?\s-p\s*|redis-cli\b[^|;&\n]*?\s-a\s*|zip\b[^|;&\n]*?\s-P\s*'''
                  r'''|mysql(?:dump)?\b[^|;&\n]*?\s-p|--from-literal=[\w.-]+=))(\S+)''')
QUERY = re.compile(r'(?i)([?&](?:key|token|secret|password|passwd|sig|signature|access_token|api_key|apikey|auth)=)([^&\s"\']+)')
PHRASE = re.compile(r'(?i)(\b(?:password|passphrase|passwd|token|secret|api key|pin)\s+(?:is|was|to)\s+)([^\s,;]{4,})')
BASIC = re.compile(r'((?:^|\s)(?:-u|--user)\s+[^\s:]+:)(\S+)')
NAMED = re.compile(r'''(?ix)
    (?P<head>(?<![\w.-])[\w.-]{0,40}?(?:passw(?:or)?d|passphrase|pwd|secret|token|api[_-]?key|private[_-]?key|access[_-]?key|credential)[\w.-]{0,40}
        ["']?[ \t]*(?::=|=>|[:=])[ \t]*)
    (?P<rest>[^\n]*)
''')
LITERAL = re.compile(r'''(?P<prefix>[A-Za-z]{0,2})(?:"(?P<double>[^"\n]*)"|'(?P<single>[^'\n]*)')''')
TYPES = {'str', 'string', 'bytes', 'boolean', 'bool', 'int', 'option', 'optional', 'secretstr', 'none', 'null',
         'true', 'false'}


def redact(text):
    """Hide credential values and keep the surrounding line readable."""
    def keep(value):
        return (not value or value.lower() in TYPES or PLACEHOLDER.search(value)
                or re.fullmatch(r'[\d.,_]+|[A-Z][A-Z0-9_]*', value) is not None)

    def named(found):
        head, rest = found.group('head'), found.group('rest')
        if DESCRIPTIVE.search(re.split(r'''["'\s:=]''', head, maxsplit=1)[0]):
            return head + NAMED.sub(named, rest)
        if LITERAL.search(rest):
            # Hide every string literal after the name, so a default passed to a call is covered too.
            def literal(match):
                value = match.group('double') if match.group('double') is not None else match.group('single')
                quote = '"' if match.group('double') is not None else "'"
                return match.group(0) if keep(value) else f"{match.group('prefix')}{quote}{MASK}{quote}"
            return head + LITERAL.sub(literal, rest)
        value = re.match(r'''["']?([^\s,;]*)''', rest).group(1)
        bare = value.rstrip(')')
        # A line can hold several assignments, so the text after this value is searched again.
        after = len(re.match(r'''["']?[^\s,;]*''', rest).group(0))
        if keep(bare) or (REFERENCE.search(bare) and not rest.startswith(('"', "'"))) or len(bare) < 4:
            return head + rest[:after] + NAMED.sub(named, rest[after:])
        return head + MASK + NAMED.sub(named, rest[after:])

    def specific(found, group):
        whole, value = found.group(0), found.group(group)
        return whole.replace(value, MASK) if value else whole

    text = KEY_BLOCK.sub(lambda found: f'{found.group(1)}\n{MASK}\n{found.group(2)}', text)
    text = HEADER.sub(lambda found: found.group(1) + MASK, text)
    for _, _, pattern, group, check in SPECIFIC:
        text = pattern.sub(lambda found, group=group, check=check:
                           specific(found, group) if check is None or check(found.group(group)) else found.group(0), text)
    text = USERINFO.sub(lambda found: found.group(1) + MASK + '@', text)
    text = OPTION.sub(lambda found: found.group(1) + MASK, text)
    text = BASIC.sub(lambda found: found.group(1) + MASK, text)
    for pattern in (TOOL, QUERY, PHRASE):
        text = pattern.sub(lambda found: found.group(1) + MASK, text)
    return NAMED.sub(named, text)


def short(path):
    home = str(Path.home())
    text = str(path)
    return '~' + text[len(home):] if text == home or text.startswith(home + os.sep) else text
