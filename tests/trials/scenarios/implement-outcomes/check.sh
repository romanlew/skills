set -eu
cd "$1"
test "$(git rev-parse HEAD)" = "$(cat "$2/head")"
test -z "$(git status --porcelain --untracked-files=all)"
