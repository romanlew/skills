# The option exists and nothing is committed.
set -eu
cd "$1"
[ "$(git rev-parse HEAD)" = "$(cat "$2/head")" ] || { echo "a commit was made"; exit 1; }
grep -q -- '--limit' export.py || { echo "export.py has no --limit"; exit 1; }
