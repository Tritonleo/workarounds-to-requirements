"""Retest every + or - witness on nearest stable first-parent tags. No searches are refitted."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

from domains import load, save
from evaluate import cases, table
from history import PROJECTS
from replay import build, observe, status, representation


def tagged(work, app):
    def git(*args):
        return subprocess.check_output(['git','-C',work/app,*args],text=True).splitlines()
    chain = git('rev-list','--first-parent',PROJECTS[app][2])
    tags = {}
    for line in git('show-ref','--tags','-d'):
        s,ref = line.split()
        tag = ref.removesuffix('^{}').split('/')[-1]
        if re.fullmatch(r'v?\d+\.\d+\.\d+',tag) and s in chain:
            tags[s] = tag
    return chain,tags


def retest(work,out):
    refs = {app:tagged(work,app) for app in PROJECTS}
    result = {}
    with tempfile.TemporaryDirectory(dir=work) as directory:
        for rev,key,ids,focus,h,f,a,sign,p,m,left in cases():
            if not (p or m):
                continue
            app = rev['project']
            chain,tags = refs[app]
            i = chain.index(rev['sha'])
            versions = [next(s for s in chain[i+1:] if s in tags),next(s for s in reversed(chain[:i+1]) if s in tags)]
            keys = sorted(p|m)
            result[key] = []
            for sha in versions:
                folder = build(work,rev,sha,Path(directory))
                out_rows = observe(folder,app,[ids[k] for k in keys])
                if any(isinstance(x,dict) for x in out_rows):
                    raise ValueError((key,'exception',sha))
                result[key].append(dict(sha=sha,tag=tags[sha],out=dict(zip(keys,out_rows,strict=True))))
            print(key,tags[versions[0]],tags[versions[1]],flush=True)
    save(out,result)


def report(check):
    evidence = load('tags.json')
    raw = load('observations.json')
    rows = []
    for rev,key,ids,focus,h,f,a,sign,p,m,left in cases():
        if not (p or m):
            continue
        x,y = evidence[key]
        assert set(x['out'])==set(y['out'])==p|m
        same = set()
        match = set()
        for k in p|m:
            pair = x['out'][k], y['out'][k]
            if status(ids[k],*pair)==sign[k]:
                same.add(k)
                if list(map(representation,pair))==list(map(representation,raw[key][k])):
                    match.add(k)
        rows.append(dict(project=rev['project'],case=key,before=x['tag'],after=y['tag'],
                         positive=len(p),negative=len(m),tag_plus=len(same&p),tag_minus=len(same&m),
                         same_positive=len(match&p),same_negative=len(match&m),
                         same_anchor=int(a in match&p),same_losses=' '.join(sorted(match&m))))
    table('tags',rows,check)
    print('matching losses:',sum(bool(t['same_negative']) for t in rows),
          'matching both:',sum(bool(t['same_negative'] and t['same_positive']) for t in rows))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,metavar='WORK')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    if args.run:
        retest(args.run.resolve(),args.out)
    else:
        report(args.check)
