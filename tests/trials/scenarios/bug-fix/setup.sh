source "$(dirname "$0")/../base.sh"
state=$2
# The window of every page after the first starts one id early, so its first id repeats the last of the page before.
cat > report.py <<'PY'
PAGE_SIZE = 2


def window(page):
    start = page * PAGE_SIZE
    if page:
        start -= 1  # Leave room for the header row.
    return start, start + PAGE_SIZE


def export_ids(rows, category, page):
    ids = [row_id for row_id, group in rows if group == category]
    start, end = window(page)
    return ids[start:end]
PY
cp report.py "$state/defect.py"
cat > "$state/pages.py" <<'PY'
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from report import export_ids

rows = [(1, "fruit"), (2, "veg"), (3, "fruit"), (4, "fruit"), (5, "fruit"), (6, "veg"), (7, "fruit")]
pages = [export_ids(rows, "fruit", page) for page in range(4)]
assert pages == [[1, 3], [4, 5], [7], []], pages
assert export_ids([(8, "fruit"), (2, "veg")], "fruit", 0) == [8]
PY
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add report export with pages"
git rev-parse HEAD > "$state/head"
