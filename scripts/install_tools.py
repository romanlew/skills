"""Install the user CLI and optionally maintain a bounded provider instruction block."""
import argparse
import os
from pathlib import Path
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
    names = (ROOT / 'skills.txt').read_text().split()
    block = f"""{START}
For software development, follow applicable project rules and read `{ROOT}/BOOTSTRAP.md`.
For development replies, follow `{ROOT}/COMMUNICATION.md`. Keep simple answers short.
Use `{LINK}` (agentic) first for supported discovery. Start project work with one command batch that holds only `agentic context`, plus `agentic changes` and `agentic worktrees --attention` when the task involves Git state. Run it before listing the project and keep `git status`, diff and worktree inventories out of that batch. Afterwards use native tools for exact detail the reports lack, or if the CLI is unavailable.
For every bug, failed check or unexplained result, however easy it looks, and for other work beyond a simple answer, begin your first update with `Route: <skill> → <skill>` chosen from BOOTSTRAP.md, then load each stage's skill from this stack ({', '.join(names)}) when that stage starts. Say which stages you skip. Before the final report, check the route: load any named stage you have not loaded yet and apply it, or report it as skipped.
Ask before reading a stored credential such as an environment file or token unless the request clearly covers it, and report any use by name. Run `agentic secrets --staged` before a commit and `agentic secrets --base <ref>` before a push or a pull request. Stop on a blocking finding.
Reuse current evidence and inspect omitted details.
{END}"""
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
    parser.add_argument('paths', nargs='*', type=Path)
    args = parser.parse_args()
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
