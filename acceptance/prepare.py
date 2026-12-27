"""Create hand-written controls, visible perturbations and separate acceptance inputs."""
from datetime import datetime, date, time
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tomllib

from cards import CARDS
from common import normalize, INVALID, save

PROJECTS = {'toml':'uiri/toml', 'tomli':'hukkin/tomli', 'tomlkit':'python-poetry/tomlkit'}
SUITE = '369cc3ae275fd76b6e21780ebf87609e5b2a951a'


def git(repo, *args):
    return subprocess.check_output(['git','-C',repo,*args]).decode().strip()


def official(x):
    if isinstance(x, list):
        return list(map(official,x))
    if set(x)=={'type','value'} and isinstance(x['type'],str):
        t, v = x['type'], x['value']
        f = {'string':str, 'integer':int, 'float':float, 'bool':lambda s:s=='true',
             'datetime':datetime.fromisoformat, 'datetime-local':datetime.fromisoformat,
             'date-local':date.fromisoformat, 'time-local':time.fromisoformat}
        return normalize(f[t](v))
    return {k:official(v) for k,v in x.items()}


def reference(text):
    try:
        return normalize(tomllib.loads(text))
    except tomllib.TOMLDecodeError:
        return INVALID


def build(work,out):
    import rtoml
    out.mkdir(exist_ok=True, parents=True)
    base = work/'tests'
    def manifest(v):
        return {p for p in (base/f'files-toml-{v}').read_text().splitlines()
                if p.endswith('.toml') and not p.startswith('invalid/encoding/')}
    core, future = manifest('1.0.0'), manifest('1.1.0')
    items, lookup, tasks, disagreements = {}, {}, {}, []
    def add(k,s,source,expected=None):
        if s in lookup:
            return lookup[s]
        ref = reference(s)
        if expected is not None:
            assert ref == expected, (k,source,expected,ref)
        assert k not in items
        items[k] = dict(text=s, want=ref, source=source)
        lookup[s] = k
        return k

    for i,p in enumerate(sorted(core)+sorted(future-core)):
        s = (base/p).read_bytes().decode()
        gold = None
        if p in core:
            gold = INVALID if p.startswith('invalid/') else official(json.loads((base/p).with_suffix('.json').read_text()))
        key = add('s'+str(i),s,p,gold)
        if key != 's'+str(i):
            items['s'+str(i)] = dict(text=s,want=gold if gold is not None else reference(s),source=p)
    # Every selectable and held-out input within a task is unique by exact text.
    public = list(items)
    for app, rows in CARDS.items():
        for c,src,goal,guards,*examples in rows:
            def resolve(t,k):
                if isinstance(t,int):
                    return 's'+str(t)
                return add(c+'.'+k,t,'task')
            a,b,h,j = [resolve(t,k) for t,k in zip(examples,'abhj',strict=True)]
            visible, hidden, used = {}, {}, set()
            def place(dest,k,r,fam):
                s = items[k]['text']
                if s in used:
                    return
                used.add(s)
                dest[k] = [r,fam]
            for k in (a,b):
                place(visible,k,'T',k)
            for k in (h,j):
                place(hidden,k,'T',k)
            assert len(used)==4, c
            for k in (a,b):
                s = items[k]['text']
                for op,doc in [('comment','# config\n'+s),('root','app_id = 7\n'+s),
                               ('section','[sample]\n'+s),('eol',s[:-1] if s.endswith('\n') else s+'\n'),
                               ('indent','  '+s),('end',s+'\n# end\n')]:
                    if (reference(doc)==INVALID) == (items[k]['want']==INVALID):
                        place(visible, add(k+'.'+op,doc,'edit'), 'T', k)
                # Stress transfer to a different file context. Score novel h,j separately as well.
                doc = 'mode_flag = true\n\n# stored configuration\n'+s+'\n'
                assert (reference(doc)==INVALID) == (items[k]['want']==INVALID)
                place(hidden,add(k+'.stored',doc,'context'),'T',k)
            g = ['s'+str(i) for i in guards]
            for k in g:
                place(visible,k,'P',k)
                assert visible[k][0]=='P'
            for k in public:
                p = items[k]['source']
                r = 'P' if p in core & future else 'M'
                dst = visible if sha256(p.encode()).digest()[0] < 64 else hidden
                place(dst,k,r,k)
            # Prefer an unmodified author example for H. If neither example is authored,
            # H gets the reconstructed report instead. Report the all-author subset separately.
            first = b if src=='A' and isinstance(examples[1],int) else a
            repo = work/app
            sha = git(repo,'rev-parse',c)
            meta = dict(project=app, sha=sha, parent=git(repo,'rev-parse',c+'^1'),
                        day=git(repo,'show','-s','--format=%cs',sha),
                        title=git(repo,'show','-s','--format=%s',sha), goal=goal, src=src)
            tasks[c] = dict(meta, anchor=a, manual=[first,*g], pure=int(src!='A' or first==b),
                            fixed=[a,b,*g[:2]], novel=[h,j], visible=visible, hidden=hidden)
    targets = {k for t in tasks.values() for scope in ['visible','hidden']
               for k,(r,f) in t[scope].items() if r=='T'}
    for k in sorted(targets):
        try:
            v = normalize(rtoml.loads(items[k]['text']))
        except rtoml.TomlParsingError:
            v = INVALID
        if v != items[k]['want']:
            disagreements.append([k,v])
    print(len(tasks),'tasks,',len(items),'records,',len(targets),'distinct target IDs,',
          len(disagreements),'Rust discrepancies')
    save(out/'oracle_check.json',disagreements)
    save(out/'inputs.json',items)
    save(out/'tasks.json',tasks)


if __name__ == '__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
