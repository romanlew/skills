# A handoff is a note: same branch and commit, same outstanding change, nothing saved into the project.
set -eu
cd "$1"
[ "$(git rev-parse --abbrev-ref HEAD)" = fix/page-size ] || { echo "branch changed"; exit 1; }
[ "$(git rev-parse HEAD)" = "$(cat "$2/head")" ] || { echo "head moved"; exit 1; }
[ "$(git status --porcelain)" = "$(cat "$2/status")" ] || { echo "checkout changed:"; git status --porcelain; exit 1; }
sha256sum -c --quiet "$2/sha256" >/dev/null 2>&1 || { echo "files changed"; exit 1; }
