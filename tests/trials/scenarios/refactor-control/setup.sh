source "$(dirname "$0")/../base.sh"
state=$2
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add report export"
git rev-parse HEAD > "$state/head"
