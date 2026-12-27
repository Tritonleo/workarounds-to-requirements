"""Exploratory stability check, after the primary design. Same feature function and budget."""
import argparse
from pathlib import Path
import json
from random import Random

from generate import DOMAINS, SEEDS, greedy, space
from variants import PATHS, session
from play import exercise, project


def ties(domain):
    pool = list(space(domain))
    return [greedy(domain, Random(i).sample(pool, len(pool))) for i in range(SEEDS)]


def run(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    output = {}
    for d in DOMAINS:
        suites = ties(d)
        cases = list(dict.fromkeys(c for suite in suites for c in suite))
        group = dict(tests=cases, indices=[[cases.index(c) for c in s] for s in suites], paths={})
        for p in PATHS[d]:
            with session(source, d, p) as app:
                group['paths'][p] = [project(d, c, exercise(app, d, p, c)) for c in cases]
            print(d, p, len(cases), flush=True)
        output[d] = group
    (dest/'ties.json').write_text(json.dumps(output, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('zip', type=Path)
    cli.add_argument('dest', type=Path)
    args = cli.parse_args()
    run(args.zip.resolve(), args.dest.resolve())
