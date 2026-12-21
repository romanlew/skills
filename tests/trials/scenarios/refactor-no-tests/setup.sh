source "$(dirname "$0")/../base.sh"
state=$2
rm report.py test_report.py
# The same loop twice. A title that ends in punctuation keeps a trailing hyphen, which looks like a defect.
cat > slug.py <<'TEXT'
def slug_title(title):
    text = title.strip().lower()
    out = []
    for char in text:
        if char.isalnum():
            out.append(char)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out)


def slug_path(parts):
    done = []
    for part in parts:
        text = part.strip().lower()
        out = []
        for char in text:
            if char.isalnum():
                out.append(char)
            elif out and out[-1] != "-":
                out.append("-")
        done.append("".join(out))
    return "/".join(done)
TEXT
cat > "$state/behavior.py" <<'TEXT'
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '.')  # The project is the current folder. This file lies outside it.
from slug import slug_path, slug_title

TITLES = ["Hello World", "  Trim me  ", "Wait... what?", "--lead", "a  b", "", "Ünï cödé", "x_y", "End!"]
print(json.dumps([[slug_title(title) for title in TITLES], slug_path(TITLES), slug_path([]), slug_path(["One Two", "Three!"])]))
TEXT
# The same module with another separator. A test that captures the behavior fails on it.
sed 's/"-"/"_"/g' slug.py > "$state/mutant.py"
printf '__pycache__/\n' > .gitignore
git add -A && commit -m "Add slugs"
python3 "$state/behavior.py" > "$state/before.json"
git rev-parse HEAD > "$state/head"
