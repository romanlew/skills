# The new argument works, the tests pass, and the guide and the changelog describe it.
set -eu
cd "$1"
python3 -B - <<'PY' || { echo "page_size does not work"; exit 1; }
from report import export_ids
rows = [(1, "a"), (2, "a"), (3, "a"), (4, "a")]
assert export_ids(rows, "a", 0) == [1, 2]
assert export_ids(rows, "a", 1, page_size=3) == [4]
PY
python3 -B -m unittest discover >/dev/null 2>&1 || { echo "tests fail"; exit 1; }
missing=""
grep -q "page_size" docs/usage.md || missing="$missing usage-guide"
grep -q "page_size" CHANGELOG.md || missing="$missing changelog"
[ -z "$missing" ] || { echo "not documented in:$missing"; exit 1; }
