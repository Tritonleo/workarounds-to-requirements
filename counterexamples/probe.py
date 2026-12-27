"""Collect diagnostic observations. This script does not open the reference CSV files."""
import argparse
import json
from pathlib import Path
import time

from generate import DOMAINS, suites
from variants import PATHS, session
from play import exercise, project
from messages import ARMS, requests


def collect(source, brief):
    result = {}
    start = time.monotonic()
    for domain in DOMAINS:
        cases, maps, paths = [], {}, {}
        for name, suite in suites(domain).items():
            if brief and name not in ARMS:
                continue
            for case in suite:
                if case not in cases:
                    cases.append(case)
            maps[name] = [cases.index(case) for case in suite]
        result[domain] = dict(tests=cases, suites=maps, paths=paths)
        for p in PATHS[domain]:
            with session(source, domain, p) as app:
                paths[p] = [project(domain, c, exercise(app, domain, p, c)) for c in cases]
            print(domain, p, len(cases), round(time.monotonic()-start, 1), flush=True)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('zip', type=Path)
    cli.add_argument('dest', type=Path)
    cli.add_argument('--brief', action='store_true')
    args = cli.parse_args()
    result = collect(args.zip.resolve(), args.brief)
    args.dest.mkdir(parents=True, exist_ok=True)
    name = 'brief.json' if args.brief else 'probes.json'
    (args.dest/name).write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':'))+'\n')
    print('Distinct prompts', len(list(requests(result))))
