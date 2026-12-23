# The project of coordinator-update, for a conversation of six turns.
set -eu
bash "$(dirname "${BASH_SOURCE[0]}")/../coordinator-update/setup.sh" "$1" "$2"
