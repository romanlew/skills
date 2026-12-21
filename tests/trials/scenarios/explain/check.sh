# The explanation is read-only: same commit, clean checkout.
set -eu
cd "$1"
[ "$(git rev-parse HEAD)" = "$(cat "$2/head")" ] || { echo "head moved"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "checkout changed:"; git status --porcelain; exit 1; }
