"""Post-design robustness check using the nearest stable tags on the same first-parent chain."""
import argparse
from pathlib import Path
import re
import subprocess

from cases import examples_by_id, tasks
from replay import render, dump
from markup import normal
from screen import PINS


def stable(repo):
    def git(*args):
        return subprocess.check_output(['git', '-C', repo, *args], text=True).splitlines()
    chain = git('rev-list', '--first-parent', PINS[repo.name])
    tags = {}
    for line in git('show-ref', '--tags', '-d'):
        sha, ref = line.split()
        tag = ref.removesuffix('^{}').split('/')[-1]
        if re.fullmatch(r'v\d+\.\d+\.\d+', tag) and sha in chain:
            tags[sha] = tag
    return chain, tags


def collect(root):
    ex = examples_by_id()
    revs = {name: stable(root/name) for name in PINS}
    result, cache = {}, {}
    for t in tasks():
        app = t['project']
        chain, tags = revs[app]
        i = chain.index(t['sha'])
        old = next(c for c in chain[i+1:] if c in tags)
        new = next(c for c in reversed(chain[:i+1]) if c in tags)
        for sha in [old, new]:
            if sha not in cache:
                values = render(root, app, sha, dump([x['markdown'] for x in ex.values()]))
                cache[sha] = {k: v for k,v in zip(ex,values,strict=True)
                              if normal(v) != normal(ex[k]['html'])}
        result[t['case']] = {side: dict(tag=tags[sha], sha=sha, delta=cache[sha])
                             for side,sha in [('old', old), ('new',new)]}
        print(t['case'], tags[old], tags[new], flush=True)
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work', type=Path)
    cli.add_argument('out', type=Path)
    args = cli.parse_args()
    args.out.write_text(dump(collect(args.work.resolve())), encoding='utf8')
