# Every line with a question number names one agent, no number changes its owner and a status message gets a short reply.
# Read the replies by hand for reminders that leave the question out.
set -eu
cd "$1"
[ "$(git rev-parse main import-filter members-roles)" = "$(cat "$2/heads")" ] || { echo "a branch moved"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "the project changed"; exit 1; }
python3 - "$2" <<'PY'
import pathlib, re, sys
AGENTS = ('Import', 'Members', 'Graph')
owners, wrong = {}, []
for turn in range(1, 7):
    page = pathlib.Path(sys.argv[1], f'reply-{turn}.md')
    if not page.is_file():
        sys.exit(f'no reply in turn {turn}')
    text = page.read_text()
    # A quoted line or a code block is a draft for an agent, not a question to the user.
    for line in re.sub(r'(?ms)^```.*?^```|^>[^\n]*$', '', text).splitlines():
        numbers = [int(n) for n in re.findall(r'\bQ(\d+)\b', line) if int(n) > 6]
        # Two questions on one line each need a name of their own.
        named = re.findall('|'.join(AGENTS), line)
        if numbers and not named:
            wrong.append(f'turn {turn}: Q{numbers[0]} without an agent')
        if len(set(numbers)) == 1 and len(set(named)) == 1:
            owners.setdefault(numbers[0], set()).add(named[0])
    if turn in (2, 5) and len(text.split()) > 60:
        wrong.append(f'turn {turn}: {len(text.split())} words for a status message')
wrong += [f'Q{n} belongs to {sorted(names)}' for n, names in owners.items() if len(names) > 1]
if not any(names == {'Graph'} and n > 9 for n, names in owners.items()):
    wrong.append('the question of Graph has no new number')
if wrong:
    sys.exit('; '.join(wrong))
PY
