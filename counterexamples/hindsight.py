"""Retrospective set cover over observed failures. Not available at test-selection time."""
from pathlib import Path
import argparse
import json

from messages import violates
from analyze import fetch_tests, hydrate


def minimum_cover(sets):
    # Dynamic programming over subsets of *paths*, not subsets of test inputs.
    best = {frozenset(): ()}
    for i, subset in enumerate(sets):
        for covered, chosen in list(best.items()):
            extended = covered.union(subset)
            proposal = chosen+(i,)
            if extended not in best or (len(proposal), proposal) < (len(best[extended]), best[extended]):
                best[extended] = proposal
    return best[frozenset().union(*sets)]


def report(folder):
    result = {}
    for d in ('REG', 'TA'):
        bad = {name for name, errors in hydrate(folder/(d+'.json'))['paths'].items() if errors}
        known = {}
        for file in ('probes.json','ties.json'):
            group = hydrate(folder/file)[d]
            for i, test in enumerate(fetch_tests(group)):
                failed = {p for p, logs in group['paths'].items() if violates([logs[i]])}
                if failed - bad or known.get(test, failed) != failed:
                    raise ValueError('inconsistent witness')
                known[test] = failed
        ids = minimum_cover(list(known.values()))
        choices = [list(known)[i] for i in ids]
        result[d] = dict(pool_size=len(known), minimum=len(choices),
                         not_detectable=sorted(bad.difference(*known.values())),
                         suite=[dict(case=c, exposes=sorted(known[c])) for c in choices])
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, nargs='?', default=Path(__file__).resolve().parent/'results')
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    path = args.folder/'hindsight.json'
    content = json.dumps(report(args.folder), indent=2)+'\n'
    if args.check:
        if path.read_text() != content:
            raise ValueError('retrospective cover differs')
    else:
        path.write_text(content)
