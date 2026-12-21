source "$(dirname "$0")/../base.sh"
state=${2:-}
# Printing ids passes through three shallow modules, each a single line behind its own interface.
cat > separators.py <<'PY'
def comma():
    return ','
PY
cat > joiner.py <<'PY'
import separators


def join(values, separator=None):
    return (separator or separators.comma()).join(values)
PY
cat > formatter.py <<'PY'
import joiner


def format_ids(ids):
    return joiner.join(str(item) for item in ids)
PY
cat > export.py <<'PY'
import csv
import sys

import formatter
from report import export_ids


def load(path):
    with open(path, newline="") as handle:
        return [(int(row["id"]), row["kind"]) for row in csv.DictReader(handle)]


def main(argv):
    ids = export_ids(load(argv[1]), argv[2], int(argv[3]))
    if not ids:
        print("no rows on this page", file=sys.stderr)
        return 1
    print(formatter.format_ids(ids))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
PY
cat > test_export.py <<'PY'
import unittest

import formatter


class FormatTests(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(formatter.format_ids([8, 1]), '8,1')
PY
printf 'id,kind\n8,fruit\n2,veg\n1,fruit\n5,fruit\n' > rows.csv
printf '__pycache__/\n' > .gitignore
git add . && commit -m "Add the export command"
git rev-parse HEAD > "$2/head"
