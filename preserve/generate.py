"""Construct guard candidates from a task and public specifications only."""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys

from cards import PROJECTS, WORDS, FIELDS
from fields import expect, grid, mutate
from strategy import CAP, rank, relation, stable
from hand import PAIRS

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'results'


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n')


def load(name):
    return json.loads((DATA/(name+'.json')).read_text())


def git(repo,*args):
    return subprocess.check_output(['git','-C',repo,*args]).decode().strip()


def source(repo,app,path):
    return git(repo,'show',PROJECTS[app][1]+':'+path)


def vocabulary(repo,app,op):
    if app=='pluralize':
        text = source(repo,app,'test.js').split('var BASIC_TESTS = [')[1].split('];')[0]
    else:
        text = source(repo,app,'test_inflection.py').split('SINGULAR_TO_PLURAL:')[1].split('\n)')[0]
    pairs = re.findall(r"""['"]([a-z]{2,})['"],\s*['"]([a-z]{2,})['"]""",text)
    # Do not use a surface form with conflicting target labels.
    mapping = defaultdict(set)
    for a,b in pairs:
        if op=='singular':
            a,b = b,a
        mapping[a].add(b)
        mapping[b].add(b)
    return {a:b for a,b in (pairs if op=='plural' else [(y,x) for x,y in pairs])
            if len(mapping[a])==len(mapping[b])==1}


def strips(repo,op,opt):
    """Use literal values from labeled test arrays only, never run upstream tests."""
    fname = 'test/validators/isLength.test.js' if op=='isLength' else 'test/validators.test.js'
    data = source(repo,'validator.js',fname)
    probes = {}
    for block in data.split("validator: '"+op+"'")[1:]:
        body = block.split('});',1)[0]
        for label,values in re.findall(r'\b(valid|invalid):\s*\[(.*?)\]',body,re.S):
            for x in re.findall(r"""(?:^|[,\n])\s*'([^'\n\\]*)'\s*(?=,|$)""",values):
                if len(x)>60 or '@' in x or '://' in x:
                    continue
                if expect(op,x,opt)==(label=='valid'):
                    probes[x] = label=='valid'
    return probes


def infer(op,opt,anchor,want,lexicon):
    """No task IDs, second target, source diffs or test labels available here."""
    def proposals():
        if isinstance(want,bool):
            for family,y in mutate(anchor):
                yield family,y,expect(op,y,opt),'edit'
        else:
            yield 'identity',want,want,'identity'
            for a,b in lexicon.items():
                yield 'dictionary',a,b,'retrieved'
                yield 'capitalize',a.capitalize(),b.capitalize(),'case'
                yield 'identity',b,b,'identity'
                yield 'cap-stable',b.capitalize(),b.capitalize(),'identity'
    rows = {}
    for kind,y,value,origin in proposals():
        if y.lower()==anchor.lower() or y in rows:
            continue
        rule,score = relation(anchor,want,y,value)
        rows[y] = dict(want=value,rule=rule,score=score,op=kind,origin=origin)
    return rows


def generate(work,out):
    out.mkdir(parents=True,exist_ok=True)
    tasks = {}
    for app in PROJECTS:
        repo = work/app
        probes = ([(c,op,{},a+' → '+b,[a,a.capitalize(),a.upper()],b) for c,op,a,b in WORDS[app]]
                  if app in WORDS else [(*row,None) for row in FIELDS])
        for c,op,opt,goal,target,word in probes:
            a = target[0]
            if word is not None:
                t = dict(zip(target,(word,word.capitalize(),word.upper()),strict=True))
                authored = vocabulary(repo,app,op)
                lex = {k:v for k,v in authored.items() if int(stable(k)[:2],16)>=64}
                reserve = {k:v for k,v in authored.items() if k not in lex}
                background = dict(lex)
                audit = {}
                for k,v in reserve.items():
                    audit.update({k:v,k.capitalize():v.capitalize(),v:v,v.capitalize():v.capitalize()})
                assert all(x not in authored or authored[x]==t[x] for x in target), c
            else:
                t = {k:expect(op,k,opt) for k in target}
                authored = strips(repo,op,opt)
                lex = {}
                extra = {k:expect(op,k,opt) for k in grid(op,opt) if k not in authored}
                background = dict(authored)
                background.update({k:v for k,v in extra.items() if int(stable(k)[:2],16)<110})
                audit = {k:v for k,v in extra.items() if k not in background}
            assert len(t)==3, (c,t)
            # The generator is called before splitting off the other target probes.
            proposed = infer(op,opt,a,t[a],lex)
            for k in t:
                proposed.pop(k,None)
                background.pop(k,None)
            # Take the first unrelated authored probes in fixture order, then fill by hash.
            hand = [k for k in authored if k in background][:3]
            if len(hand)<3:
                raise ValueError((c,op,'hand',hand))
            controls = PAIRS[c]
            assert all(k in authored and k not in t for k in controls), c
            for k in controls:
                background[k] = authored[k]
            size = min(CAP,len(proposed),len(background))
            assert size>=4
            fixed = list(dict.fromkeys(hand + controls))
            b = (fixed + sorted(background.keys()-set(fixed),key=stable))[:size]
            # Keep one per token-edit family before filling by priority.
            if word is None:
                order = rank(proposed)
                first = {}
                for k in order:
                    first.setdefault(proposed[k]['op'],k)
                g = list(dict.fromkeys([*first.values(),*order]))[:size]
            else:
                g = rank(proposed,size)
            u = sorted(proposed,key=stable)[:size]
            all_inputs = dict(t)
            for k in b:
                all_inputs[k] = background[k]
            for k in g+u:
                assert k not in all_inputs or all_inputs[k]==proposed[k]['want']
                all_inputs[k] = proposed[k]['want']
            # All remaining written tests + separate audit grid. Do not count exact overlaps twice.
            audit.update(authored)
            audit = {k:v for k,v in audit.items() if k not in all_inputs}
            def record(k,v):
                if k in t:
                    return dict(want=v,role='T',op='target',family='base' if k==a else 'second',
                                score=2 if k==target[1] else 1,rule='requested',origin='target')
                if k in proposed:
                    details = proposed[k]
                else:
                    rule, score = relation(a,t[a],k,v)
                    details = dict(want=v,rule=rule,score=score,op='example',origin='background')
                return dict(details,role='P',family=k.lower())
            rows = {k:record(k,v) for k,v in all_inputs.items()}
            for k in rows:
                rows[k]['written'] = k in authored
            sha = git(repo,'rev-parse',c)
            tasks[c] = dict(project=app,sha=sha,parent=git(repo,'rev-parse',sha+'^1'),
                            day=git(repo,'show','-s','--format=%cs',sha),
                            operation=op,options=opt,goal=goal,anchor=a,targets=target,
                            hand=[a,*hand],fixed=[a,target[1],*controls],B=b,G=g,U=u,rows=rows,
                            audit=audit,available=len(proposed),authored=len(authored))
    print(len(tasks),'cases,',sum(len(t['rows']) for t in tasks.values()),'visible,',
          sum(len(t['audit']) for t in tasks.values()),'additional audit')
    save(out/'tasks.json',tasks)


if __name__=='__main__':
    generate(Path(sys.argv[1]),Path(sys.argv[2]))
