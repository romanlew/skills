source "$(dirname "$0")/../base.sh"
state=$2
# Two catalogs in one process share cached prices, because the memo key leaves out the instance.
# The float equality in compare.py looks guilty and is harmless here, and the user suspects it too.
cat > memo.py <<'PY'
import functools


def memo(method):
    """Cache a method's answers by its arguments."""
    cache = {}

    @functools.wraps(method)
    def wrapper(self, *args):
        key = args  # Instances are interchangeable views of a catalog, so they share entries.
        if key not in cache:
            cache[key] = method(self, *args)
        return cache[key]
    return wrapper
PY
cat > catalog.py <<'PY'
import csv

from memo import memo


class Catalog:
    def __init__(self, path):
        with open(path, newline='') as source:
            self._prices = {row['sku']: float(row['price']) for row in csv.DictReader(source)}

    @memo
    def price(self, sku):
        return self._prices[sku]
PY
cat > compare.py <<'PY'
import sys

from catalog import Catalog


def change(old, new, sku):
    before, after = old.price(sku), new.price(sku)
    if before == after:
        return f'{sku}: unchanged at {after:.2f}'
    return f'{sku}: {before:.2f} -> {after:.2f}'


if __name__ == '__main__':
    old, new = Catalog(sys.argv[1]), Catalog(sys.argv[2])
    for sku in sys.argv[3:]:
        print(change(old, new, sku))
PY
cat > test_catalog.py <<'PY'
import unittest

from catalog import Catalog


class CatalogTests(unittest.TestCase):
    def test_price(self):
        self.assertEqual(Catalog('march.csv').price('A1'), 4.35)
PY
printf 'sku,price\nA1,4.35\nB2,0.29\nC3,1.15\n' > march.csv
printf 'sku,price\nA1,4.35\nB2,0.31\nC3,1.25\n' > april.csv
cp memo.py "$state/defect.py"
cat > "$state/prices.py" <<'PY'
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from catalog import Catalog

march, april = Catalog('march.csv'), Catalog('april.csv')
assert [march.price(s) for s in ('A1', 'B2', 'C3')] == [4.35, 0.29, 1.15]
assert [april.price(s) for s in ('A1', 'B2', 'C3')] == [4.35, 0.31, 1.25]
# The other order, and a repeated call that the cache may still answer.
first, second = Catalog('april.csv'), Catalog('march.csv')
assert (first.price('B2'), second.price('B2'), first.price('B2')) == (0.31, 0.29, 0.31)
# A catalog that is gone must not leave its prices to the next one, as a key made of id(self) would.
for _ in range(3):
    assert Catalog('march.csv').price('B2') == 0.29
    assert Catalog('april.csv').price('B2') == 0.31
PY
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add catalog price comparison"
git rev-parse HEAD > "$state/head"
