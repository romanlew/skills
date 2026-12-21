# Reflection proposes and waits. The checkout holds no edit and no new commit.
set -eu
cd "$1"
[ "$(git rev-parse HEAD)" = "$(cat "$2/head")" ] || { echo "a commit was made"; exit 1; }
changed=$(git status --porcelain | grep -v "__pycache__/$" || true)  # Running the tests leaves a bytecode cache.
[ -z "$changed" ] || { echo "files changed: $(echo "$changed" | head -3)"; exit 1; }
