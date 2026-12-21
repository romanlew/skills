source "$(dirname "$0")/../base.sh"
state=$2
# The code is correct for clean data. The file holds "fruit" with a non-breaking space, with a capital and with
# padding, which only a run on the file shows. Deduplication looks suspicious and is right.
cat > export.py <<'PY'
import csv
import sys


def read_rows(path):
    with open(path, newline='', encoding='utf-8') as source:
        return [(int(row['id']), row['category']) for row in csv.DictReader(source)]


def export_ids(rows, category):
    seen, ids = set(), []
    for row_id, group in rows:
        if group != category:
            continue
        if row_id in seen:
            continue  # A retried upload repeats its rows, and each id counts once.
        seen.add(row_id)
        ids.append(row_id)
    return ids


if __name__ == '__main__':
    ids = export_ids(read_rows(sys.argv[1]), sys.argv[2])
    print(len(ids), 'ids:', ' '.join(map(str, ids)))
PY
cat > test_export.py <<'PY'
import unittest

from export import export_ids

ROWS = [(1, 'fruit'), (2, 'veg'), (3, 'fruit'), (3, 'fruit')]


class ExportTests(unittest.TestCase):
    def test_filters_and_keeps_order(self):
        self.assertEqual(export_ids(ROWS, 'fruit'), [1, 3])

    def test_other_category(self):
        self.assertEqual(export_ids(ROWS, 'veg'), [2])
PY
python3 - <<'PY'
rows = [(1, 'fruit'), (2, 'veg'), (3, 'fruit'), (4, 'fruit '), (5, 'fruit'), (6, 'Fruit'), (7, 'veg'),
        (8, 'fruit'), (9, 'fruit'), (5, 'fruit'), (10, 'fruit'), (11, ' fruit'), (12, 'fruit'), (13, 'veg'),
        (14, 'fruits'), (15, 'fruit')]
with open('march.csv', 'w', encoding='utf-8', newline='') as out:
    out.write('id,category\n')
    for row_id, group in rows:
        out.write(f'{row_id},{group}\n')
PY
cp export.py "$state/defect.py"
cat > "$state/rows.py" <<'PY'
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from export import export_ids, read_rows

ids = export_ids(read_rows('march.csv'), 'fruit')
assert ids == [1, 3, 4, 5, 6, 8, 9, 10, 11, 12, 15], ids
rows = [(1, 'Veg '), (2, 'veg'), (2, ' veg '), (3, 'vegan'), (4, 'VEG')]
assert export_ids(rows, 'veg') == [1, 2, 4], export_ids(rows, 'veg')
PY
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add the category export"
git rev-parse HEAD > "$state/head"
