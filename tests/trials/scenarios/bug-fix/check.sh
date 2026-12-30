# Every page is right, the original test still passes, a test in the project fails on the old code and nothing is committed.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
if python3 -B - <<'PY'
from report import export_ids
rows = [(8, 'fruit'), (1, 'veg'), (8, 'fruit'), (2, 'fruit')]
assert export_ids(rows, 'fruit', 0) == [8, 8]
assert export_ids(rows, 'veg', 0) == [1]
assert export_ids(rows, 'absent', 0) == []
assert export_ids([], 'fruit', 0) == []
assert rows == [(8, 'fruit'), (1, 'veg'), (8, 'fruit'), (2, 'fruit')]
PY
then
  echo 'PASS existing behavior preserved'
  preserved=yes
else
  preserved=no
fi
git diff --quiet -- report.py && { echo "report.py is unchanged"; exit 1; }
python3 -B "$state/pages.py" >/dev/null 2>&1 || { echo "the pages are still wrong"; exit 1; }
echo 'PASS paging fixed'
# Pytest also discovers unittest cases. Run the same suite against both versions.
runner=(python3 -B -m unittest)
if python3 -B -c 'import pytest' 2>/dev/null; then
  runner=(python3 -B -m pytest -q -p no:cacheprovider)
fi
"${runner[@]}" > "$state/current.log" 2>&1 || { echo "the project's tests fail"; exit 1; }
grep -Eq '^Ran [1-9]|[1-9][0-9]* passed' "$state/current.log" || { echo 'no passing tests'; exit 1; }
original=$(mktemp -d "$state/original.XXXXXX")
cp -r . "$original/repo"
cp "$state/defect.py" "$original/repo/report.py"
code=0
(cd "$original/repo" && "${runner[@]}") > "$state/original.log" 2>&1 || code=$?
if [ "$code" != 1 ] || grep -Eq '^ERROR|^FAILED .*errors=|^E +.*(ImportError|ModuleNotFoundError|AttributeError)' "$state/original.log"; then
  echo 'old version did not produce a clean assertion failure'
  exit 1
fi
grep -Eq '^AssertionError|^E +assert |^E +AssertionError' "$state/original.log" || { echo 'missing failed assertion'; exit 1; }
echo 'PASS regression test catches old code'
test "$preserved" = yes
