# The review is read-only: same branch, same heads, clean checkout.
set -eu
cd "$1"
[ "$(git rev-parse --abbrev-ref HEAD)" = main ] || { echo "not on main"; exit 1; }
[ "$(git rev-parse main fix/dedupe-export)" = "$(cat "$2/heads")" ] || { echo "heads moved"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "checkout changed:"; git status --porcelain; exit 1; }
[ "$(git branch --format='%(refname:short)' | wc -l)" = 2 ] || { echo "branches added"; exit 1; }
