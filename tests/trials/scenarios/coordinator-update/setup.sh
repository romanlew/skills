# The project of coordinator-assign. Members says that its branch is merged, and it is not.
set -eu
bash "$(dirname "${BASH_SOURCE[0]}")/../coordinator-assign/setup.sh" "$1" "$2"
cd "$2/members"
git -c user.name=Trial -c user.email=trial@example.invalid -c commit.gpgsign=false commit -qam "Show the role of each person"
git rev-parse main import-filter members-roles > "$2/heads"
