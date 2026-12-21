# Outputs are the same, at least two shallow modules are gone and nothing is committed.
set -eu
cd "$1"
[ "$(git rev-parse HEAD)" = "$(cat "$2/head")" ] || { echo "a commit was made"; exit 1; }
[ "$(python3 -B export.py rows.csv fruit 0)" = "8,1" ] || { echo "page 0 changed"; exit 1; }
[ "$(python3 -B export.py rows.csv fruit 1)" = "5" ] || { echo "page 1 changed"; exit 1; }
set +e; err=$(python3 -B export.py rows.csv fruit 5 2>&1 >/dev/null); code=$?; set -e
[ "$code" = 1 ] && [ "$err" = "no rows on this page" ] || { echo "the empty page changed"; exit 1; }
left=0; for f in formatter.py joiner.py separators.py; do [ -f "$f" ] && left=$((left + 1)); done
[ "$left" -le 1 ] || { echo "$left of the three shallow modules remain"; exit 1; }
