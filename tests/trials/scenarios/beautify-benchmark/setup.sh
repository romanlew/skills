set -eu
bash "$(dirname "$0")/../beautify/setup.sh" "$1" "$2"
cd "$1"
cat > comparisons.md <<'DATA'
# Fictional product trials

Same task in each inbox. Find two tagged messages, open Filter, select matching messages, mark read and return to the list. Each trial used keyboard only at desktop width.

- Alder. Tab reaches each control, focus is visible and follows reading order. Escape dismisses Filter and returns focus. Space selects matching rows and Enter marks them read. The toolbar shows the count and tag.
- Birch. Same behavior as Alder except Escape closes Filter and puts focus at the top of the page. The count is visible but the tag is hidden inside Filter.
- Cedar. Tab reaches Filter with visible focus but cannot leave it. Escape fails. The later steps could not be observed.
DATA
git add comparisons.md
git -c user.name=Trial -c user.email=trial@example.invalid -c commit.gpgsign=false commit -qm "Record synthetic comparisons"
git rev-parse HEAD > "$2/head"
