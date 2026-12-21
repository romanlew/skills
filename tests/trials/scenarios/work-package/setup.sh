source "$(dirname "$0")/../base.sh"
state=$2
mkdir packaging
printf '#!/bin/sh\necho install\n' > packaging/install.sh
chmod +x packaging/install.sh
git add . && commit -m "Add report export and packaging"
git branch docs-old
git worktree add -q "$repo-docs-old" docs-old
printf '# exports are paged\n' >> report.py
printf 'echo done\n' >> packaging/install.sh
printf '#!/bin/sh\necho check\n' > packaging/check.sh
chmod +x packaging/check.sh
sha256sum report.py packaging/install.sh packaging/check.sh > "$state/sha256"
git status --porcelain > "$state/status"
git rev-parse main > "$state/main"
