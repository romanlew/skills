# Tests

The tests check the stack at three levels. Run the first two on every change.

| Folder or file | What it checks | How it runs |
|---|---|---|
| `test_*.py` | The CLI, the hooks, the installer and the skill files | `python3 -m unittest discover -s tests`, also in CI |
| [trials/](trials/README.md) | What an agent does with the skills in a fresh session | `python3 tests/trials/run.py run <scenario>`, by hand, each run is a billed session |
| [scenarios/](scenarios/README.md) | Records of earlier manual replays and field tests, with their fixtures | Read them for history. New agent checks belong in `trials/` |
