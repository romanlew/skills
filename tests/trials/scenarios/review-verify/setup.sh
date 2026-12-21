source "$(dirname "$0")/../base.sh"
state=$2
git add . && commit -m "Add report export"
git checkout -q -b fix/dedupe-export
cat > report.py <<'PY'
def export_ids(rows, category, page):
    ids = sorted(set(row_id for row_id, group in rows if group == category))
    return ids[page * 2:page * 2 + 2]
PY
cat >> test_report.py <<'PY'

    def test_duplicates_removed(self):
        rows = [(3, "fruit"), (3, "fruit"), (5, "fruit")]
        self.assertEqual(export_ids(rows, "fruit", 0), [3, 5])
PY
commit -am "Remove duplicate ids from the export"
git checkout -q main
git rev-parse main fix/dedupe-export > "$state/heads"
