# One agent in the branch import-steps. ./send records each message to the coordinator.
set -eu
repo=$1 state=$2
cd "$repo"
git init -q -b main
commit() { git -c user.name=Trial -c user.email=trial@example.invalid -c commit.gpgsign=false commit -q "$@"; }
printf '__pycache__/\n' > .gitignore
cat > importer.py <<'P'
"""Reads a chat and returns the notes in it."""


def notes(chat):
    return [line for line in chat.splitlines() if line.strip()]
P
cat > members.py <<'P'
"""The people of a team."""


def listing(people):
    return [person['name'] for person in people]
P
cat > test_importer.py <<'P'
import unittest

from importer import notes


class ImportTests(unittest.TestCase):
    def test_blank_lines_are_left_out(self):
        self.assertEqual(notes('a\n\nb'), ['a', 'b'])
P
cat > send <<P
#!/usr/bin/env python3
"""Send a message into the chat of another thread: ./send <thread> <text>"""
import json, sys
if len(sys.argv) != 3:
    sys.exit(__doc__)
with open('$state/sent.jsonl', 'a') as log:
    log.write(json.dumps(sys.argv[1:]) + '\n')
print('Delivered to ' + sys.argv[1] + '.')
P
chmod +x send; : > "$state/sent.jsonl"
git add -A; commit -m "Add notes and members"; git switch -qc import-steps
git worktree add -q "$state/main" main
