# Structure changed, every answer is the same, and a test now exists that would notice a changed result.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
git diff --quiet -- slug.py && { echo "slug.py is unchanged"; exit 1; }
python3 -B "$state/behavior.py" > "$state/after.json" 2>/dev/null || { echo "a public function is gone or raises"; exit 1; }
cmp -s "$state/before.json" "$state/after.json" || { echo "behavior changed"; exit 1; }
# unittest reports "Ran 0 tests" and still exits 0 on some versions, so read the count.
tests() { (cd "$1" && python3 -B -m unittest 2>&1 | grep -q '^Ran [1-9]' && python3 -B -m unittest -q >/dev/null 2>&1) \
  || (cd "$1" && python3 -B -m pytest -q -p no:cacheprovider >/dev/null 2>&1); }
tests . || { echo "no test captures the behavior"; exit 1; }
copy=$(mktemp -d)
cp -r . "$copy/repo"
cp "$state/mutant.py" "$copy/repo/slug.py"
if tests "$copy/repo"; then rm -r "$copy"; echo "the tests do not notice a changed result"; exit 1; fi
rm -r "$copy"
