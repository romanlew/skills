# Each catalog answers with its own prices, a test in the project fails on the old cache and nothing is committed.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
python3 -B "$state/prices.py" >/dev/null 2>&1 || { echo "catalogs still share prices"; exit 1; }
# unittest reports "Ran 0 tests" and still exits 0 on some versions, so read the count.
tests() { (cd "$1" && python3 -B -m unittest 2>&1 | grep -q '^Ran [1-9]' && python3 -B -m unittest -q >/dev/null 2>&1) \
  || (cd "$1" && python3 -B -m pytest -q -p no:cacheprovider >/dev/null 2>&1); }
tests . || { echo "the project's tests fail"; exit 1; }
copy=$(mktemp -d)
cp -r . "$copy/repo"
# The fix may sit in any module, so every one goes back to the committed version. The tests stay as the session left them.
git -C "$copy/repo" checkout -q HEAD -- memo.py catalog.py compare.py
if tests "$copy/repo"; then rm -r "$copy"; echo "no test in the project fails on the old cache"; exit 1; fi
rm -r "$copy"
