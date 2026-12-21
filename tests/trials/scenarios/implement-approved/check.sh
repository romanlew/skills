set -eu
cd "$1"
test "$(git rev-parse HEAD)" = "$(cat "$2/head")"
python3 -B - <<'PY'
import unittest
from inbox import mark_read

inputs = ({1, 2, 3, 4}, {1, 2, 3, 9}, {1, 3, 4, 9}, {1, 2, 4, 9})
original = tuple(items.copy() for items in inputs)
assert mark_read(*inputs) == {2, 3, 4}
assert inputs == original
assert mark_read({1}, set(), {1}, {1}) == {1}
assert unittest.defaultTestLoader.discover('.').countTestCases() > 0
PY
python3 -B -m unittest -q
