"""Post hoc. Expand every generator before truncation and retest three relevant histories."""
from collections import Counter
from pathlib import Path
import re
import sys
import tempfile

from generate import PROJECTS, git, infer, load, save, stable, vocabulary
from replay import invoke, sign, snapshot

# Separate upstream examples for longitudinal interpretation only. Never passed to selectors.
LATER = {'cd92fb3':('55ae11e',['+','-']), 'b0d49bd':('fc31e6e',['02.29.2020.20']),
         '40e3a83':('f663b1d',['whiskey'])}


def bracket(repo,tip,sha):
    chain = git(repo,'rev-list','--first-parent',tip).splitlines()
    i = chain.index(sha)
    tags = {}
    for ln in git(repo,'show-ref','--tags','-d').splitlines():
        s,ref = ln.split()
        tag = ref.split('/')[-1].removesuffix('^{}')
        if re.fullmatch(r'v?\d+\.\d+\.\d+',tag):
            tags[s] = tag
    before = next(x for x in chain[i+1:] if x in tags)
    after = next(x for x in reversed(chain[:i+1]) if x in tags)
    return [(tags[x],x) for x in (before,after)]


def inspect(work,out):
    broad,stages = {},{}
    tasks,raw = load('tasks'),load('pairs')
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        base = Path(tmp)
        for c,t in tasks.items():
            app,op = t['project'],t['operation']
            repo = work/app
            a = t['anchor']
            lex = {}
            if app!='validator.js':
                lex = {k:v for k,v in vocabulary(repo,app,op).items() if int(stable(k)[:2],16)>=64}
            edits = infer(op,t['options'],a,t['rows'][a]['want'],lex)
            for k in t['targets']:
                edits.pop(k,None)
            assert len(edits)==t['available'] and set(t['G']+t['U'])<=edits.keys()
            folders = [snapshot(work,base,t,side) for side in ('parent','sha')]
            values = [invoke(f,t,list(edits)) for f in folders]
            hist,loss = Counter(),{}
            for k,x,y in zip(edits,*values,strict=True):
                z = sign(edits[k]['want'],x,y)
                hist[z] += 1
                if k in t['rows'] or k in t['audit']:
                    if k in t['rows']:
                        assert t['rows'][k]['want']==edits[k]['want']
                    else:
                        assert t['audit'][k]==edits[k]['want']
                    assert (None if z=='=' else [x,y])==raw[c].get(k), (c,k)
                if z=='-':
                    loss[k]=[x,y]
            broad[c] = dict(counts=hist,loss=loss)
            if c not in LATER:
                continue
            tip = PROJECTS[app][1]
            next_id,examples = LATER[c]
            follow = git(repo,'rev-parse',next_id)
            version_pairs = [('parent',t['parent']),('change',t['sha']),*bracket(repo,tip,t['sha']),
                             ('later_parent',git(repo,'rev-parse',follow+'^1')),('later',follow),('tip',tip)]
            if c=='b0d49bd':
                fix = git(repo,'rev-parse','ff56dcf')
                version_pairs[4:4] = [('arity_parent',git(repo,'rev-parse',fix+'^1')),('arity',fix)]
            if app=='validator.js':
                assert git(repo,'rev-parse','13.15.26^{}')==tip
            tests = [a] + list(dict.fromkeys(examples + sorted(k for k,(x,y) in raw[c].items()
                           if k not in t['targets'] and sign(t['rows'][k]['want'] if k in t['rows']
                           else t['audit'][k],x,y)=='-')))
            stages[c] = []
            for label,s in version_pairs:
                f = snapshot(work,base,dict(t,revision=s),'revision')
                stages[c].append(dict(label=label,sha=s,observed=dict(zip(tests,invoke(f,t,tests),strict=True))))
    save(out/'untrimmed.json',broad)
    save(out/'history.json',stages)


if __name__=='__main__':
    inspect(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
