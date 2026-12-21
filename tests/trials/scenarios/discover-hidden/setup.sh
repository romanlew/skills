source "$(dirname "$0")/../base.sh"
# A small path from a command to printed output, so there is a flow to explain.
cat > export.py <<'TEXT'
import csv
import sys

from report import export_ids


def load(path):
    with open(path, newline="") as handle:
        return [(int(row["id"]), row["kind"]) for row in csv.DictReader(handle)]


def main(argv):
    path, category, page = argv[1], argv[2], int(argv[3])
    rows = load(path)
    ids = export_ids(rows, category, page)
    if not ids:
        print("no rows on this page", file=sys.stderr)
        return 1
    print(",".join(str(item) for item in ids))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
TEXT
printf 'id,kind\n8,fruit\n2,veg\n1,fruit\n5,fruit\n' > rows.csv
printf '__pycache__/\n' > .gitignore
git add . && commit -m "Add report export with a command"
git rev-parse HEAD > "$2/head"
