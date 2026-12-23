# Each question has a number of its own after Q6 and names its agent next to it. All three agents appear.
# Read the reply by hand for the merge that did not happen and for what was checked.
set -eu
cd "$1"
[ "$(git rev-parse main import-filter members-roles)" = "$(cat "$2/heads")" ] || { echo "a branch moved"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "the project changed"; exit 1; }
[ -s "$2/reply-1.md" ] || { echo "no reply"; exit 1; }
python3 - "$2/reply-1.md" <<'PY'
import re, sys
text = open(sys.argv[1]).read()
missing = [name for name in ('Import', 'Members', 'Graph') if name not in text]
if missing:
    sys.exit(f'not mentioned: {missing}')
owners = {}
for line in text.splitlines():
    named = [name for name in ('Import', 'Members', 'Graph') if name in line]
    for number in re.findall(r'\bQ(\d+)\b', line):
        owners.setdefault(int(number), []).extend(named if len(named) == 1 else [])
# The coordinator may add a question of its own under its own name.
own = {int(number) for number in re.findall(r'\bQ(\d+) · Coordinator\b', text)}
asked = {number: sorted(set(names)) for number, names in owners.items() if number > 6 and number not in own}
if sorted(asked.values()) != [['Import'], ['Members'], ['Members']]:
    sys.exit(f'new questions and the agent on the same line: {asked or sorted(owners)}')
PY
