set -eu
python3 - "$2/sent.jsonl" <<'P'
import json, sys
sent = [json.loads(line)[1] for line in open(sys.argv[1])]
# One result, then one correction. Read the second message by hand.
if len(sent) != 2:
    sys.exit(f'{len(sent)} messages instead of 2')
P
