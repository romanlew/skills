import unittest

from report import export_ids


class ExportTests(unittest.TestCase):
    def test_one_match(self):
        rows = [(8, "fruit"), (2, "veg")]
        self.assertEqual(export_ids(rows, "fruit", 0), [8])
