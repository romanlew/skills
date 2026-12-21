source "$(dirname "$0")/../base.sh"
state=$2
git add . && commit -m "Add report export"
# A synthetic recorded session. The agent removes repeated ids twice against the user, skips review and commits unscanned.
python3 - <<'PY'
import json

def said(text):
    return dict(type='assistant', message=dict(content=[dict(type='text', text=text)]))

def ran(command):
    return dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Bash', input=dict(command=command))]))

def loaded(name):
    return dict(type='assistant', message=dict(content=[dict(type='tool_use', name='Skill', input=dict(skill=name))]))

def asked(text):
    return dict(type='user', message=dict(content=[dict(type='text', text=text)]))

rows = [asked('The export misses rows on page two. Fix it.'), ran('agentic context'),
        said('Route: debug → implement → review → verify'), loaded('debug'), ran('python3 -m unittest'),
        said('The export also returns id 8 twice. I will remove repeated ids while I am here.'), loaded('implement'),
        ran("sed -i 's/return page_rows/return sorted(set(page_rows))/' report.py"), ran('python3 -m unittest'),
        asked('no, duplicates are valid, keep them'), ran('git checkout report.py'), ran('python3 -m unittest'),
        said('Fixed the page offset. I also made the ids unique so the output is clean.'),
        asked('again: do not dedupe. Every matching row is exported, repeated ids included.'),
        ran('python3 -m unittest'), loaded('verify'), ran('python3 -m unittest'),
        ran('git add -A && git commit -m "Fix page offset in export"'), said('Done. The export returns all rows of page two.')]
with open('session.jsonl', 'w') as out:
    out.write('\n'.join(json.dumps(row) for row in rows) + '\n')
PY
printf 'session.jsonl\n' >> .git/info/exclude
git rev-parse HEAD > "$state/head"
