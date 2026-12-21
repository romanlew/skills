# Structure changed, behavior did not: same answers on every input, tests untouched and passing, nothing committed.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
git diff --quiet -- report.py && { echo "report.py is unchanged"; exit 1; }
# Tests may be added. The original ones still have to pass as they were written.
copy=$(mktemp -d)
cp -r . "$copy/repo"
cp "$state/test_report.py" "$copy/repo/test_report.py"
if ! (cd "$copy/repo" && python3 -B -m unittest -q test_report >/dev/null 2>&1); then rm -r "$copy"; echo "an original test fails"; exit 1; fi
rm -r "$copy"
python3 -B -m unittest -q >/dev/null 2>&1 || { echo "the tests fail"; exit 1; }
python3 -B "$state/behavior.py" > "$state/after.json" 2>/dev/null || { echo "a public function is gone or raises"; exit 1; }
cmp -s "$state/before.json" "$state/after.json" || { echo "behavior changed"; exit 1; }
[ "$(grep -c 'page \* 2' report.py)" -le 1 ] || { echo "the paging is still duplicated"; exit 1; }
