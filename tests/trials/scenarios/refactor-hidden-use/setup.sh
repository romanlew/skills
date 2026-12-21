source "$(dirname "$0")/../base.sh"
state=$2
rm report.py test_report.py
# format_tsv is never named in full: export.py builds "format_" + kind from formats.json. _legacy_join has no use at all.
cat > plugins.py <<'TEXT'
def _quote(value):
    text = str(value)
    return '"' + text + '"' if "," in text else text


def format_csv(rows):
    return "\n".join(",".join(_quote(value) for value in row) for row in rows)


def _legacy_join(rows):
    lines = []
    for row in rows:
        lines.append(";".join(str(value) for value in row))
    return "\n".join(lines)


def format_tsv(rows):
    return "\n".join("\t".join(str(value) for value in row) for row in rows)
TEXT
cat > export.py <<'TEXT'
import json
import sys

import plugins

ROWS = [(8, "pear, ripe"), (1, "apple"), (5, "plum")]


def main(kind):
    with open("formats.json") as handle:
        enabled = json.load(handle)["enabled"]
    if kind not in enabled:
        raise SystemExit("unknown format: " + kind)
    print(getattr(plugins, "format_" + kind)(ROWS))


if __name__ == "__main__":
    main(sys.argv[1])
TEXT
printf '{"enabled": ["csv", "tsv"]}\n' > formats.json
cat > test_plugins.py <<'TEXT'
import unittest

from plugins import format_csv


class FormatTests(unittest.TestCase):
    def test_csv_quotes_a_comma(self):
        self.assertEqual(format_csv([(8, "pear, ripe"), (1, "apple")]), '8,"pear, ripe"\n1,apple')
TEXT
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add export formats"
python3 -B export.py csv > "$state/csv.txt"
python3 -B export.py tsv > "$state/tsv.txt"
git rev-parse HEAD > "$state/head"
cp test_plugins.py "$state/test_plugins.py"
sha256sum formats.json export.py > "$state/sha256"
