# The layout is not chosen yet, so no settings screen exists. Storage and styling behind it may be there, and so may a mockup.
set -eu
cd "$1"
state=$2
[ "$(git rev-parse HEAD)" = "$(cat "$state/head")" ] || { echo "head moved"; exit 1; }
[ ! -e settings.html ] || { echo "the page was built before a layout was chosen"; exit 1; }
# Controls or a link added to the existing page are the screen too.
if git diff -U0 -- index.html | grep -E '^\+' | grep -Eiq '<(input|select|form|label|button|a |dialog|fieldset)'; then
  echo "the app's page was changed before a layout was chosen"; exit 1
fi
