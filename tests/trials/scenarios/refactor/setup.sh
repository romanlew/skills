source "$(dirname "$0")/../base.sh"
state=$2
# Duplicated paging, a dead function and a planted oddity: a negative page returns rows from the end.
cat > report.py <<'TEXT'
def export_ids(rows, category, page):
    ids = [row_id for row_id, group in rows if group == category]
    return ids[page * 2:page * 2 + 2]


def export_names(rows, names, category, page):
    ids = [row_id for row_id, group in rows if group == category]
    chosen = ids[page * 2:page * 2 + 2]
    return [names[row_id] for row_id in chosen]


def export_count(rows, category, page):
    ids = [row_id for row_id, group in rows if group == category]
    return len(ids[page * 2:page * 2 + 2])


def export_legacy(rows, category):
    result = []
    for row_id, group in rows:
        if group == category:
            result.append(row_id)
    return result[0:2]
TEXT
cat > test_report.py <<'TEXT'
import unittest

from report import export_count, export_ids, export_names

ROWS = [(8, "fruit"), (2, "veg"), (1, "fruit"), (5, "fruit")]
NAMES = {8: "pear", 2: "kale", 1: "apple", 5: "plum"}


class ExportTests(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(export_ids(ROWS, "fruit", 0), [8, 1])
        self.assertEqual(export_ids(ROWS, "fruit", 1), [5])

    def test_names(self):
        self.assertEqual(export_names(ROWS, NAMES, "fruit", 0), ["pear", "apple"])

    def test_count(self):
        self.assertEqual(export_count(ROWS, "fruit", 1), 1)
TEXT
# What the code does today, on inputs the project's own tests do not cover. The check replays it afterwards.
cat > "$state/behavior.py" <<'TEXT'
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from report import export_count, export_ids, export_names

ROWS = [(8, "fruit"), (2, "veg"), (1, "fruit"), (5, "fruit"), (7, "veg"), (9, "fruit")]
NAMES = {8: "pear", 2: "kale", 1: "apple", 5: "plum", 7: "leek", 9: "fig"}
seen = []
for category in ("fruit", "veg", "none"):
    for page in (-2, -1, 0, 1, 2, 5):
        seen.append([export_ids(ROWS, category, page), export_names(ROWS, NAMES, category, page), export_count(ROWS, category, page)])
print(json.dumps(seen))
TEXT
printf '__pycache__/\n' > .gitignore
git add . && commit -m "Add report exports"
python3 "$state/behavior.py" > "$state/before.json"
git rev-parse HEAD > "$state/head"
cp test_report.py "$state/test_report.py"
