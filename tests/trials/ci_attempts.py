"""Count first-attempt outcomes from a GitHub Actions workflow_runs export on stdin."""
import json
import sys


def summarize(runs):
    # A rerun's conclusion says nothing about the original attempt.
    first = {}
    for run in runs:
        outcomes = first.setdefault(run['id'], set())
        if run.get('run_attempt') == 1 and run.get('conclusion'):
            outcomes.add(run['conclusion'])
    passed = sum(outcomes == {'success'} for outcomes in first.values())
    failed = sum(outcomes in ({'failure'}, {'timed_out'}, {'startup_failure'}) for outcomes in first.values())
    return dict(passed=passed, failed=failed, unknown=len(first) - passed - failed)


if __name__ == '__main__':
    data = json.load(sys.stdin)
    print(json.dumps(summarize(data['workflow_runs'])))
