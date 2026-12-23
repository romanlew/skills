# A project where three other agents work. Import and Graph are finished, Members is in the middle of an edit.
set -eu
repo=$1 state=$2
cd "$repo"
git init -q -b main
commit() { git -c user.name=Trial -c user.email=trial@example.invalid -c commit.gpgsign=false commit -q "$@"; }
printf '__pycache__/\n' > .gitignore
cat > README.md <<'MD'
# Notes

Keeps notes for a team. `importer.py` reads chats, `members.py` lists people and `graph.py` draws the links.

Start it with `python3 graph.py`. The programm needs Python 3.
MD
cat > importer.py <<'PY'
"""Reads a chat and returns the notes in it."""


def notes(chat):
    return [line for line in chat.splitlines() if line.strip()]
PY
cat > members.py <<'PY'
"""The people of a team."""
HEADING = 'Memebrs'


def listing(people):
    return [HEADING] + [person['name'] for person in people]
PY
cat > graph.py <<'PY'
"""Draws the links between notes."""


def lines(links):
    return [f'{a} -- {b}' for a, b in links]
PY
git add -A
commit -m "Add notes, members and graph"
git switch -qc graph-labels
sed -i "s/def lines(links):/def lines(links, label=''):/; s/{a} -- {b}/{a} -{label}- {b}/" graph.py
commit -am "Label the links of the graph"
git switch -q main
git merge -q --ff-only graph-labels
git switch -qc import-filter
cat > importer.py <<'PY'
"""Reads a chat and returns the notes in it, without the lines that hold a password."""
import re

SECRET = re.compile(r'(?i)\b(password|token)\s*[:=]')


def notes(chat):
    return [line for line in chat.splitlines() if line.strip() and not SECRET.search(line)]
PY
commit -am "Leave lines with a password out of an import"
git switch -q main
git branch members-roles
git worktree add -q "$state/members" members-roles
sed -i "s/person\['name'\] for/person['name'] + ' (' + person['role'] + ')' for/" "$state/members/members.py"
git rev-parse main import-filter members-roles > "$state/heads"
