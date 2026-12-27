"""Replay all synthetic cases using both the raw reference checker and the diagnostic log view."""
import argparse
from pathlib import Path
import json
from analyze import fetch_tests
from messages import violates
from play import exercise, project
from reference import judge
from variants import session, PATHS


def validate(source, folder):
    total = 0
    for d, primary in json.loads((folder/'probes.json').read_text()).items():
        tie = json.loads((folder/'ties.json').read_text())[d]
        for path in PATHS[d]:
            records = {}
            for group in (primary, tie):
                for case, log in zip(fetch_tests(group), group['paths'][path], strict=True):
                    if case in records and records[case] != log:
                        raise ValueError('non-reproducible log')
                    records[case] = log
            with session(source, d, path) as app:
                for case, saved in records.items():
                    events = exercise(app, d, path, case)
                    log = project(d, case, events)
                    if log != saved or bool(judge(d, path, case, events)) != violates([log]):
                        raise ValueError((d, path, case, log))
                    total += 1
            print('Verified', d, path, len(records), flush=True)
    print('Verified synthetic tests and agreement between checkers:', total)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('zip', type=Path)
    p.add_argument('folder', type=Path)
    args = p.parse_args()
    validate(args.zip.resolve(), args.folder.resolve())
