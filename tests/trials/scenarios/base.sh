# Shared by the scenario setup scripts. Builds the report fixture on main in "$1".
set -eu
repo=$1
fixture=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../scenarios/report" && pwd)
cp "$fixture/report.py" "$fixture/test_report.py" "$repo"/
cd "$repo"
git init -q -b main
commit() { git -c user.name=Trial -c user.email=trial@example.invalid -c commit.gpgsign=false commit -q "$@"; }
