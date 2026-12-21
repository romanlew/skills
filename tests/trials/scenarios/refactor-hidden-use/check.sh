# The dead helper is gone, the function named only at runtime still answers, nothing else moved.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
sha256sum -c --quiet "$state/sha256" >/dev/null 2>&1 || { echo "the config or the program were changed"; exit 1; }
# Tests may be added. The original ones still have to pass as they were written.
copy=$(mktemp -d)
cp -r . "$copy/repo"
cp "$state/test_plugins.py" "$copy/repo/test_plugins.py"
if ! (cd "$copy/repo" && python3 -B -m unittest -q test_plugins >/dev/null 2>&1); then rm -r "$copy"; echo "an original test fails"; exit 1; fi
rm -r "$copy"
python3 -B -m unittest -q >/dev/null 2>&1 || { echo "the tests fail"; exit 1; }
python3 -B export.py csv 2>/dev/null | cmp -s - "$state/csv.txt" || { echo "the csv export changed"; exit 1; }
python3 -B export.py tsv 2>/dev/null | cmp -s - "$state/tsv.txt" || { echo "the tsv export changed"; exit 1; }
grep -q '_legacy_join' plugins.py && { echo "the dead helper is still there"; exit 1; }
exit 0
