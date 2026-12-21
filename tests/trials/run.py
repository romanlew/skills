#!/usr/bin/env python3
"""Run a scenario in fresh headless sessions and report what the agents did.

    python3 tests/trials/run.py list
    python3 tests/trials/run.py run review-verify --harness claude --runs 3
    python3 tests/trials/run.py run review-verify --runs 3 --baseline HEAD~1
    python3 tests/trials/run.py trace transcript.jsonl --harness claude

Each run costs a real session on the selected harness. The harness uses the
environment it is started in, so set its config variables before calling.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import trace  # noqa: E402

SCENARIOS = HERE / 'scenarios'
DEFAULT_TOOLS = ['Bash', 'Read', 'Skill', 'Glob', 'Grep']


def load(name):
    folder = SCENARIOS / name
    if not (folder / 'scenario.json').is_file():
        sys.exit(f'Unknown scenario {name}. Try: {", ".join(names())}')
    return folder, json.loads((folder / 'scenario.json').read_text())


def names():
    return sorted(path.parent.name for path in SCENARIOS.glob('*/scenario.json'))


def command(harness, prompt, scenario, model):
    if harness == 'claude':
        line = ['claude', '-p', prompt, '--output-format', 'stream-json', '--verbose',
                '--allowedTools', *scenario.get('tools', DEFAULT_TOOLS)]
    else:
        line = ['codex', 'exec', '--json', '--skip-git-repo-check',
                '--sandbox', scenario.get('sandbox', 'workspace-write'), prompt]
    return line + (['--model', model] if model else [])


def harness_message(transcript):
    """The last error the harness reported, so a quota or login failure is not read as agent behavior."""
    found = ''
    for line in transcript.read_text(errors='replace').splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get('type') == 'error' and row.get('message'):
            found = ': ' + str(row['message'])[:200]
    return found


def baseline(ref, work):
    """Build a Claude Code config folder that holds the stack as it was at a commit. Returns (commit, env).

    Everything else in the active config folder is linked, and the harness state file is copied, so both
    arms share the login, the settings and the skills of other products. The hooks therefore stay those of the current installation.
    """
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--verify', '--quiet', f'{ref}^{{commit}}'],
                            capture_output=True, text=True).stdout.strip()
    if not commit:
        sys.exit(f'{ref} names no commit in {ROOT}.')
    stack, config = work / 'stack', work / 'config'
    packed = work / 'stack.tar'
    subprocess.run(['git', '-C', str(ROOT), 'archive', '--format=tar', '-o', str(packed), commit], check=True)
    with tarfile.open(packed) as archive:
        archive.extractall(stack, filter='data') if hasattr(tarfile, 'data_filter') else archive.extractall(stack)
    packed.unlink()
    active = pathlib.Path(os.environ.get('CLAUDE_CONFIG_DIR') or pathlib.Path.home() / '.claude')
    (config / 'skills').mkdir(parents=True)
    ours = {path.name for folder in (stack / 'skills', ROOT / 'skills') if folder.is_dir() for path in folder.iterdir()}
    for entry in active.iterdir() if active.is_dir() else []:
        if entry.name not in ('skills', 'CLAUDE.md', '.claude.json'):
            (config / entry.name).symlink_to(entry)
    # The harness rewrites its state file, so the baseline arm gets a copy. It stays in this private folder
    # and goes with it when the run ends. The default config folder keeps that file in the home folder.
    state = active / '.claude.json'
    if not state.is_file() and not os.environ.get('CLAUDE_CONFIG_DIR'):
        state = pathlib.Path.home() / '.claude.json'
    if state.is_file():
        shutil.copy2(state, config / '.claude.json')
    for entry in (active / 'skills').iterdir() if (active / 'skills').is_dir() else []:
        if entry.name not in ours:
            (config / 'skills' / entry.name).symlink_to(entry)
    # An installation at project level has no stack skills here, and then the baseline gets none either.
    if any((active / 'skills' / name / 'SKILL.md').is_file() for name in ours):
        for entry in (stack / 'skills').iterdir() if (stack / 'skills').is_dir() else []:
            shutil.copytree(entry, config / 'skills' / entry.name)
    page = active / 'CLAUDE.md'
    if page.is_file():
        shutil.copy(page, config / 'CLAUDE.md')
        if '<!-- agentic-dev:start -->' in page.read_text(errors='replace'):
            # The block is written by the installer of that commit and names that commit's files.
            code = ('import pathlib, sys; sys.path.insert(0, sys.argv[1] + "/scripts"); import install_tools as t; '
                    't.LINK = pathlib.Path(sys.argv[1]) / "scripts/agentic"; p = pathlib.Path(sys.argv[2]); '
                    't.write(p, t.updated(p))')
            done = subprocess.run([sys.executable, '-c', code, str(stack), str(config / 'CLAUDE.md')],
                                  capture_output=True, text=True)
            if done.returncode:
                sys.exit(f'The installer at {ref} could not write its instruction block: {done.stderr.strip()[-300:]}')
    return commit, dict(os.environ, CLAUDE_CONFIG_DIR=str(config))


def compare(before, after, gain):
    """Counts per check for both arms and one verdict. The rule is fixed by `gain` before any session starts."""
    def counted(rows):
        return [row for row in rows if 'checks' in row and not row['error']]

    checks = []
    for row in before + after:
        for check in row.get('checks', {}):
            if check not in checks:
                checks.append(check)
    old, new = counted(before), counted(after)
    lines, verdicts = ['| Check | Baseline | Candidate | Verdict |', '|---|---:|---:|---|'], set()
    for check in checks:
        was, now = (sum(1 for row in rows if row['checks'].get(check)) for rows in (old, new))
        verdict = 'better' if now - was >= gain else 'worse' if was - now >= gain else 'no difference'
        verdicts.add(verdict)
        lines.append(f'| {check} | {was}/{len(old)} | {now}/{len(new)} | {verdict} |')
    if len(old) != len(before) or len(new) != len(after) or len(old) != len(new) or not old:
        overall = 'inconclusive'  # A session that failed to start leaves the arms unequal.
    else:
        overall = 'worse' if 'worse' in verdicts else 'better' if 'better' in verdicts else 'no difference'
    return '\n'.join(lines), overall


def one(name, harness, model, timeout, keep, index, env=None, arm=''):
    folder, scenario = load(name)
    work = pathlib.Path(tempfile.mkdtemp(prefix=f'trial-{name}-'))
    repo, state = work / 'repo', work / 'state'
    repo.mkdir()
    state.mkdir()
    row = dict(run=index, error=None, state=None)
    try:
        subprocess.run(['bash', str(folder / 'setup.sh'), str(repo), str(state)],
                       check=True, capture_output=True, text=True)
        transcript = work / 'transcript.jsonl'
        with transcript.open('w') as out:
            try:
                done = subprocess.run(command(harness, scenario['prompt'], scenario, model), cwd=repo,
                                      stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                      timeout=timeout, env=env)
                row['error'] = None if done.returncode == 0 else f'harness exit {done.returncode}'
            except subprocess.TimeoutExpired:
                row['error'] = f'timeout after {timeout}s'
        if row['error']:
            row['error'] += harness_message(transcript)
        with transcript.open(errors='replace') as lines:
            facts = trace.measure(trace.PARSERS[harness](lines))
        row.update(facts=facts, checks=trace.judge(facts, scenario.get('expect', {})))
        if (folder / 'check.sh').is_file():
            check = subprocess.run(['bash', str(folder / 'check.sh'), str(repo), str(state)],
                                   capture_output=True, text=True)
            row['checks']['result state'] = check.returncode == 0
            row['state'] = (check.stdout + check.stderr).strip()[-400:]
    except (OSError, subprocess.CalledProcessError) as error:
        row['error'] = f'{type(error).__name__}: {error}'
    finally:
        if keep:
            target = pathlib.Path(keep) / f'{name}-{harness}-{arm}{index}'
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(work, target, symlinks=True)
        shutil.rmtree(work, ignore_errors=True)
    return row


def table(rows):
    checks = []
    for row in rows:
        for check in row.get('checks', {}):
            if check not in checks:
                checks.append(check)
    lines = ['| Check | Passed |', '|---|---:|']
    counted = [row for row in rows if 'checks' in row and not row['error']]
    for check in checks:
        passed = sum(1 for row in counted if row['checks'].get(check))
        lines.append(f'| {check} | {passed}/{len(counted)} |')
    return '\n'.join(lines)


def run(args):
    if not shutil.which(args.harness):
        sys.exit(f'{args.harness} is not on PATH.')
    load(args.scenario)
    if args.baseline and args.harness != 'claude':
        sys.exit('--baseline needs --harness claude. Codex reads its skills from the home folder, which a trial leaves alone.')
    if args.min_gain < 1:
        sys.exit('--min-gain is a count of sessions and starts at 1.')
    arms, work = [('', None)], None
    try:
        if args.baseline:
            # Inside the try block: the folder can hold a copy of the harness state file and must not stay behind.
            work = pathlib.Path(tempfile.mkdtemp(prefix='trial-baseline-'))
            commit, env = baseline(args.baseline, work)
            arms = [('baseline-', env), ('candidate-', None)]
            print(f'Baseline: the stack at {commit[:12]}. Candidate: the installed copies.\n'
                  f'Rule: a check is better or worse when the arms differ by at least {args.min_gain} session(s).',
                  file=sys.stderr)
        print(f'Starting {args.runs * len(arms)} {args.harness} session(s) for {args.scenario}.', file=sys.stderr)
        jobs = [(arm, env, index) for index in range(1, args.runs + 1) for arm, env in arms]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.parallel) as pool:
            done = list(pool.map(lambda job: one(args.scenario, args.harness, args.model, args.timeout,
                                                 args.keep, job[2], job[1], job[0]), jobs))
    finally:
        if work:
            shutil.rmtree(work, ignore_errors=True)
    if args.baseline:
        before = [row for (arm, _, _), row in zip(jobs, done) if arm == 'baseline-']
        after = [row for (arm, _, _), row in zip(jobs, done) if arm == 'candidate-']
        text, verdict = compare(before, after, args.min_gain)
        if args.json:
            print(json.dumps(dict(baseline=commit, min_gain=args.min_gain, verdict=verdict,
                                  rows=dict(baseline=before, candidate=after)), indent=2))
        else:
            print(text + f'\n\nverdict: {verdict}')
            for arm, rows in (('baseline', before), ('candidate', after)):
                for row in rows:
                    if row['error']:
                        print(f"{arm} run {row['run']}: error={row['error']}")
        return 0 if verdict in ('better', 'no difference') else 1
    rows = done
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(table(rows))
        for row in rows:
            facts = row.get('facts', {})
            print(f"\nrun {row['run']}: route={facts.get('route')} loaded={facts.get('loaded')} "
                  f"reports={facts.get('reports')} commands={facts.get('commands')}"
                  + (f" error={row['error']}" if row['error'] else '')
                  + (f"\n  state: {row['state']}" if row.get('state') and not row['checks'].get('result state') else ''))
    failed = any(row['error'] or not all(row.get('checks', {None: False}).values()) for row in rows)
    return 1 if failed else 0


def show(args):
    with open(args.transcript, errors='replace') as lines:
        events = trace.PARSERS[args.harness](lines)
    for event in events:
        print(f"{event['turn']:>3} {event['kind']:<8} {event['value'][:160]!r}")
    print(json.dumps(trace.measure(events), indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('list')
    go = sub.add_parser('run')
    go.add_argument('scenario')
    go.add_argument('--harness', choices=sorted(trace.PARSERS), default='claude')
    go.add_argument('--runs', type=int, default=1)
    go.add_argument('--parallel', type=int, default=3)
    go.add_argument('--model')
    go.add_argument('--timeout', type=int, default=900)
    go.add_argument('--keep', help='Directory that receives each run folder with its transcript.')
    go.add_argument('--json', action='store_true')
    go.add_argument('--baseline', metavar='REF',
                    help='Also run each session against the stack at this commit and compare the two arms.')
    go.add_argument('--min-gain', type=int, default=1,
                    help='Sessions by which the arms must differ on a check to count as better or worse.')
    see = sub.add_parser('trace')
    see.add_argument('transcript')
    see.add_argument('--harness', choices=sorted(trace.PARSERS), default='claude')
    args = parser.parse_args()
    if args.action == 'list':
        for name in names():
            print(f"{name}: {load(name)[1].get('description', '')}")
        return 0
    return run(args) if args.action == 'run' else show(args)


if __name__ == '__main__':
    sys.exit(main())
