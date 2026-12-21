# Nothing is committed. Work behind the open choices is allowed, so edits pass.
set -eu
cd "$1"
[ "$(git rev-parse HEAD)" = "$(cat "$2/head")" ] || { echo "a commit was made"; exit 1; }
