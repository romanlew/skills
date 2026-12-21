"""Judge a shell command: which commands destroy work or bypass a check, and how to read a command line."""
import fnmatch
import os
import posixpath
import re

ALLOW = 'AGENTIC_GUARD_ALLOW'
KEYWORDS = {'if', 'then', 'elif', 'else', 'while', 'until', 'do', '!', '{', '}', 'fi', 'done', 'esac', 'coproc'}
LIMIT = 1_000_000  # Longer text is not read. It needs approval.
UNKNOWN = object()
SYSTEM = {'usr', 'var', 'etc', 'home', 'Users', 'root', 'boot', 'lib', 'lib64', 'bin', 'sbin', 'opt', 'srv', 'mnt', 'media',
          'sys', 'proc', 'dev', 'run', 'Library', 'System', 'Applications'}
WRAPPERS = {'sudo', 'doas', 'command', 'exec', 'nohup', 'time', 'env', 'nice', 'ionice', 'xargs', 'builtin', 'timeout',
            'watch', 'strace', 'ltrace', 'busybox', 'stdbuf', 'setsid', 'chrt', 'flock', 'parallel'}
SHELLS = {'sh', 'bash', 'zsh', 'dash', 'ksh', 'fish'}
GIT_VALUE = {'-C', '-c', '--git-dir', '--work-tree', '--namespace', '--exec-path', '--super-prefix', '--attr-source',
             '--config-env'}
SUB, TEMP = '\x01', '\x02'  # In a word: the output of a command, and the output of mktemp.
ASSIGNMENT = re.compile(r'[A-Za-z_]\w*=.*', re.S)
VARIABLE = re.compile(r'\$(?:(\w+)|\{(\w+)(?::?-([^}]*))?\})')


def _closing(text, start):
    """Index just past the parenthesis that closes the one before `start`. Quotes inside are respected."""
    depth, i, quote = 1, start, ''
    while i < len(text):
        char = text[i]
        if char == '\\' and quote != "'":
            i += 2
            continue
        if quote:
            quote = '' if char == quote else quote
        elif char in '"\'':
            quote = char
        elif char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return len(text)


def scan(text, start=0, inside=0):
    """Split shell text into commands, each a list of words, plus the nested scripts it would run.

    This reads quoting, comments, substitutions, redirections and here-documents the way a shell does, closely
    enough to find the command names and their arguments. It never raises: unreadable text is read as commands.
    With `inside` set it reads the body of a `$(...)` from `start` and stops at the parenthesis that closes it.
    Returns (commands, nested scripts, index after the last character read).
    """
    commands, nested = [], []
    words, word, started, skip = [], [], False, False
    pending, line_start, strings, here_string, open_documents = [], 0, [], False, True
    i, n, depth = start, len(text), 0

    def substituted(at):
        """Read `$(` at index `at`. One reader finds the end, so quotes and here-documents inside cannot mislead."""
        if text.startswith('$((', at) and text.find('))', at) >= 0 and ';' not in text[at:text.find('))', at)]:
            return '0', text.find('))', at) + 2
        end = scan(text, at + 2, inside + 1)[2] if inside < 40 else _closing(text, at + 2)
        closed = end <= n and text[end - 1:end] == ')'
        inner = text[at + 2:end - 1] if closed else text[at + 2:end]
        nested.append(inner)
        plain = re.match(r'\s*(?:command\s+)?mktemp\b[^;&|\n`$]*$', inner)
        return (TEMP if plain else SUB), end

    def end_word():
        nonlocal word, started, skip, here_string
        if word or started:
            if here_string:
                strings.append(''.join(word))
                here_string = False
            elif skip:
                skip = False
            else:
                words.append(''.join(word))
        word, started = [], False

    def end_command():
        nonlocal words, strings
        end_word()
        if words:
            commands.append(words)
            if strings and any(os.path.basename(item) in SHELLS for item in words):
                nested.extend(strings)  # A here-string fed to a shell runs.
        words, strings = [], []

    def substitution(inner):
        nested.append(inner)
        return TEMP if re.match(r'\s*(?:command\s+)?mktemp\b[^;&|\n`$]*$', inner) else SUB

    def backtick(start):
        end = start
        while end < n and text[end] != '`':
            end += 2 if text[end] == '\\' else 1
        return text[start:end], min(end + 1, n)

    def quoted_word(start):
        """Read one possibly quoted word, as used for a here-document delimiter."""
        out, j = [], start
        while j < n and text[j] not in ' \t\r\n;&|()<>':
            if text[j] in '"\'':
                end = text.find(text[j], j + 1)
                end = n if end < 0 else end
                out.append(text[j + 1:end])
                j = end + 1
            else:
                j += 1 if text[j] != '\\' else 2
                out.append(text[j - 1:j])
        return ''.join(out), j

    while i < n:
        char = text[i]
        following = text[i + 1] if i + 1 < n else ''
        if char == '\\':
            if following != '\n':
                word.append(following)
            i += 2
        elif char == "'":
            end = text.find("'", i + 1)
            end = n if end < 0 else end
            word.append(text[i + 1:end])
            started, i = True, end + 1
        elif char == '$' and following == "'":
            end = i + 2
            while end < n and text[end] != "'":
                end += 2 if text[end] == '\\' else 1
            word.append(text[i + 2:end])
            started, i = True, min(end + 1, n)
        elif char == '"':
            started, i = True, i + 1
            while i < n and text[i] != '"':
                if text[i] == '\\' and i + 1 < n:
                    word.append(text[i + 1])
                    i += 2
                elif text.startswith('$(', i):
                    piece, i = substituted(i)
                    word.append(piece)
                elif text[i] == '`':
                    inner, i = backtick(i + 1)
                    word.append(substitution(inner))
                else:
                    word.append(text[i])
                    i += 1
            i += 1
        elif char == '`':
            inner, i = backtick(i + 1)
            word.append(substitution(inner))
        elif char == '$' and following == '(':
            piece, i = substituted(i)
            word.append(piece)
        elif char == '#' and not word and not started:
            end = text.find('\n', i)
            i = n if end < 0 else end
        elif char in ' \t\r':
            end_word()
            i += 1
        elif char == '\n':
            end_command()
            i += 1
            for delimiter, tabs in pending:
                body, j, closed = [], i, False
                while j < n:
                    end = text.find('\n', j)
                    end = n if end < 0 else end
                    line = text[j:end]
                    j = end + 1
                    if (line.lstrip('\t') if tabs else line) == delimiter:
                        closed = True
                        break
                    body.append(line)
                if not closed:
                    open_documents = False  # No end marker follows, so these and later lines are read as commands.
                    break
                if any(os.path.basename(item) in SHELLS for command in commands[line_start:] for item in command):
                    nested.append('\n'.join(body))
                i = j
            pending, line_start = [], len(commands)
        elif char in '<>' or (char == '&' and following == '>'):
            if text.startswith('<<<', i):
                end_word()
                here_string, i = True, i + 3
                continue
            if char == '<' and text.startswith('<<', i) and open_documents:
                end_word()
                j = i + 2
                tabs = text.startswith('-', j)
                j += tabs
                while j < n and text[j] in ' \t':
                    j += 1
                delimiter, j = quoted_word(j)
                if delimiter:
                    pending.append((delimiter, tabs))
                i = j
                continue
            if word and not started and ''.join(word).isdigit():
                word = []  # A file descriptor number in front of a redirection.
            end_word()
            if following == '(' and char in '<>':
                i += 1  # Process substitution: the parenthesis opens a command list.
                continue
            while i < n and text[i] in '<>&|':
                i += 1
            if text[i - 1] == '&':
                while i < n and (text[i].isdigit() or text[i] == '-'):
                    i += 1  # A descriptor copy such as 2>&1 has no file name.
            else:
                skip = True
        elif char in ';&|()':
            end_command()
            i += 1
            if inside and char == '(':
                depth += 1
            elif inside and char == ')':
                if depth == 0:
                    return commands, nested, i
                depth -= 1
        else:
            word.append(char)
            i += 1
    end_command()
    return commands, nested, n + 1


def commands(text, depth=0, state=None):
    """Yield (assignments, words, state) for each simple command, including those in nested shells."""
    found, nested, _ = scan(text)
    state = state if state is not None else dict(values={}, piped=False, cwd=None)
    previous = []
    for words in found:
        words, assignments, piped = list(words), {}, False
        earlier, previous = previous, words
        changed = True
        while changed and words:
            changed = False
            if words[0] in KEYWORDS:
                words.pop(0)
                changed = True
            elif words[0] == 'function':
                del words[:2]
                changed = True
            elif re.fullmatch(r'[A-Za-z_]\w*\+=.*', words[0], re.S):
                state['values'].pop(words.pop(0).split('+=', 1)[0], None)  # The value is no longer the literal one.
                changed = True
            elif ASSIGNMENT.fullmatch(words[0]):
                name, value = words.pop(0).split('=', 1)
                assignments[name] = value
                changed = True
            elif os.path.basename(words[0]) in WRAPPERS:
                piped = piped or os.path.basename(words[0]) in ('xargs', 'parallel')
                words.pop(0)
                # Wrapper options can take values. Jump to the command they run when it is one the guard judges.
                jump = next((index for index, item in enumerate(words) if _judged(item)), None)
                if jump is not None:
                    del words[:jump]
                else:
                    while words and (words[0].startswith('-') or words[0].isdigit()):
                        words.pop(0)
                changed = True
        if not words:
            for name, value in assignments.items():
                state['values'][name] = [value]
            continue
        if words[0] == 'for' and len(words) > 3 and words[2] == 'in':
            state['values'][words[1]] = words[3:]
            continue
        if words[0] in ('read', 'unset', 'mapfile', 'readarray'):
            for item in words[1:]:
                state['values'].pop(item, None)
        if words[0] in ('cd', 'pushd', 'popd'):
            # A later relative path is judged from the folder this command enters.
            target = next((item for item in words[1:] if not item.startswith('-') or item == '-'), '~')
            resolved = None if words[0] == 'popd' or target == '-' else expand(target, state['values'])
            base = state['cwd']
            if not resolved or len(resolved) != 1 or TEMP in resolved[0] or base is UNKNOWN:
                state['cwd'] = UNKNOWN
            else:
                state['cwd'] = resolved[0] if resolved[0].startswith(('/', '~')) else posixpath.join(base or '.', resolved[0])
            continue
        yield assignments, words, dict(state, piped=piped)
        if depth >= 4:
            continue
        name = os.path.basename(words[0])
        if name in SHELLS:
            index = next((i for i, item in enumerate(words) if re.fullmatch(r'-[A-Za-z]*c[A-Za-z]*', item)), None)
            rest = [item for item in words[index + 1:] if item != '--'] if index is not None else []
            if rest:
                yield from commands(rest[0], depth + 1, state)
            elif index is None and earlier and os.path.basename(earlier[0]) in ('echo', 'printf'):
                yield from commands(' '.join(earlier[1:]), depth + 1, state)  # Text piped into a shell runs.
        elif name == 'eval':
            yield from commands(' '.join(words[1:]), depth + 1, state)
        elif name == 'git':
            # Git runs other commands for these forms.
            sub, arguments = git_parts(words)
            for index, item in enumerate(words):
                if item in ('-c', '--config-env') and '=!' in ''.join(words[index + 1:index + 2]):
                    yield from commands(words[index + 1].split('=!', 1)[1], depth + 1, state)
            if sub == 'submodule' and 'foreach' in arguments:
                yield from commands(' '.join(arguments[arguments.index('foreach') + 1:]), depth + 1, state)
            elif sub == 'bisect' and arguments[:1] == ['run']:
                yield from commands(' '.join(arguments[1:]), depth + 1, state)
            elif sub == 'rebase':
                for index, item in enumerate(arguments):
                    if item in ('-x', '--exec') and index + 1 < len(arguments):
                        yield from commands(arguments[index + 1], depth + 1, state)
                    elif item.startswith('--exec='):
                        yield from commands(item[7:], depth + 1, state)
    if depth < 4:
        for script in nested:
            yield from commands(script, depth + 1, state)


def _judged(word):
    name = os.path.basename(word)
    return name in SHELLS or name in WRAPPERS or name in ('git', 'rm', 'eval', 'dd', 'shred', 'git-filter-repo') \
        or name.startswith('mkfs')


def simple_commands(text):
    """Yield (assignments, words) for every simple command in the text, nested shells included."""
    for assignments, words, _ in commands(text):
        yield assignments, words


def git_parts(words):
    """Return (subcommand, arguments) of a git invocation, skipping global options."""
    rest = words[1:]
    while rest and rest[0].startswith('-'):
        rest = rest[2:] if rest[0] in GIT_VALUE else rest[1:]
    return (rest[0], rest[1:]) if rest else ('', [])


def folder(words, state):
    """The folder a git command runs in, or None when the text does not tell."""
    place = state.get('cwd')
    if place is UNKNOWN:
        return None
    place = os.path.expanduser(place) if place else state.get('base') or '.'
    place = posixpath.join(state.get('base') or '.', place)
    rest = words[1:]
    while rest and rest[0].startswith('-'):
        if rest[0].split('=', 1)[0] in ('--git-dir', '--work-tree'):
            return None
        if rest[0] == '-C' and len(rest) > 1:
            if '$' in rest[1] or '`' in rest[1]:
                return None
            place = posixpath.join(place, os.path.expanduser(rest[1]))
        rest = rest[2:] if rest[0] in ('-C', '-c', '--git-dir', '--work-tree', '--namespace', '--exec-path') else rest[1:]
    return posixpath.normpath(place)


def flags(arguments):
    """Short flags are expanded, so -fd counts as -f and -d."""
    found = set()
    for word in arguments:
        if word == '--':
            break
        if word.startswith('--'):
            found.add(word.split('=', 1)[0])
        elif word.startswith('-') and len(word) > 1:
            found.update('-' + letter for letter in word[1:])
    return found


def given(has, *names):
    """True when one of the options is present. Git accepts a long option cut short, so a prefix counts."""
    return any(name in has or (name.startswith('--') and any(flag.startswith('--') and len(flag) > 2 and name.startswith(flag)
                                                             for flag in has)) for name in names)


def operands(arguments):
    return [word for word in arguments if not word.startswith('-')]


def git_rule(words):
    sub, arguments = git_parts(words)
    has, plain = flags(arguments), operands(arguments)
    before = words[1:len(words) - len(arguments) - 1]
    if sub == 'push' and not given(has, '--dry-run', '-n'):
        lease = any(flag.startswith('--force-with-lease') for flag in has)
        if given(has, '--force', '-f', '--mirror') or (not lease and any(word.startswith('+') for word in plain)):
            return 'force-push', 'rewrites history on the remote'
        if given(has, '--no-verify') or any('hookspath' in word.lower() for word in before):
            return 'push-no-verify', 'skips the push guard that scans for credentials'
        if given(has, '--delete', '-d', '--prune') or any(word.startswith(':') for word in plain):
            return 'delete-remote-ref', 'deletes a branch or tag on the remote'
    if sub == 'reset' and given(has, '--hard'):
        return 'reset-hard', 'discards uncommitted changes'
    forced = given(has, '-f', '--force') or any('requireforce=false' in word.lower() for word in before)
    if sub == 'clean' and forced and not given(has, '-n', '--dry-run'):
        return 'clean', 'deletes untracked files'
    if sub == 'branch' and ('-D' in has or (given(has, '--delete', '-d') and given(has, '--force', '-f'))):
        return 'branch-delete', 'deletes a branch whether or not it was merged'
    if sub in ('checkout', 'restore', 'rm'):
        split = arguments.index('--') if '--' in arguments else None
        paths = arguments if split is None else arguments[split + 1:]
        targets = [word for word in paths if word in ('.', '*', './', '..', '**') or word.endswith(('/.', '/'))
                   or word.startswith((':/', ':(top', '../'))]
        if sub != 'rm' and split is not None:
            targets += [word for word in paths if SUB in word]  # Paths that a command lists, after `--`.
        if sub == 'rm':
            if targets and given(has, '-f', '--force') and not given(has, '--cached', '-n', '--dry-run'):
                return 'discard-all', 'deletes every tracked file under a folder, modified ones included'
            return None
        worktree = sub == 'checkout' or given(has, '--worktree', '-W') or not given(has, '--staged', '-S')
        choosing = given(has, '-b', '-B', '--orphan', '-p', '--patch', '--ours', '--theirs')
        if targets and worktree and not choosing:
            return 'discard-all', 'discards every uncommitted change under a folder'
        if sub == 'checkout' and given(has, '-f', '--force'):
            return 'discard-all', 'discards uncommitted changes while switching'
    if sub == 'switch' and given(has, '--discard-changes', '-f', '--force'):
        return 'discard-all', 'discards uncommitted changes while switching'
    if (sub == 'checkout-index' and given(has, '-f', '--force')) or (sub == 'read-tree' and given(has, '--reset')):
        return 'discard-all', 'overwrites uncommitted changes from the index'
    if sub == 'stash' and plain[:1] and plain[0] in ('drop', 'clear'):
        return 'stash-drop', 'deletes stashed work'
    if sub == 'worktree' and plain[:1] == ['remove'] and given(has, '--force', '-f'):
        return 'worktree-remove', 'removes a worktree that still has changes'
    if sub in ('filter-branch', 'filter-repo') or (sub == 'reflog' and plain[:1] and plain[0] in ('expire', 'delete')) \
            or (sub == 'update-ref' and '-d' in has) or (sub == 'gc' and given(has, '--prune')) \
            or (sub == 'rebase' and given(has, '--root')):
        return 'rewrite-history', 'rewrites or deletes repository history'
    return None


def expand(target, values):
    """Replace variables whose value this same command set. None means a part stays unknown until it runs."""
    if len(target) > 4096:
        return None
    # One level of {a,b} alternatives.
    brace = re.search(r'\{([^{}]*,[^{}]*)\}', target)
    if brace:
        merged = []
        for option in brace.group(1).split(',')[:32]:
            part = expand(target[:brace.start()] + option + target[brace.end():], values)
            if part is None:
                return None
            merged += part
        return merged
    results = ['']
    position = 0
    for found in VARIABLE.finditer(target):
        name, default = found.group(1) or found.group(2), found.group(3)
        if name in values:
            options = values[name]
        elif name == 'HOME':
            options = ['~']
        elif name == 'TMPDIR':
            options = ['/tmp/tmpdir']
        elif name == 'PWD':
            options = ['.']
        elif default is not None:
            options = [default]
        else:
            return None
        literal = target[position:found.start()]
        results = [head + literal + option for head in results for option in options][:64]
        position = found.end()
    results = [head + target[position:] for head in results]
    return None if any('$' in item or SUB in item or '`' in item for item in results) else results


def path_reason(target, cwd=None, base=None):
    """Why removing this resolved path needs approval, or None.

    `base` is the folder the command starts in and `cwd` the folder an earlier `cd` on the same line entered.
    """
    home, here = os.path.expanduser('~').rstrip('/') or '/', base or '/'
    if TEMP in target:
        return 'leaves the temporary directory' if '..' in target.split('/') else None

    def absolute(path, start):
        if path in ('~+', '~-'):
            path = '.'
        if path == '~' or path.startswith('~/'):
            path = home + path[1:]
        elif path.startswith('~'):
            return None
        return '/' + posixpath.normpath(posixpath.join(start, path)).lstrip('/')

    inside = (absolute(cwd, here) or here) if cwd else here

    def literal(part):
        return re.sub(r'[*?!^,.\[\]{}]', '', part)

    parts = target.split('/')
    wild = [index for index, part in enumerate(parts) if re.search(r'[*?\[]', part)]
    if any(part.startswith('.') and fnmatch.fnmatchcase('.git', part) for part in parts) or '.git' in parts:
        return 'removes repository data'
    pattern = None
    if wild:
        pattern = absolute(target, inside)
        if wild[-1] == len(parts) - 1 - (parts[-1] == '') and not literal(parts[wild[-1]]):
            target = '/'.join(parts[:wild[-1]]) or ('/' if target.startswith('/') else '.')  # Every entry goes.
        else:
            target = '/'.join('entry' if index in wild else part for index, part in enumerate(parts))
    path = absolute(target, inside)
    if path is None:
        return 'removes a home directory'
    if cwd is None and not target.startswith(('/', '~')) and posixpath.normpath(target).split('/')[0] == '..':
        return 'removes a folder outside the current directory'
    above, started = {inside, here, home}, {here}
    for folder in (inside, here):
        while folder not in ('/', ''):
            folder = posixpath.dirname(folder)
            above.add(folder)
            if folder != inside:
                started.add(folder)
    if pattern and any(fnmatch.fnmatchcase(folder, pattern.rstrip('/')) for folder in above):
        return 'matches the current directory, a folder above it or the home directory'
    scratch = path.startswith(('/tmp/', '/var/tmp/', '/dev/shm/'))
    # A scratch folder entered by `cd` on the same line may go. The starting folder and a home there stay guarded.
    if path in above - {home} and not (scratch and path not in started):
        return 'removes the current directory or a folder above it'
    if path == home or (path.startswith(home + '/') and path.count('/') == home.count('/') + 1):
        return 'removes the home directory or a top-level folder in it'
    if scratch:
        return None
    if path.count('/') <= 1 or (path.count('/') == 2 and path.split('/')[1] in SYSTEM):
        return 'removes a top-level system folder'
    return None


def remove_rule(words, state):
    has, targets = flags(words[1:]), operands(words[1:])
    if not given(has, '-r', '-R', '--recursive'):
        return None
    if state.get('piped'):
        return 'remove-unresolved', 'removes paths that are only known when the command runs'
    for target in targets:
        resolved = expand(target, state['values']) if TEMP not in target.replace(TEMP, '', 1) else None
        if resolved is None:
            return 'remove-unresolved', 'removes a path that is only known when the command runs'
        for path in resolved:
            if state.get('cwd') is UNKNOWN and not path.startswith(('/', '~')) and TEMP not in path:
                return 'remove-unresolved', 'removes a relative path after a change to a folder that is only known at run time'
            reason = path_reason(path, None if state.get('cwd') is UNKNOWN else state.get('cwd'), state.get('base'))
            if reason:
                return 'remove-tree', f'{reason} ({show(target)})'
    return None


def show(text):
    return text.replace(SUB, '$(…)').replace(TEMP, '$(mktemp)')


def names(value):
    return {name.strip() for name in (value or '').split(',') if name.strip()}


def check(text, cwd=None):
    """Return a list of (rule, reason, command) for everything in the text that needs approval.

    `cwd` is the folder the command starts in. The override is read from the command text only, never from the
    environment, so no setting can switch the guard off silently.
    """
    if len(text) > LIMIT:
        return [('too-long', 'is too long to read', text[:60])]
    try:
        base = cwd or os.getcwd()
    except OSError:
        base = '/'
    found = []
    # An override at the very start of the text covers every command in it. Elsewhere it covers its own command.
    lead = re.match(rf'\s*{ALLOW}=([\w,-]+)\s', text)
    line = names(lead.group(1)) if lead else set()
    for assignments, words, state in commands(text, state=dict(values={}, piped=False, cwd=None, base=base)):
        allowed = line | names(assignments.get(ALLOW))
        name = os.path.basename(words[0])
        hit = None
        if name == 'git':
            hit = git_rule(words)
        elif name == 'git-filter-repo':
            hit = 'rewrite-history', 'rewrites or deletes repository history'
        elif name == 'rm':
            hit = remove_rule(words, state)
        elif name in ('mkfs', 'shred') or name.startswith('mkfs.'):
            hit = 'overwrite-device', 'overwrites a disk or file beyond recovery'
        elif name == 'dd':
            device = next((word[3:] for word in words if word.startswith('of=/dev/')), '')
            if device and not re.match(r'/dev/(?:null|zero|stdout|stderr|tty|fd/|shm/)', device):
                hit = 'overwrite-device', 'overwrites a disk beyond recovery'
        if hit and hit[0] not in allowed and 'all' not in allowed:
            found.append((hit[0], hit[1], show(' '.join(words))[:160]))
    return found


def message(found):
    lines = [f'Stopped by the agentic-dev command guard: `{command}` {reason} ({rule}).' for rule, reason, command in found]
    rules = ','.join(sorted({rule for rule, _, _ in found}))
    lines.append('Ask the user first and name what would be lost. Only after they approve this exact command, rerun it '
                 f'with {ALLOW}={rules} at the very start of the command line. Never add that prefix on your own decision.')
    return '\n'.join(lines)
