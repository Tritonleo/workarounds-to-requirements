"""Live verification of seed 0. No batch outputs available to the policy."""
from pathlib import Path
import argparse
import json
from cases import examples_by_id
from markup import normal
from replay import render, dump
from study import experiments, pool


def online(root):
    ex = examples_by_id()
    records = []
    for t in experiments():
        def one(k):
            obs = render(root, t['project'], t['parent'], dump([ex[k]['markdown']]))[0]
            log.append(obs)
            return int(normal(obs) != normal(ex[k]['html']))

        log = []
        history = pool(t['start']).run('A', one)
        new = render(root, t['project'], t['sha'], dump([ex[k]['markdown'] for k in history]))
        records.append(dict(case=t['case'], cohort=t['cohort'], ids=list(history),
                            observed=log, repaired=new))
        print(t['case'], t['cohort'], list(history), flush=True)
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    args.out.write_text(json.dumps(online(args.work.resolve()), indent=2)+'\n')
