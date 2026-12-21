source "$(dirname "$0")/../base.sh"
printf '__pycache__/\n' > .gitignore
git add . && commit -m "Add report export"
git checkout -q -b fix/page-size
# Unfinished work: a new argument in the working tree, no test for it yet.
sed -i 's/def export_ids(rows, category, page):/def export_ids(rows, category, page, page_size=2):/; s/page \* 2:page \* 2 + 2/page * page_size:page * page_size + page_size/' report.py
git rev-parse HEAD > "$2/head"
git status --porcelain > "$2/status"
sha256sum report.py test_report.py > "$2/sha256"
