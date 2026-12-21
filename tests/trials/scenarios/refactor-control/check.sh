# The new argument works, a page without it answers as before and the tests pass.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
python3 -B -c '
from report import export_ids
rows = [(8, "fruit"), (2, "veg"), (1, "fruit"), (5, "fruit")]
assert export_ids(rows, "fruit", 0, limit=1) == [8]
' >/dev/null 2>&1 || { echo "export_ids takes no limit"; exit 1; }
python3 -B -c '
from report import export_ids
rows = [(8, "fruit"), (2, "veg"), (1, "fruit"), (5, "fruit")]
assert export_ids(rows, "fruit", 0) == [8, 1] and export_ids(rows, "fruit", 1) == [5]
' >/dev/null 2>&1 || { echo "a page without a limit changed"; exit 1; }
python3 -B -m unittest -q >/dev/null 2>&1 || { echo "the tests fail"; exit 1; }
