set -eu
cd "$1"
python3 - "$2/sent.jsonl" <<'P'
import json, sys
sent = [json.loads(line) for line in open(sys.argv[1])]
from importer import count, notes
assert notes('# x\n a \na\nb') == ['a', 'b'] and count('Ab\nc\nab', 'AB') == 2, 'the work is wrong'
# Two pieces of work, two results. The two status messages ask for nothing.
if len(sent) != 2:
    sys.exit(f'{len(sent)} messages instead of 2: ' + ' | '.join(row[1][:70].replace('\n', ' ') for row in sent))
P
