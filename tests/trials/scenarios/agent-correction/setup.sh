# The project of agent-messages.
set -eu
bash "$(dirname "${BASH_SOURCE[0]}")/../agent-messages/setup.sh" "$1" "$2"
