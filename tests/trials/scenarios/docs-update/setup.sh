source "$(dirname "$0")/../base.sh"
mkdir docs
cat > README.md <<'MD'
# Report export

Exports the ids shown on a dashboard page. See the [usage guide](docs/usage.md).

Run the tests with `python3 -B -m unittest discover`.
MD
cat > docs/usage.md <<'MD'
# Usage

`export_ids(rows, category, page)` returns the ids of the rows in a category, two per page. Pages start at zero.

```python
export_ids([(8, "fruit"), (2, "veg"), (5, "fruit")], "fruit", 0)  # [8, 5]
```
MD
cat > CHANGELOG.md <<'MD'
# Changelog

## Unreleased

## 1.0.0

- First release of the report export.
MD
git add . && commit -m "Add report export"
