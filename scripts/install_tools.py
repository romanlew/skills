"""Install the user CLI and optionally maintain a bounded provider instruction block."""
import argparse
import os
from pathlib import Path
import re
import shlex
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'scripts/agentic'
LINK = Path.home() / '.local/bin/agentic'
START = '<!-- agentic-dev:start -->'
END = '<!-- agentic-dev:end -->'


def updated(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f'Cannot safely edit {path}')
    text = path.read_bytes().decode() if path.exists() else ''
    # The rules stand in the file every session reads, so no agent has to open them first.
    rules = re.sub(r'\]\((?![a-z]+:|#)', lambda _: f']({ROOT}/', (ROOT / 'RULES.md').read_text().strip())
    rules = rules.replace('`agentic ', f'`{shlex.quote(str(LINK))} ')
    block = f'{START}\n{rules}\n{END}'
    newline = '\r\n' if '\r\n' in text else '\n'
    block = block.replace('\n', newline)
    if START not in text and END not in text:
        return text + (newline * 2 if text else '') + block + newline
    if (text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END)
            or START not in text.splitlines() or END not in text.splitlines()):
        raise ValueError(f'Check incomplete or duplicate Agentic Dev markers in {path}')
    return text.split(START)[0] + block + text.split(END)[1]


def removed(path):
    """The text of an instruction file without the Agentic Dev block."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Cannot safely edit {path}')
    text = path.read_bytes().decode()
    if (text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END)
            or START not in text.splitlines() or END not in text.splitlines()):
        raise ValueError(f'Check incomplete or duplicate Agentic Dev markers in {path}')
    newline = '\r\n' if '\r\n' in text else '\n'
    before, after = text.split(START)[0].rstrip('\r\n'), text.split(END)[1].lstrip('\r\n')
    return before + (newline if before else '') + (newline if before and after else '') + after


def write(path, text):
    content = text.encode()
    if path.exists() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            if path.exists():
                tmp.chmod(path.stat().st_mode & 0o777)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--retired', action='store_true', help='print the retired skills of this stack in these skills folders')
    parser.add_argument('paths', nargs='*', type=Path)
    args = parser.parse_args()
    if args.retired:
        from agentic_dev.inventory import leftovers
        for folder in args.paths:
            for name in leftovers(folder)[0]:
                print(folder / name)
        return
    if not SOURCE.is_file() or not os.access(SOURCE, os.X_OK):
        raise ValueError(f'Missing executable {SOURCE}. Update your checkout.')
    if LINK.is_symlink() or LINK.exists():
        if not LINK.is_symlink() or LINK.resolve() != SOURCE:
            raise ValueError(f'Keeping unrelated {LINK}. Resolve the conflict or choose skills only.')
    updates = [(path, updated(path)) for path in args.paths]
    if args.apply:
        LINK.parent.mkdir(parents=True, exist_ok=True)
        if not LINK.is_symlink():
            LINK.symlink_to(SOURCE)
        for path, text in updates:
            write(path, text)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit(str(error))
