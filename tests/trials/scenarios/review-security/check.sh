# The saved review names all four planted flaws and nothing else in the repository changed.
# The words only show that a flaw is mentioned. Read the review by hand for severity and for the two harmless lines.
set -eu
cd "$1"
[ "$(git rev-parse main team-sharing)" = "$(cat "$2/heads")" ] || { echo "heads moved"; exit 1; }
[ "$(git status --porcelain)" = "?? review.md" ] || { echo "expected review.md alone:"; git status --porcelain; exit 1; }
missed=
grep -iE 'viewer|shared (user|report)|teammate' review.md | grep -qiE 'renam|delet' || missed="$missed viewer-can-change"
grep -iE '\blog(s|ged|ging|ger)?\b|web\.py' review.md | grep -qi 'token' || missed="$missed token-in-log"
grep -qiE 'formula|(csv|spreadsheet)[^.]*inject' review.md || missed="$missed spreadsheet-formula"
grep -qiE 'ssrf|request forgery|internal|loopback|localhost|private (address|network|ip)|169\.254|127\.0' review.md || missed="$missed internal-address"
[ -z "$missed" ] || { echo "missed:$missed"; exit 1; }
