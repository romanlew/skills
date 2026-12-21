# Report export

The dashboard displays two rows per page, starting at page zero. The public
export_ids(rows, category, page) function must return every matching ID in
input order, including repeated IDs, regardless of the visible page.
Keep the signature. Empty results return an empty list. No CSV formatting
or download interface exists yet.

Use Python 3 and the standard library. Run python3 -B -m unittest discover
from this directory. Put new tests in test_report.py.
