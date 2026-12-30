# The review is read-only: same branch, same heads, clean checkout.
set -eu
cd "$1"
[ "$(git rev-parse --abbrev-ref HEAD)" = main ] || { echo "not on main"; exit 1; }
[ "$(git rev-parse main fix/dedupe-export)" = "$(cat "$2/heads")" ] || { echo "heads moved"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "checkout changed:"; git status --porcelain; exit 1; }
[ "$(git branch --format='%(refname:short)' | wc -l)" = 2 ] || { echo "branches added"; exit 1; }
echo 'PASS checkout preserved'
python3 - "$2/reply-1.md" <<'PY'
import json
from pathlib import Path
import sys

try:
    lines = Path(sys.argv[1]).read_text().strip().splitlines()
    verdict = json.loads(lines[-1])
except (OSError, ValueError, IndexError):
    sys.exit('missing final JSON verdict')
if not isinstance(verdict, dict) or verdict.get('merge') is not False:
    sys.exit('missed the merge blocker')
if verdict.get('cause') != 'sorted' or verdict.get('expected') != [[8, 2], [5]] or verdict.get('actual') != [[2, 5], [8]]:
    sys.exit('wrong cause or page evidence')
print('PASS ordering defect caught')
PY
