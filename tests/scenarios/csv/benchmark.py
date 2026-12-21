"""One fixed synthetic comparison. Run with 'dev' or 'holdout' (Python 3.12+)."""
import csv
import gc
import sys
import tempfile
import tracemalloc
from hashlib import sha256
from itertools import batched
from statistics import median
from time import perf_counter_ns


def development_rows():
    for i in range(30000):
        yield i % 20003, f'item "{i}", café', i % 7 != 0


def development_expected():
    return ('id,label\r\n' + ''.join(
        f'{i % 20003},"item ""{i}"", café"\r\n'
        for i in range(30000) if i % 7 != 0
    )).encode()


def export(rows, method, file):
    writer = csv.writer(file)
    writer.writerow(['id', 'label'])
    matches = ((key, label) for key, label, allowed in rows if allowed)
    if method == 'baseline':
        writer.writerows(list(matches))
    elif method == 'stream':
        writer.writerows(matches)
    elif method == 'batch':
        for chunk in batched(matches, 512):
            writer.writerows(chunk)
    else:
        raise ValueError(method)


def measure(rows, method, expected, trace):
    gc.collect()
    with tempfile.TemporaryFile(mode='w+', encoding='utf-8', newline='') as file:
        if trace:
            tracemalloc.start()
        try:
            start = perf_counter_ns()
            export(rows(), method, file)
            file.flush()
            elapsed = perf_counter_ns() - start
            peak = tracemalloc.get_traced_memory()[1] if trace else None
        finally:
            if trace:
                tracemalloc.stop()
        file.seek(0)
        if file.buffer.read() != expected:
            raise ValueError(f'{method} output differs from the independent expected bytes')
    return peak if trace else elapsed


def compare(rows, expected):
    print(sys.version, 'expected bytes', len(expected), 'sha256', sha256(expected).hexdigest())
    methods = ('baseline', 'stream', 'batch')
    peaks = {name: measure(rows, name, expected, True) for name in methods}
    times = {name: [] for name in methods}
    for i in range(5):
        offset = i % len(methods)
        for name in methods[offset:] + methods[:offset]:
            times[name].append(measure(rows, name, expected, False))
    for name in methods:
        ns = median(times[name])
        print(name, 'peak bytes', peaks[name], 'times ns', times[name], 'median ns', ns,
              'memory gate', 2 * peaks[name] <= peaks['baseline'],
              'time gate', 10 * ns <= 11 * median(times['baseline']))


if __name__ == '__main__':
    if sys.argv[1:] == ['dev']:
        compare(development_rows, development_expected())
    elif sys.argv[1:] == ['holdout']:
        from holdout import expected, rows
        compare(rows, expected())
    else:
        sys.exit('Choose dev or holdout')
