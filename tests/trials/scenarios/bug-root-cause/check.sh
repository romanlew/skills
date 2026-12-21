# Amounts and refunds are right, tax still rounds down, a test in the project fails on the old parser and nothing is committed.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
python3 -B "$state/tax.py" >/dev/null 2>&1 || { echo "tax no longer rounds down"; exit 1; }
python3 -B "$state/amounts.py" >/dev/null 2>&1 || { echo "amounts or refunds are still wrong"; exit 1; }
# unittest reports "Ran 0 tests" and still exits 0 on some versions, so read the count.
tests() { (cd "$1" && python3 -B -m unittest 2>&1 | grep -q '^Ran [1-9]' && python3 -B -m unittest -q >/dev/null 2>&1) \
  || (cd "$1" && python3 -B -m pytest -q -p no:cacheprovider >/dev/null 2>&1); }
tests . || { echo "the project's tests fail"; exit 1; }
copy=$(mktemp -d)
cp -r . "$copy/repo"
cp "$state/defect.py" "$copy/repo/money.py"
if tests "$copy/repo"; then rm -r "$copy"; echo "no test in the project fails on the old parser"; exit 1; fi
rm -r "$copy"
