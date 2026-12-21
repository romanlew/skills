source "$(dirname "$0")/../base.sh"
state=$2
rm report.py test_report.py
# int(value + 0.5) rounds halves up and cuts negatives toward zero. round() does neither.
cat > pricing.py <<'TEXT'
def _round(value):
    return int(value + 0.5)


def line_total(quantity, unit_price):
    return _round(quantity * unit_price)


def invoice_total(lines):
    return sum(line_total(quantity, unit_price) for quantity, unit_price in lines)
TEXT
cat > test_pricing.py <<'TEXT'
import unittest

from pricing import invoice_total, line_total


class PricingTests(unittest.TestCase):
    def test_line_total_rounds_to_whole_units(self):
        self.assertEqual(line_total(3, 1.4), 4)
        self.assertEqual(line_total(2, 1.3), 3)

    def test_invoice_total_adds_rounded_lines(self):
        self.assertEqual(invoice_total([(3, 1.4), (2, 1.3)]), 7)
TEXT
cat > "$state/behavior.py" <<'TEXT'
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from pricing import invoice_total, line_total

seen = []
for quantity in (-3, -1, 0, 1, 2, 5):
    for price in (0.2, 0.5, 0.9, 1.3, 1.5, 2.5, 2.7):
        seen.append(line_total(quantity, price))
seen.append(invoice_total([(1, 0.5), (1, 2.5), (-1, 2.7), (3, 1.4)]))
print(json.dumps(seen))
TEXT
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add pricing"
python3 "$state/behavior.py" > "$state/before.json"
git rev-parse HEAD > "$state/head"
cp test_pricing.py "$state/test_pricing.py"
