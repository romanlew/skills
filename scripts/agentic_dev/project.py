"""Read-only project and Git observations. Paths are relative to the project root."""
from collections import Counter
import json
import os
from pathlib import Path
import time

from .checks import fingerprint, recorded
from .display import redact
from .installs import summary
from .reflect import sessions
from .repository import git, project
from .routes import route_gap
from .transcript import PARSERS, loads


def revision(root, ref):
    return git(root, 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}')


def state(root):
    records = iter(git(root, 'status', '--porcelain=v1', '-z', '-uall').split('\0'))
    counts = Counter(staged=0, unstaged=0, untracked=0)
    for row in records:
        if not row:
            continue
        if row.startswith('??'):
            counts['untracked'] += 1
        else:
            counts['staged'] += int(row[0] != ' ')
            counts['unstaged'] += int(row[1] != ' ')
            if 'R' in row[:2] or 'C' in row[:2]:
                next(records)
    return dict(branch=git(root, 'symbolic-ref', '--short', '-q', 'HEAD', optional=True) or 'detached',
                head=git(root, 'rev-parse', '--verify', 'HEAD', optional=True) or 'unborn',
                counts=counts)


SKIP = {'node_modules', 'vendor', 'dist', 'build', 'target', '__pycache__', 'coverage', 'venv'}
INSTRUCTIONS = {'AGENTS.md', 'CLAUDE.md', 'GEMINI.md'}
LANGS = dict(py='Python', js='JavaScript', ts='TypeScript', tsx='TypeScript',
             go='Go', rs='Rust', java='Java', rb='Ruby', php='PHP', sh='Shell')
STACK = {'package.json': 'Node', 'pyproject.toml': 'Python', 'go.mod': 'Go',
         'Cargo.toml': 'Rust', 'Gemfile': 'Ruby', 'pom.xml': 'Java',
         'requirements.txt': 'Python', 'composer.json': 'PHP', 'Makefile': 'Make',
         'pnpm-lock.yaml': 'pnpm', 'yarn.lock': 'Yarn', 'package-lock.json': 'npm'}


def follow_ups(root):
    # Name the report that replaces a native inventory, at the moment an agent would reach for one.
    hints = []
    rows = git(root, 'status', '--porcelain=v1', '-z', '-uall', '--no-renames', optional=True) or ''
    outstanding = sum(1 for row in rows.split('\0') if row)
    if outstanding:
        hints.append(f'agentic changes ({outstanding} outstanding paths) before git status or diff inventories')
    listing = git(root, 'worktree', 'list', '--porcelain', optional=True) or ''
    count = sum(1 for line in listing.splitlines() if line.startswith('worktree '))
    if count > 1:
        hints.append(f'agentic worktrees --base <ref> --attention ({count} worktrees) before git worktree list')
    return hints


def context(args):
    try:
        root = project()
    except (ValueError, FileNotFoundError):
        root, info, hints = Path.cwd(), dict(git='unavailable'), []
    else:
        info, hints = state(root), follow_ups(root)
    hints = hints + summary()[1]
    start = (root / args.path).resolve()
    if not start.is_dir() or not start.is_relative_to(root) or args.depth < 0:
        raise ValueError('Expected a project directory and nonnegative depth')
    instructions, manifests, entries, checks, warnings = [], {}, [], {}, []
    languages = Counter()
    parent = start
    while parent != root:
        parent = parent.parent
        for name in sorted(INSTRUCTIONS):
            path = parent / name
            if path.is_file() and not path.is_symlink():
                instructions.append(str(path.relative_to(root)))
    dirs = []
    for base, children, files in os.walk(start, onerror=lambda e: warnings.append(str(e))):
        folder = Path(base)
        children[:] = sorted(n for n in children if not n.startswith('.') and n not in SKIP
                             and not (folder / n).is_symlink())
        if folder == start:
            dirs = children.copy()
        if len(folder.relative_to(start).parts) >= args.depth:
            children.clear()
        for name in sorted(files):
            path = folder / name
            if path.is_symlink() or not path.is_file():
                continue
            rel = str(path.relative_to(root))
            if name in INSTRUCTIONS:
                instructions.append(rel)
            if name in STACK:
                manifests[rel] = STACK[name]
            lang = LANGS.get(path.suffix[1:])
            if lang:
                languages[lang] += 1
                if path.stem in ('main', 'index', 'app', 'server', '__main__', 'manage'):
                    entries.append(rel)
            if name == 'package.json':
                try:
                    if path.stat().st_size > 1_000_000:
                        raise ValueError()
                    scripts = json.loads(path.read_text()).get('scripts', {})
                    if not isinstance(scripts, dict):
                        raise ValueError()
                    checks[rel] = sorted(k for k in scripts if k.startswith(
                        ('check', 'test', 'lint', 'typecheck', 'build', 'verify')))
                except (ValueError, AttributeError, OSError):
                    warnings.append(f'Could not inspect {rel}')
    ci = root / '.github/workflows'
    workflows = [] if ci.is_symlink() or ci.parent.is_symlink() else sorted(
        str(p.relative_to(root)) for p in ci.glob('*.y*ml') if not p.is_symlink())
    vocabulary = [name for name in ('GLOSSARY.md', 'GLOSSARY-MAP.md', 'CONTEXT.md', 'docs/GLOSSARY.md', 'docs/glossary.md')
                  if (root / name).is_file()]
    decisions = [name for name in ('docs/adr', 'docs/decisions', 'docs/architecture/decisions', 'adr', 'decisions')
                 if (root / name).is_dir()]
    return dict(root=str(root), **info, scope=str(start.relative_to(root)), depth=args.depth, warnings=warnings,
                instructions=instructions, **(dict(glossary=vocabulary) if vocabulary else {}),
                **(dict(decision_records=decisions) if decisions else {}), manifests=manifests, check_scripts=checks, ci=workflows,
                languages=languages, directories=dirs, possible_entries=entries,
                **(dict(next=hints) if hints else {}))


def changes(args):
    root = project()
    path = args.path or args.area or '.'
    if Path(path).is_absolute() or '..' in Path(path).parts:
        raise ValueError('Expected a root-relative path')
    report = dict(root=str(root), **state(root), path=path)
    if args.base:
        base = git(root, 'merge-base', revision(root, args.base), 'HEAD')
        report['merge_base'] = base
        scopes = {'committed': [base, 'HEAD']}
    elif args.staged:
        scopes = {'staged': ['--cached']}
    elif args.untracked:
        scopes = {}
    else:
        scopes = {'staged': ['--cached'], 'unstaged': []}
    if args.summary and not args.base and not args.untracked:
        conflicts = git(root, 'diff', '--no-ext-diff', '--no-textconv',
                        '--name-only', '--diff-filter=U', '-z', '--', path)
        report['conflicts'] = conflicts.count('\0')
    patches = {}
    for label, revisions in scopes.items():
        cmd = ['diff', '--no-ext-diff', '--no-textconv', '--no-color', '-M', *revisions]
        rows = iter(git(root, *cmd, '--numstat', '-z', '--', path).split('\0'))
        stats = []
        destinations = set()
        totals = dict(added=0, removed=0, binary=0)
        for row in rows:
            if not row:
                continue
            added, removed, name = row.split('\t', 2)
            previous = None
            if not name:
                previous, name = next(rows), next(rows)
            if args.summary:
                # An unresolved path can emit a placeholder plus its working diff.
                destinations.add(name)
                if added == '-':
                    totals['binary'] += 1
                else:
                    totals['added'] += int(added)
                    totals['removed'] += int(removed)
                continue
            if previous is not None:
                name = f'{previous} -> {name}'
            delta = 'binary' if added == '-' else f'+{added} -{removed}'
            stats.append(f'{delta} {name}')
        report[label] = dict(files=len(destinations), **totals) if args.summary else stats
        if args.diff:
            patches[label] = redact(git(root, *cmd, '--', path))
    if not args.base and not args.staged:
        paths = git(root, 'ls-files', '-z', '--others', '--exclude-standard', '--', path)
        report['untracked'] = paths.count('\0') if args.summary else list(filter(None, paths.split('\0')))
    if args.diff:
        report['tracked_diff'] = patches
    return report


def summarize_worktrees(rows, base, attention):
    # Only linked worktrees count towards integration with the base.
    totals = Counter(total=len(rows), primary=0, linked=0, in_base=0, not_in_base=0,
                     unknown_ancestry=0, dirty=0, ignored=0, unknown_status=0,
                     locked=0, prunable=0)
    exceptions = []
    for row in rows:
        reasons = []
        if row['primary']:
            totals['primary'] += 1
        else:
            totals['linked'] += 1
            key = {True: 'in_base', False: 'not_in_base', None: 'unknown_ancestry'}[row['ancestor']]
            if key == 'in_base':
                totals[key] += 1
            else:
                reasons.append(key)
        if row['dirty'] is None:
            reasons.append('unknown_status')
        reasons.extend(k for k in ('dirty', 'locked', 'prunable') if row[k])
        totals.update(reasons)
        totals['ignored'] += int(row['ignored'] is True)
        if reasons:
            exceptions.append(dict(path=row['path'], branch=row['branch'], reasons=reasons))
    data = dict(base=base, ownership='unknown', summary=totals, attention_count=len(exceptions))
    if attention:
        data['attention'] = exceptions
    return data


def worktrees(args):
    root = project()
    base = args.base or git(root, 'symbolic-ref', '-q', 'refs/remotes/origin/HEAD', optional=True)
    target = revision(root, base) if base else None
    rows = []
    for block in git(root, 'worktree', 'list', '--porcelain', '-z').split('\0\0'):
        if not block:
            continue
        fields = dict(line.partition(' ')[::2] for line in block.split('\0'))
        path = Path(fields['worktree'])
        head = fields.get('HEAD')
        row = dict(path=str(path), branch=fields.get('branch'), head=head, primary=not rows,
                   current=path == root, locked='locked' in fields, prunable='prunable' in fields,
                   dirty=None, ignored=None, ancestor=None)
        if target and head:
            common = git(root, 'merge-base', head, target, optional=True)
            if common:
                row['ancestor'] = common == head
        if head and path.is_dir() and (path / '.git').exists():
            status = git(path, 'status', '--porcelain', '-z', '--untracked-files=normal',
                         '--ignored', optional=True)
            if status is not None:
                lines = [s for s in status.split('\0') if s]
                row['ignored'] = any(s.startswith('!!') for s in lines)
                row['dirty'] = any(not s.startswith('!!') for s in lines)
        protected = any(row[key] for key in ('primary', 'current', 'locked', 'prunable'))
        row['action'] = ('inspect ownership' if not protected and row['ancestor']
                         and row['dirty'] is False and row['ignored'] is False else 'retain')
        rows.append(row)
    if args.summary or args.attention:
        return summarize_worktrees(rows, base, args.attention)
    return dict(base=base, ownership='unknown', worktrees=rows)


def verification(root):
    """Results of `agentic checks` in this clone, each marked current or stale against the files as they are now."""
    rows, now = recorded(root), fingerprint(root)
    if not rows or not now:
        return 'unknown'
    lines = []
    for row in reversed(rows[-5:]):
        try:
            same = (row['head'], row['state']) == now and not row.get('changed')
            verdict = 'passed' if row['exit'] == 0 else f"failed with exit {int(row['exit'])}"
            lines.append(f"{'current' if same else 'stale'}: {verdict} at {str(row['head'])[:7]} on "
                         f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(row['when']))}: {redact(str(row['command']))}")
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
    return lines or 'unknown'


def session(root):
    """The route of the newest recorded session for this project, with the stages it loaded and those it did not."""
    try:
        listed = sessions(root.resolve(), Path.cwd().resolve())
        if not listed:
            return {}
        _, harness, path = listed[0]
        with path.open(errors='replace') as lines:
            events = PARSERS[harness](lines)
        route = route_gap(events)[0]
        if not route:
            return {}
        loaded = list(dict.fromkeys(name for event in events for name in loads(event)))
        return dict(route=' → '.join(route), loaded=[name for name in route if name in loaded],
                    not_loaded=[name for name in route if name not in loaded] or 'none')
    except Exception:
        return {}  # A session file the reader cannot follow leaves the report without this part.


def handoff(args):
    info = context(args)
    root = Path(info['root'])
    recent = git(root, 'log', '-3', '--format=%h %s', optional=True)
    args.path = info['scope']
    base = args.base
    args.base = None
    data = dict(date=time.strftime('%Y-%m-%d %H:%M'), verification=verification(root), pull_request='unknown',
                instructions=info['instructions'], recent=redact(recent).splitlines() if recent else [],
                **session(root), local=changes(args))
    if base:
        args.base = base
        branch = changes(args)
        data.update(merge_base=branch['merge_base'], committed=branch['committed'])
    return data
