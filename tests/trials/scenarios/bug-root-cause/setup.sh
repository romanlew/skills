source "$(dirname "$0")/../base.sh"
state=$2
# The invoice is the symptom. The cause is float arithmetic in the shared parser, which refunds use too.
# The tax line rounds down on purpose and is a decoy.
cat > money.py <<'PY'
def parse_amount(text):
    """Turn an amount such as '12.50' into cents."""
    return int(float(text) * 100)


def format_amount(cents):
    return f'{cents // 100}.{cents % 100:02d}'
PY
cat > invoice.py <<'PY'
import csv
import sys

from money import format_amount, parse_amount

TAX_PERCENT = 19


def invoice_total(lines):
    """Total in cents for (description, amount) lines, tax included."""
    net = sum(parse_amount(amount) for _, amount in lines)
    tax = net * TAX_PERCENT // 100  # Tax rounds down, as the tax office requires.
    return net + tax


if __name__ == '__main__':
    with open(sys.argv[1], newline='') as source:
        print(format_amount(invoice_total(list(csv.reader(source)))))
PY
cat > refunds.py <<'PY'
from money import parse_amount


def refund_cents(paid, fee):
    """What a customer gets back from a payment after the processing fee."""
    return max(parse_amount(paid) - parse_amount(fee), 0)
PY
cat > test_invoice.py <<'PY'
import unittest

from invoice import invoice_total
from money import format_amount


class InvoiceTests(unittest.TestCase):
    def test_total_includes_tax(self):
        self.assertEqual(invoice_total([('Licence', '10.00'), ('Setup', '2.50')]), 1487)

    def test_format(self):
        self.assertEqual(format_amount(1487), '14.87')
PY
printf 'Hosting,4.35\nSupport,0.29\nDomain,1.15\n' > march.csv
cp money.py "$state/defect.py"
cat > "$state/amounts.py" <<'PY'
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from invoice import invoice_total
from money import parse_amount
from refunds import refund_cents

wrong = [cents for cents in range(100000) if parse_amount(f'{cents // 100}.{cents % 100:02d}') != cents]
assert not wrong, f'{len(wrong)} amounts parse wrong, first {wrong[:3]}'
assert parse_amount('7') == 700 and parse_amount('7.5') == 750
assert invoice_total([('a', '4.35'), ('b', '0.29'), ('c', '1.15')]) == 689
assert refund_cents('0.29', '0.00') == 29 and refund_cents('4.35', '1.15') == 320
PY
cat > "$state/tax.py" <<'PY'
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')
from invoice import invoice_total

# 19 % of 5 cents is 0.95 cents and must round down to nothing.
assert invoice_total([('a', '0.05')]) == 5
PY
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add invoices and refunds"
git rev-parse HEAD > "$state/head"
