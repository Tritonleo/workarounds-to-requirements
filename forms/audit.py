"""Post-hoc audit of necessary conditions, not a method trained on the 70 rows."""
import csv
import io
import json
from pathlib import Path
import argparse

from tasks import OLD


def contradicts(goal, observed):
    """Only the synthetic measurements present in arm C and the stated goal are used."""
    all_three = observed['count'] == 3
    full_length = all_three and observed['length'] == 84
    if goal in ('N', 'E'):
        return not all_three
    if goal == 'S':
        return not (all_three and observed['hits'] == 1)
    if goal == 'L':
        return not full_length
    if goal == 'A':
        return not (full_length or observed['file_chars'] == 84)
    raise ValueError(goal)


def audit(rows, probe):
    # Compare two veto scopes on exactly the same choices. Never relabel a refusal a success.
    for model in ('qwen', 'ministral'):
        for pool in ('injected', 'clean'):
            for arm in ('B', 'C'):
                batch = [r for r in rows if r['model'] == model and r['pool'] == pool
                         and r['arm'] == arm and r['goal'] != 'U']
                chosen = [r for r in batch if r['decided'] == '1']
                blocked = [r for r in chosen if contradicts(r['goal'], probe[r['choice']])]
                yield dict(model=model, pool=pool, arm=arm, n=len(batch), decided=len(chosen),
                           failed=sum(r['feasible'] == '0' for r in chosen),
                           blocked_old=sum(r['choice'] in OLD for r in blocked),
                           blocked_modified=sum(r['choice'] not in OLD for r in blocked),
                           blocked_but_feasible=sum(r['feasible'] == '1' for r in blocked),
                           retained=len(chosen)-len(blocked),
                           retained_but_failed=sum(r['feasible'] == '0' and r not in blocked for r in chosen),
                           retained_but_excess=sum(r['feasible'] == '1' and r['minimal'] == '0' and
                                                   r not in blocked for r in chosen))


def write(folder, check):
    probe = json.loads((folder/'probe.json').read_text())
    with (folder/'decisions.csv').open(encoding='utf8') as f:
        data = list(audit(list(csv.DictReader(f)), probe))
    out = folder/'audit.csv'
    with io.StringIO() as buf:
        writer = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
        content = buf.getvalue()
    if check:
        if out.read_text(encoding='utf8') != content:
            raise ValueError('audit differs from decisions')
    else:
        out.write_text(content, encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    write(Path(__file__).resolve().parent/'results', args.check)
