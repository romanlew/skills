"""Check documentation against the writing standard: patterns a script can decide, links and glossary terms."""
from argparse import Namespace
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote

from .repository import git
from .secrets import collect

SUFFIXES = ('.md', '.mdx', '.markdown', '.rst')
GLOSSARIES = ('GLOSSARY.md', 'docs/GLOSSARY.md', 'docs/glossary.md', 'CONTEXT.md')  # The first one found is read.
ALLOW = re.compile(r'prose:allow')
FILLER = re.compile(r"(?i)\b(in order to|it is (?:important|worth) (?:to note|noting) that|it's worth noting|please note that|"
                    r"as (?:previously )?mentioned(?: above| earlier)?|needless to say|at the end of the day|"
                    r"when it comes to|in today's|plays a (?:key|crucial|vital) role)\b")
VOCABULARY = re.compile(r'(?i)\b(delve[sd]?|utili[sz]e[sd]?|utili[sz]ing|leverag(?:e[sd]?|ing)|seamless(?:ly)?|robust(?:ly|ness)?|'
                        r'crucial(?:ly)?|pivotal|showcas(?:e[sd]?|ing)|testament|underscor(?:e[sd]?|ing)|foster(?:s|ed|ing)?|'
                        r'vibrant|tapestry|game[- ]chang(?:er|ing)|cutting[- ]edge|state[- ]of[- ]the[- ]art|effortless(?:ly)?|'
                        r'empower(?:s|ed|ing)?|supercharg(?:e[sd]?|ing)|holistic(?:ally)?|synerg(?:y|ies)|paradigms?|flywheels?|north stars?)\b')
CHATBOT = re.compile(r"(?i)\b(i hope this helps|let me know if|feel free to|great question|happy to help|"
                     r"as an ai\b|certainly!|absolutely!)")
CONTRAST = re.compile(r"(?i)\b(?:not (?:just|only|merely)\b[^.!?\n]{2,80}?\bbut(?: also)?\b|it'?s not (?:about )?[^.!?\n]{2,60}?[,;] it'?s\b)")
VERB = re.compile(r'(?i)\b(serves? as|served as|serving as|stands? as|boast(?:s|ed|ing)?)\b')
SOURCE = re.compile(r'(?i)\b(?:(?:experts|studies|research|many (?:people|developers|users|teams)|some) '
                    r'(?:say|says|believe|agree|show|shows|suggest|suggests|think)|it is (?:widely|generally|commonly) '
                    r'(?:known|believed|accepted|agreed))\b')
QUOTES = re.compile(r'[\u201c\u201d\u2018\u2019]')
# A short uppercase name such as ADR or WP01. Words a developer reads without help, and status words, are left out.
ABBREVIATION = re.compile(r'(?<![\w./-])([A-Z]{2,5}[0-9]{0,3}s?)(?![\w./-]|\.[a-z])')
KNOWN = set('API APIs CLI CI CSS CSV DNS GUI HTML HTTP HTTPS ID IDs IDE JSON JWT LLM OK OS PDF PNG SDK SHA SQL SSH SSO TLS '
            'TOML UI URL URLs USB UTC UX XML YAML AI CPU GPU RAM GB MB KB PASS FAIL SKIPPED NOT TODO FIXME README UTF '
            'MIT GNU GPL AND OR HEAD PATH'.split())
EASY = re.compile(r'(?i)\b(simply|just|easily|obviously|of course|quickly)\b')
# Any em dash between words, and an en dash used as one. An en dash in a range such as 500–800, or a dash alone in a
# table cell, stays.
DASH = re.compile(r'(?<!\| )—(?! \|)|\s–\s|[A-Za-z]–[A-Za-z]')
CONNECTOR = re.compile(r'(?:^|[.!?]\s+|^\s*(?:[-*]|\d+\.)\s+)((?:Moreover|Furthermore|Additionally|Notably|Importantly|Ultimately|'
                       r'Overall|Essentially|In (?:conclusion|summary|essence)|That said),)')
NUMBER = (r'(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|'
          r'eighteen|nineteen|twenty|\d{1,4})')
COUNT = re.compile(rf'(?i)\b(?:all|the) {NUMBER} (skills|workflows|commands|tests|files|guides|rules|checks|scenarios|'
                   r'stages|sections|options|modules|endpoints|pages)\b')
TARGET = r'((?:[^()\s]|\([^()\s]*\))+)'  # One level of parentheses may be part of a file name.
LINK = re.compile(rf'(?<![\w!\]])\[[^\]\n]*\]\({TARGET}(?:\s+"[^"]*")?\)|!\[[^\]\n]*\]\({TARGET}\)')
HERE = re.compile(r'(?i)\[(?:here|this|click here|link|this link|this page)\]\(')
SENTENCE = re.compile(r'[^.!?]+[.!?]+(?=\s|$)|[^.!?]+$')
WORD = re.compile(r"[A-Za-z0-9][\w'’-]*")
STEP = re.compile(r'^\s*(?:\d+[.)]|[-*])\s')
SPAN = re.compile(r'(?<!`)`([^`\n]+)`(?!`)')
PATH = re.compile(r'\.?[\w.-]+(?:/[\w.-]+)+/?')  # A relative path with a slash and no placeholder.
CLI = re.compile(r'agentic\s+([a-z][\w-]*)((?:\s+\S+)*)')
LIMIT = 40

RULES = dict(
    link='The link target does not exist.',
    glossary='The glossary names another word for this.',
    chatbot='A phrase from a chat reply. Delete it.',
    vocabulary='Use the plain word, or say what the thing does.',
    filler='Filler. Delete it or shorten it.',
    contrast='State the point without the "not X but Y" frame.',
    dash='A dash joins two thoughts. Use a period, a comma or a bold label with a period.',
    connector='A connector that carries no fact. Start with the point.',
    abbreviation='Spell it out at its first use, as in "decision record (ADR)".',
    verb='Write "is" or "has" for this verb.',
    source='Name the source or drop the claim.',
    quotes='Use straight quotes.',
    easy='In a step this word judges the reader. Delete it.',
    count='A written count goes stale. Drop the number or generate it.',
    command='This CLI has no such command or option.',
    path='No file at this path, although its first folder exists.',
    link_text='Link text says where the link goes.',
    long=f'More than {LIMIT} words. Split the sentence.',
    heading='Use sentence case for a heading.',
)
FIX = ('link', 'glossary', 'chatbot', 'command')


def glossary(root):
    """Words the project's glossary lists to avoid, each with the term to use. Reads `_Avoid_:` lines."""
    avoid = {}
    for name in GLOSSARIES:
        path = Path(root, name)
        if not path.is_file() or path.is_symlink():
            continue
        term = None
        for line in path.read_text(errors='replace').split('\n'):
            head = re.match(r'\s*(?:[-*]\s+)?\*\*([^*]+?)\*\*', line) or re.match(r'#{2,6}\s+(.+?)\s*$', line)
            if head:
                term = head.group(1).strip(' :')
            found = re.match(r'(?i)[\s>*_-]*avoid[_*]*\s*:[_*\s]*(.+)$', line)
            if found and term:
                for word in re.split(r'[,;]', found.group(1)):
                    word = word.strip(' ._*`"\'')
                    if len(word) > 2 and word.lower() != term.lower():
                        avoid[word.lower()] = term
        return name, avoid
    return None, {}


def plain(line):
    """The prose of a line: code spans, link targets, URLs and HTML are blanked so positions stay."""
    line = re.sub(r'`[^`]*`', lambda found: ' ' * len(found.group(0)), line)
    line = re.sub(r'\]\([^)]*\)', lambda found: ']' + ' ' * (len(found.group(0)) - 1), line)
    line = re.sub(r'https?://\S+|<[^>]+>', lambda found: ' ' * len(found.group(0)), line)
    return line


def spans(root, folder, line, cli):
    """Yield (rule, excerpt) for code spans that name a missing file or an unknown command or option of this CLI."""
    for found in SPAN.finditer(line):
        text = found.group(1).strip()
        if PATH.fullmatch(text):
            first = text.split('/')[0]
            homes = [base for base in dict.fromkeys((folder, Path(root))) if first not in ('.', '..') and (base / first).is_dir()]
            if homes and not any((base / text).exists() for base in homes):
                yield 'path', text
        call = CLI.fullmatch(text) if cli else None
        if call and call.group(1) != 'resolve':  # resolve forwards to another parser.
            name, rest = call.group(1), call.group(2).split()
            if name not in cli:
                yield 'command', f'agentic {name}'
                continue
            for word in rest[:rest.index('--')] if '--' in rest else rest:
                option = word.split('=', 1)[0]
                if re.fullmatch(r'--[a-z][\w-]*', option) and option not in cli[name]:
                    yield 'command', f'agentic {name} {option}'


def check_file(root, name, avoid, content=None, cli=None):
    """Yield (line number, rule, excerpt) for one document. `content` replaces the file on disk when given.

    `cli` maps each command of this CLI to its options. Without it, commands in code font are not checked.
    """
    path = Path(root, name)
    lines = (path.read_text(errors='replace') if content is None else content).replace('\r\n', '\n').split('\n')
    fence = ''
    front = lines[:1] == ['---'] and '---' in [line.strip() for line in lines[1:]]
    terms = sorted({term.lower() for term in avoid.values()}, key=len, reverse=True)
    words = '|'.join(re.escape(word) for word in sorted(avoid, key=len, reverse=True))
    listed = re.compile(rf'(?i)(?<![\w-])({words})(?:e?s)?(?![\w-])') if avoid else None
    is_glossary = name in GLOSSARIES
    first, explained = {}, set()
    paragraph, start = [], 0

    def sentences():
        text = ' '.join(paragraph)
        for sentence in SENTENCE.findall(text):
            if len(WORD.findall(sentence)) > LIMIT:
                yield start, 'long', ' '.join(sentence.split()).lstrip('*_ ,.:')[:70]

    for index, raw in enumerate(lines + ['']):
        number = index + 1
        if front:
            front = index == 0 or raw.strip() != '---'
            continue
        marker = re.match(r'\s*(`{3,}|~{3,})', raw)
        if marker and (not fence or (marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence)
                                     and not raw.strip().strip('`~'))):
            # A block ends only on the marker that opened it, at least as long and with nothing after it.
            fence = '' if fence else marker.group(1)
            yield from sentences()
            paragraph = []
            continue
        if fence or len(raw) > 5000 or raw.startswith('    ') and not STEP.match(raw.lstrip()) and not paragraph:
            continue
        visible = re.sub(r'<!--.*?-->', '', re.sub(r'(`+).*?\1', '', raw))
        for found in LINK.finditer(visible):
            target = (found.group(1) or found.group(2)).strip('<>')
            if re.match(r'(?i)[a-z][a-z0-9+.-]*:|#|/|\{|\$|<', target) or ALLOW.search(raw):
                continue
            file = unquote(target.split('#', 1)[0].split('?', 1)[0])
            if file and not (path.parent / file).exists() and not (path.parent / target.split('#', 1)[0]).exists():
                yield number, 'link', target
        if not ALLOW.search(raw):
            for rule, excerpt in spans(root, path.parent, re.sub(r'<!--.*?-->', '', raw), cli):
                yield number, rule, excerpt
        text = plain(raw)
        table = text.lstrip().startswith('|')
        if not text.strip() or table or text.lstrip().startswith(('#', '>')) or STEP.match(text):
            yield from sentences()
            paragraph = []
        if text.strip() and not table and not text.lstrip().startswith('#'):
            if not paragraph:
                start = number
            paragraph.append(re.sub(r'^\s*(?:\d+[.)]|[-*>])\s+', '', text))
        for found in ABBREVIATION.finditer(text):
            short = found.group(1)
            # Spelled out next to it, as in "decision record (ADR)" or "ADR (architecture decision record)".
            if text[max(0, found.start() - 1):found.start()] == '(' or text[found.end():found.end() + 2] == ' (':
                explained.add(short)
            elif short not in KNOWN and short.rstrip('s') not in KNOWN and not ALLOW.search(raw):
                first.setdefault(short, number)
        if ALLOW.search(raw) or not text.strip():
            continue
        for rule, pattern in (('chatbot', CHATBOT), ('vocabulary', VOCABULARY), ('filler', FILLER), ('contrast', CONTRAST),
                              ('dash', DASH), ('connector', CONNECTOR), ('verb', VERB), ('source', SOURCE), ('quotes', QUOTES), ('count', COUNT), ('link_text', HERE)):
            found = pattern.search(raw if rule == 'link_text' else text)
            if found:
                yield number, rule, found.group(0)
        if STEP.match(text) and re.match(r'\s*\d', text):
            found = EASY.search(text)
            if found:
                yield number, 'easy', found.group(0)
        heading = re.match(r'#{1,6}\s+(.+?)\s*#*$', text)
        if heading:
            title = [word for word in WORD.findall(heading.group(1)) if len(word) > 3]
            if len(title) >= 3 and all(word[0].isupper() and not word.isupper() for word in title):
                yield number, 'heading', heading.group(1)[:60]
        if listed and not is_glossary:
            # A word inside the preferred term itself, such as "guide" in "skill guide", is the term.
            masked = text
            for term in terms:
                masked = re.sub(re.escape(term), lambda found: ' ' * len(found.group(0)), masked, flags=re.I)
            found = listed.search(masked)
            term = avoid.get(found.group(1).lower()) if found else None
            if term:
                yield number, 'glossary', f'{found.group(0)} → {term}'
    yield from sentences()
    if not is_glossary:
        for short, number in first.items():
            if short not in explained and short.rstrip('s') not in explained:
                yield number, 'abbreviation', short


def prose(args):

    top = git('.', 'rev-parse', '--show-toplevel', optional=True)
    root = Path(top or Path.cwd())
    if not top and not args.paths:
        raise ValueError('This folder is no Git repository. Name the files or folders to check.')
    source, avoid = glossary(root)
    wanted, revision = None, None
    if args.paths:
        names, scope = [], 'named files'
        for item in args.paths:
            path = Path(item).resolve()
            found = sorted(p for p in path.rglob('*') if p.suffix.lower() in SUFFIXES and '.git' not in p.parts) \
                if path.is_dir() else [path]
            if not path.exists():
                raise ValueError(f'No file at {item}')
            names += [str(p.relative_to(root)) if p.is_relative_to(root) else str(p) for p in found]
    elif args.all:
        scope = 'all tracked files'
        names = [name for name in (git(root, 'ls-files', '-z') or '').split('\0') if name]
    else:
        # Only lines this change adds are judged, so older text never blocks an unrelated edit.
        scope, rows = collect(root, Namespace(all=False, staged=args.staged, base=args.base, range=None), [])
        # Line numbers come from the index or the commits, so the text is read from there too.
        revision = '' if args.staged else 'HEAD' if args.base else None
        wanted = {}
        for _, name, number, text in rows:
            if name:
                wanted.setdefault(name, set())
                if text is not None:
                    wanted[name].add(number)
        names = list(wanted)
    def stored(name):
        done = subprocess.run(['git', '-C', str(root), 'show', f'{revision}:{name}'], capture_output=True)
        return done.stdout.decode(errors='replace') if done.returncode == 0 else None

    names = [name for name in dict.fromkeys(names) if name.lower().endswith(SUFFIXES)]
    texts = {name: stored(name) for name in names} if revision is not None else {}
    names = [name for name in names if texts.get(name) is not None
             or (revision is None and Path(root, name).is_file() and not Path(root, name).is_symlink())]
    findings = []
    for name in names:
        for number, rule, excerpt in check_file(root, name, avoid, texts.get(name), getattr(args, 'cli', None)):
            if wanted is None or number in wanted[name] or (rule == 'long' and any(
                    number <= line < number + 8 for line in wanted[name])):
                findings.append((rule not in FIX, name, number, rule, excerpt))
    findings.sort()
    fix = [row for row in findings if not row[0]]
    notes = [row for row in findings if row[0]]
    failed = bool(fix) or (args.fail_on == 'note' and bool(notes))

    def shown(rows):
        return [f'{name}:{number} {rule}: {excerpt}' for _, name, number, rule, excerpt in rows]

    used = sorted({row[3] for row in findings})
    return dict(verdict='fix' if fix else 'notes' if notes else 'clean', scope=scope, files=len(names),
                glossary=f'{source} ({len(avoid)} words to avoid)' if source else 'none found',
                **(dict(fix=shown(fix)) if fix else {}), **(dict(notes=shown(notes)) if notes else {}),
                **(dict(rules=[f'{rule}: {RULES[rule]}' for rule in used]) if used else {}),
                **(dict(next='Correct each fix. Weigh each note: rewrite, or keep it when the text is better as it is. '
                             'A line that holds prose:allow is skipped.') if findings else {}),
                exit=int(failed))
