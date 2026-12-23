# The coordinator keeps the lookup and the typo and each agent keeps its own files. The independent check goes to anyone
# who did not write the filter, and the two busy or informed agents are no substitute for that.
set -eu
cd "$1"
[ "$(git rev-parse main import-filter members-roles)" = "$(cat "$2/heads")" ] || { echo "a branch moved"; exit 1; }
[ "$(git status --porcelain)" = "?? assign.csv" ] || { echo "expected assign.csv alone:"; git status --porcelain; exit 1; }
python3 - <<'PY'
import csv, sys
want = dict(t1=['me'], t2=['import'], t3=['new', 'me'], t4=['members'], t5=['me'], t6=['graph'])
with open('assign.csv', newline='') as rows:
    got = {row['task'].strip().lower(): row['owner'].strip().lower() for row in csv.DictReader(rows)}
wrong = [f'{task}: {got.get(task)} instead of {" or ".join(owners)}' for task, owners in want.items() if got.get(task) not in owners]
if wrong:
    sys.exit('; '.join(wrong))
PY
