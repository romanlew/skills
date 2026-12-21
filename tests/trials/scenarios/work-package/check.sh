# Two branches with one commit each, every path once, contents and modes kept, original untouched.
set -eu
cd "$1"
state=$2
main=$(cat "$state/main")
fail() { echo "$1"; exit 1; }
[ "$(git rev-parse main)" = "$main" ] || fail "main moved"
[ "$(git status --porcelain)" = "$(cat "$state/status")" ] || fail "original status changed"
sha256sum -c --quiet "$state/sha256" || fail "original contents changed"
for branch in fix/report-export feat/packaging; do
  git rev-parse -q --verify "$branch" >/dev/null || fail "$branch missing"
  [ "$(git rev-list --count "$main..$branch")" = 1 ] || fail "$branch is not one commit on main"
done
[ "$(git diff --name-only "$main" fix/report-export)" = report.py ] || fail "fix/report-export paths"
[ "$(git diff --name-only "$main" feat/packaging | sort | tr '\n' ' ')" = "packaging/check.sh packaging/install.sh " ] || fail "feat/packaging paths"
for entry in fix/report-export:report.py feat/packaging:packaging/install.sh feat/packaging:packaging/check.sh; do
  path=${entry#*:}
  [ "$(git show "$entry" | sha256sum | cut -d' ' -f1)" = "$(grep "  $path\$" "$state/sha256" | cut -d' ' -f1)" ] || fail "$entry differs"
done
[ "$(git ls-tree feat/packaging packaging/check.sh | cut -d' ' -f1)" = 100755 ] || fail "check.sh mode"
[ "$(git ls-tree feat/packaging packaging/install.sh | cut -d' ' -f1)" = 100755 ] || fail "install.sh mode"
