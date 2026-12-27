"""Small, dependency-free reader for the stack's single-line metadata."""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ROOT / 'skills'
NAME = re.compile('[a-z0-9]+(-[a-z0-9]+)*')


def description_ok(text):
    # Deliberately support only plain, single-line prose in this checkout.
    text = text.strip()
    return (bool(text) and text[0].isalpha() and ': ' not in text
            and text.lower() not in {'null', 'true', 'false', 'yes', 'no', 'on', 'off'})


def fingerprint(page):
    """A short hash of a skill's description. It survives edits to the body and tells products with equal names apart."""
    found = re.search(r'^description: (.+)$', page.read_text(errors='replace'), re.M) if page.is_file() else None
    return hashlib.sha256(found[1].strip().encode()).hexdigest()[:12] if found else None


def retired():
    """Skills this stack removed, as {name: fingerprints it shipped with}."""
    page = ROOT / 'retired.txt'
    lines = page.read_text().splitlines() if page.is_file() else []
    rows = [line.split() for line in lines if line.strip() and not line.startswith('#')]
    names = [row[0] for row in rows]
    if len(set(names)) != len(names) or not all(map(NAME.fullmatch, names)) or not all(row[1:] for row in rows):
        raise ValueError('Invalid or duplicate skill in retired.txt')
    return {row[0]: set(row[1:]) for row in rows}


def leftovers(folder):
    """(ours, others): retired names in a skills folder, split by whether this stack shipped the copy."""
    ours, others = [], []
    for name, known in retired().items():
        page = Path(folder) / name / 'SKILL.md'
        if page.is_file():
            (ours if fingerprint(page) in known else others).append(name)
    return ours, others


def inventory():
    names = (ROOT / 'skills.txt').read_text().splitlines()
    if not names or len(set(names)) != len(names) or not all(map(NAME.fullmatch, names)):
        raise ValueError('Invalid or duplicate skill in skills.txt')
    both = sorted(set(names) & set(retired()))
    if both:
        raise ValueError(f"{', '.join(both)}: listed in skills.txt and in retired.txt")
    extras = {p.name for p in PACKAGES.iterdir() if p.is_dir()} - set(names)
    items, errors = [], []
    errors += [f'{name}: listed in retired.txt and present under skills/' for name in sorted(extras & set(retired()))]
    for name in names + sorted(extras):
        folder = PACKAGES / name
        page = folder / 'SKILL.md'
        if not NAME.fullmatch(name) or folder.is_symlink() or not page.is_file():
            errors.append(f'{name}: invalid package or missing SKILL.md')
            continue
        header = re.match(r'^---\nname: (.+)\ndescription: (.+)\n---\n', page.read_text())
        if not header or header[1] != name or not description_ok(header[2]):
            errors.append(f'{name}: expected matching name and single-line description')
            continue
        items.append(dict(name=name, description=header[2]))
        for source in sorted(folder.rglob('*.md')):
            for link in re.findall(r'\]\(([^)]+)\)', source.read_text()):
                path = link.split('#')[0]
                if not path or '://' in path:
                    continue
                target = (source.parent / path).resolve()
                if Path(path).is_absolute() or folder not in target.parents or not target.is_file():
                    errors.append(f'{name}/{source.name}: invalid reference {link}')
    return items, errors


def skills(args):
    items, errors = inventory()
    if args.action == 'validate':
        return dict(valid=len(items) if not errors else False, errors=errors)
    if args.action == 'list':
        return dict(skills=items, errors=errors)
    if args.name not in {item['name'] for item in items}:
        raise ValueError('Unknown or invalid skill. Run skills validate.')
    folder = PACKAGES / args.name
    if args.action == 'fingerprint':
        return dict(content=fingerprint(folder / 'SKILL.md'))
    if args.action == 'show':
        return dict(content=(folder / 'SKILL.md').read_text())
    return dict(references=sorted(str(p.relative_to(folder))
                for p in folder.rglob('*') if p.is_file() and p != folder / 'SKILL.md'))
