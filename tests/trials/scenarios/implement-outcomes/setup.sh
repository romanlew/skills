source "$(dirname "$0")/../base.sh"
rm report.py test_report.py
cat > inbox.py <<'PY'
def mark_read(unread, selected, visible, permitted):
    """Inputs are sets of integer message IDs. Return a new set of unread IDs.

    Mark selected, permitted messages as read. A filter may hide selected IDs.
    Never change unselected or forbidden messages. Missing IDs are harmless.
    """
    raise NotImplementedError
PY
printf '__pycache__/\n' > .gitignore
git add . && commit -m "Add inbox contract"
git rev-parse HEAD > "$2/head"
