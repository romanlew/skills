"""Compare user-level installations of this stack with the checkout and bring them up to date."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys
import time

from .display import short
from .hooks import failure_summary, guard
from .inventory import PACKAGES, ROOT, fingerprint, inventory, leftovers, retired
from .repository import identity, placeholder

sys.path.insert(0, str(ROOT / 'scripts'))
import install_tools  # noqa: E402


def tree(folder):
    """Content hashes by relative path, so two copies compare without regard to metadata."""
    found = {}
    for path in sorted(folder.rglob('*')):
        if path.is_file():
            found[path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def candidates():
    """Every place a harness on this machine reads user-level skills and instructions from."""
    home, places = Path.home(), {}
    claude = [Path(os.environ['CLAUDE_CONFIG_DIR'])] if os.environ.get('CLAUDE_CONFIG_DIR') else []
    claude += sorted(path for path in home.glob('.claude*') if path.is_dir())
    for folder in claude:
        if folder.is_absolute() and ((folder / 'skills').is_dir() or (folder / 'CLAUDE.md').is_file()):
            places.setdefault(folder.resolve(), (folder / 'skills', folder / 'CLAUDE.md'))
    codex = Path(os.environ.get('CODEX_HOME') or home / '.codex')
    override = codex / 'AGENTS.override.md'
    instructions = override if override.is_file() and override.read_text(errors='replace').strip() else codex / 'AGENTS.md'
    if (home / '.agents/skills').is_dir() or instructions.is_file():
        places.setdefault(codex.resolve(), (home / '.agents/skills', instructions))
    return [(folder, skills, page) for folder, (skills, page) in places.items()]


def block_state(page):
    if not page.is_file():
        return 'absent'
    try:
        text = page.read_bytes().decode()
        if install_tools.START not in text and install_tools.END not in text:
            return 'absent'
        return 'current' if install_tools.updated(page) == text else 'outdated'
    except (OSError, ValueError, UnicodeDecodeError):
        return 'unreadable'


# Description fingerprints from retired.txt before these names returned.
# A personal replacement may have been installed while the name was free.
RESTORED = {
    'debug': {'d02498e99c9a', '62757ff4c5f6', '33da582a5032'},
    'implement': {'a407f20cd585'},
    'review': {'3ce29c7703b3'},
    'tdd': {'ee9576e99ab7'},
    'verify': {'1c0dc437176b'},
}


def personal_copy(skills, name):
    if name not in RESTORED:
        return False
    target = skills / name
    if not target.exists():
        return False
    known = RESTORED[name] | {fingerprint(PACKAGES / name / 'SKILL.md')}
    return fingerprint(target / 'SKILL.md') not in known


def inspect():
    names = [item['name'] for item in inventory()[0]]
    source = {name: tree(PACKAGES / name) for name in names}
    rows = []
    for folder, skills, page in candidates():
        present = [name for name in names if (skills / name / 'SKILL.md').is_file()]
        outdated = [name for name in present if tree(skills / name) != source[name]]
        block = block_state(page)
        # Another product may ship skills with the same names. Half the stack counts as this stack only with
        # its instruction block or at least one byte-identical skill beside it.
        installed = len(present) * 2 >= len(names) and (block != 'absent' or len(outdated) < len(present))
        # A retired name counts only inside an installation of this stack and with a description it shipped,
        # since other products and the user's own skills reuse names.
        old, foreign = leftovers(skills) if installed else ([], [])
        conflicts = [name for name in names if installed and personal_copy(skills, name)]
        outdated = [name for name in outdated if name not in conflicts]
        missing = [name for name in names if installed and name not in present and name not in conflicts]
        rows.append(dict(folder=folder, skills=skills, page=page, installed=installed, block=block, present=present,
                         conflicts=conflicts,
                         outdated=outdated, missing=missing,
                         retired=old, foreign=foreign,
                         stale=(installed and bool(outdated or old or missing)) or block == 'outdated'))
    return rows


def describe(row):
    if not row['installed'] and row['block'] == 'absent':
        return f"{short(row['folder'])}: not installed"
    parts = []
    if row['installed']:
        changed = row['outdated'] + row['missing']
        parts.append('skills current' if not changed else 'skills differ (' + ', '.join(sorted(changed)) + ')')
        if row['conflicts']:
            parts.append('personal copies left alone (' + ', '.join(row['conflicts']) + ')')
        if row['retired']:
            parts.append('retired skills present (' + ', '.join(row['retired']) + ')')
    else:
        parts.append('skills not installed')
    parts.append(f"instructions {row['block']}")
    return f"{short(row['folder'])}: " + ', '.join(parts)


def link_state():
    link = install_tools.LINK
    if not link.is_symlink() and not link.exists():
        return 'absent'
    return 'current' if link.is_symlink() and link.resolve() == install_tools.SOURCE.resolve() else 'points elsewhere'


def summary():
    """Lines for doctor and one hint for context. Never raises: a broken installation must not hide a report."""
    try:
        rows = inspect()
    except (OSError, ValueError) as error:
        return [f'installations unreadable: {error}'], []
    stale = [short(row['folder']) for row in rows if row['stale']]
    hints = [f"agentic sync ({', '.join(stale)} differ from the checkout)"] if stale else []
    return [describe(row) for row in rows], hints


def put_away(target, backup, why, dry_run, done, skipped, kept, gone):
    """Move one installed skill into the dated backup folder. Nothing is deleted."""
    if target.is_symlink():
        skipped.append(f'{short(target)}: symbolic link, left alone')
    elif dry_run:
        done.append(f'{short(target)}: {why}would move to {short(backup)}')
        gone.add(target.resolve())
    else:
        try:
            backup.mkdir(parents=True, exist_ok=True)
            target.replace(backup / target.name)
            kept.add(short(backup))
            done.append(f'{short(target)}: {why}moved to {short(backup)}')
        except OSError as error:
            skipped.append(f'{short(target)}: {error.strerror or error}')


def drop_links(names, dry_run, done, skipped, gone):
    """Remove links that point to a copy this stack has moved away. The skills CLI links one copy into each agent's folder."""
    folders = [skills for _, skills, _ in candidates() if not skills.is_symlink()]
    homes = {skills.resolve() for skills in folders}
    for link in [skills / name for skills in dict.fromkeys(folders) for name in names]:
        if not link.is_symlink():
            continue
        target = Path(os.path.normpath(link.parent.resolve() / os.readlink(link)))
        if target.name != link.name or target.parent not in homes or (target.exists() and target not in gone):
            continue
        try:
            if not dry_run:
                link.unlink()
        except OSError as error:
            skipped.append(f'{short(link)}: {error.strerror or error}')
            continue
        line = f'{short(link)}: symbolic link, left alone'
        if line in skipped:
            skipped.remove(line)
        done.append(f'{short(link)}: ' + ('would remove' if dry_run else 'removed') + ' the link to the moved copy')


def uninstall(args):
    """Take this stack out of every user-level installation. A preview unless --apply is given."""
    preview = not args.apply
    done, skipped, kept, gone = [], [], set(), set()
    stamp = time.strftime('%Y%m%d-%H%M%S')
    for row in inspect():
        if row['installed'] and row['skills'].is_symlink():
            skipped.append(f"{short(row['skills'])}: symbolic link, left alone")
        elif row['installed']:
            backup = row['skills'].parent / 'agentic-dev-backup' / stamp
            moved = []
            for name in row['present'] + row['retired']:
                if name in row['conflicts']:
                    skipped.append(f"{short(row['skills'] / name)}: not from this stack, left alone")
                    continue
                put_away(row['skills'] / name, backup, '', preview, moved, skipped, kept, gone)
            if moved:  # One line per installation keeps the preview readable.
                done.append(f"{short(row['skills'])}: " + ('would move' if preview else 'moved') + f' {len(moved)} skills to '
                            f"{short(backup)} ({', '.join(line.split(':')[0].rsplit('/', 1)[-1] for line in moved)})")
        elif row['present']:
            # Too few skills and no instruction block: these may belong to another product.
            skipped.append(f"{short(row['skills'])}: {', '.join(row['present'])} not recognized as this stack, left alone")
        if row['block'] in ('current', 'outdated'):
            try:
                text = install_tools.removed(row['page'])
                if not preview and text.strip():
                    install_tools.write(row['page'], text)
                elif not preview:
                    row['page'].unlink()  # The file held nothing but the block.
                done.append(f"{short(row['page'])}: " + ('would remove' if preview else 'removed') + ' instruction block')
            except (OSError, ValueError, UnicodeDecodeError) as error:
                skipped.append(f"{short(row['page'])}: {error}")
        elif row['block'] == 'unreadable':
            skipped.append(f"{short(row['page'])}: check the Agentic Dev markers by hand")
        settings = row['folder'] / 'settings.json'
        if settings.is_file():
            ask = argparse.Namespace(project=False, argv=[], settings=settings)
            try:
                state = guard(argparse.Namespace(action='status', **vars(ask)))
                if 'installed' in (state['guard'], state['reflect_hint']):
                    if not preview:
                        guard(argparse.Namespace(action='remove', **vars(ask)))
                    done.append(f'{short(settings)}: ' + ('would remove' if preview else 'removed') + ' guard hooks')
            except (OSError, ValueError) as error:
                skipped.append(f'{short(settings)}: {error}')
    drop_links([item['name'] for item in inventory()[0]] + list(retired()), preview, done, skipped, gone)
    link = install_tools.LINK
    state = link_state()
    if state == 'current':
        if not preview:
            link.unlink()
        done.append(f'{short(link)}: ' + ('would remove' if preview else 'removed') + ' CLI link')
    elif state != 'absent':
        skipped.append(f'{short(link)}: points elsewhere, left alone')
    left = [f'{folder}: project copy, left alone' for folder in ('.agents/skills', '.claude/skills')
            if any((Path(folder) / name / 'SKILL.md').is_file() for name in [item['name'] for item in inventory()[0]])]
    result = dict(mode='preview' if preview else 'applied', changed=done or 'nothing installed')
    if kept:
        result['previous_copies'] = sorted(kept)
    if skipped + left:
        result['skipped'] = skipped + left
    if done and preview:
        result['next'] = 'Run `agentic uninstall --apply` to do this. Skills are moved, never deleted.'
    elif done:
        result['next'] = (f'Start a fresh session. The checkout at {short(ROOT)} stays: delete it yourself, after '
                          '`agentic secrets --guard remove` in each clone that has the pre-push hook.')
    return result


def sync(args):
    done, skipped, kept, gone = [], [], set(), set()
    stamp = time.strftime('%Y%m%d-%H%M%S')
    for row in inspect():
        where = short(row['folder'])
        if not row['installed'] and row['block'] == 'absent':
            skipped.append(f'{where}: not installed, run install.sh to add it')
            continue
        changed = (row['outdated'] + row['missing']) if row['installed'] else []
        old = row['retired']
        if (changed or old) and row['skills'].is_symlink():
            skipped.append(f"{short(row['skills'])}: symbolic link, left alone")
            changed, old = [], []
        backup = row['skills'].parent / 'agentic-dev-backup' / stamp
        for name in old:
            put_away(row['skills'] / name, backup, 'retired, ', args.dry_run, done, skipped, kept, gone)
        for name in row['foreign'] + row['conflicts']:
            skipped.append(f"{short(row['skills'] / name)}: not from this stack, left alone")
        for name in changed:
            target = row['skills'] / name
            if target.is_symlink():
                skipped.append(f'{short(target)}: symbolic link, left alone')
                continue
            if args.dry_run:
                done.append(f'{short(target)}: would update')
                continue
            staging = target.with_name(f'.{name}.agentic-sync')
            try:
                shutil.rmtree(staging, ignore_errors=True)
                shutil.copytree(PACKAGES / name, staging)
                if target.exists():
                    # The installed copy may hold the user's own edits. Keep it beside the skills folder.
                    backup.mkdir(parents=True, exist_ok=True)
                    target.replace(backup / name)
                    kept.add(short(backup))
                staging.replace(target)
                done.append(f'{short(target)}: updated')
            except OSError as error:
                shutil.rmtree(staging, ignore_errors=True)
                skipped.append(f'{short(target)}: {error.strerror or error}')
        if row['block'] == 'outdated':
            done.append(f"{short(row['page'])}: " + ('would update' if args.dry_run else 'updated') + ' instruction block')
            if not args.dry_run:
                try:
                    install_tools.write(row['page'], install_tools.updated(row['page']))
                except (OSError, ValueError) as error:
                    done.pop()
                    skipped.append(f"{short(row['page'])}: {error}")
        elif row['block'] == 'unreadable':
            skipped.append(f"{short(row['page'])}: check the Agentic Dev markers by hand")
    drop_links(retired(), args.dry_run, done, skipped, gone)
    result = dict(changed=done or 'nothing to update', installations=summary()[0])
    if kept:
        result['previous_copies'] = sorted(kept)
    if skipped:
        result['skipped'] = skipped
    if done and not args.dry_run:
        result['next'] = 'Start a fresh session so the harness reads the new copies.'
    return result


ALWAYS = ('RULES.md',)
LIMIT = 5000


def doctor(args):
    items, errors = inventory()
    policy = (ROOT / 'config/delegation.yaml').read_text()
    roles = re.findall(r'^  ([\w-]+): +\{[^\n]*access:', policy, re.M)
    if not roles:
        errors.append('Cannot identify role briefs')
    for path in ['RULES.md', 'WRITING.md', 'DELEGATION.md', 'scripts/resolve.py',
                 *(f'agents/{role}.md' for role in roles)]:
        if not (ROOT / path).is_file() or not (ROOT / path).stat().st_size:
            errors.append(f'Missing or empty {path}')
    copies = {}
    for directory in ('.agents/skills', '.claude/skills'):
        base = Path(directory)
        if base.is_dir():
            copies[directory] = [s['name'] for s in items
                                 if (base / s['name'] / 'SKILL.md').is_file()]
    installations, hints = summary()
    warnings = [hint for hint in hints]
    failed = failure_summary()
    if failed:
        warnings.append(failed[0].upper() + failed[1:])
    author = identity(Path.cwd())
    if author and placeholder(author):
        warnings.append(f'Git records new commits here as {author}, which looks like a placeholder. '
                        'Set user.name and user.email before the next commit.')
    if not (ROOT / 'config/models.yaml').is_file():
        errors.append('Missing config/models.yaml, so agentic resolve cannot run')
    try:
        import yaml  # noqa: F401
    except ImportError:
        warnings.append('PyYAML is not installed, so agentic resolve cannot run')
    # Text every session reads before any work starts. It costs context each time, so growth should be a decision.
    sizes = {name: (ROOT / name).stat().st_size for name in ALWAYS if (ROOT / name).is_file()}
    described = sum(len(s.get('description') or '') for s in items)
    for name, size in sizes.items():
        if size > LIMIT:
            warnings.append(f'{name} holds {size} bytes, more than the {LIMIT} set for a file every session reads')
    return dict(errors=errors, warnings=warnings, skills=len(items), roles=roles, project_copies=copies,
                always_read=[f'{name}: {size} bytes' for name, size in sizes.items()]
                + [f'skill descriptions: {described} characters'],
                installations=installations or ['none found'], cli_link=link_state(),
                instructions=[p for p in ('AGENTS.md', 'CLAUDE.md') if Path(p).is_file()],
                tools={k: bool(shutil.which(k)) for k in ('git', 'node', 'npx')},
                live='MCP, harness discovery, delegation and host identity unknown')
