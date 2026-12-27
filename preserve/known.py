"""Development only. Generate from the four known TOML targets, not their held-out texts."""
from pathlib import Path
import json
import re
import sys
import tomllib

from generate import ROOT, save
from strategy import CAP

sys.path.insert(0,str(ROOT.parent/'acceptance'))
from common import normalize, INVALID

CASES = ('4d09672','5a9d3a4','cc89aca','fefb29f')


def proposals(text):
    # Number literals: perturb spelling while retaining field position.
    for key,token in re.findall(r'(?m)^(\w+) *= *([-+]?[a-z]+)$',text):
        bare = token.lstrip('+-')
        if bare!=token:
            continue
        for value in (bare.capitalize(),bare.upper(),*(bare[:i]+'_'+bare[i:] for i in range(1,len(bare)))):
            for label in (key,'v'):
                yield 'P','literal',f'{label} = {value}\n'
    # Re-open ancestors, with and without repeated declarations.
    for header in re.findall(r'(?m)^\[(.+)\]$',text):
        name = header.strip()
        if '.' in name:
            parent = name.rsplit('.',1)[0]
            for path in (name,'a.b'):
                p = path.rsplit('.',1)[0]
                yield 'P','duplicate',f'[{path}]\n[{p}]\n[{p}]\n'
                yield 'P','parent',f'[{path}]\n[{p}]\n'
            yield 'P','duplicate',text.rstrip()+f'\n[{parent}]\n'
        if name.startswith(('"',"'")):
            atom = name[1:-1]
            for parent in ('outer','a'):
                for q in ('"',"'"):
                    yield 'T','nested',f'[{parent}.{q}{atom}{q}]\nx=1'
                yield 'P','unclosed',f'[{parent}.item\n'
            yield 'P','unclosed',f'[{name}\n'
    # Toggle every observed line boundary, including a repeated interior one.
    if '"""' in text:
        for sep in ('\r\n','\n'):
            yield 'T','newline',sep.join(text.splitlines())
            yield 'T','newline',text.replace('\r\n','\n').replace('\n"""',sep+'tail"""').replace('"""\n','"""\r\n')


def build(out):
    d = ROOT.parent/'acceptance/results'
    t,docs = [json.loads((d/n).read_text()) for n in ('tasks.json','inputs.json')]
    result = {}
    for c in CASES:
        visible = {docs[i]['text'] for i in t[c]['visible']}
        rows = {}
        for k in t[c]['fixed'][:2]:
            for role,reason,text in proposals(docs[k]['text']):
                if text in visible or text in rows or len(rows)>=CAP:
                    continue
                try:
                    want = normalize(tomllib.loads(text))
                except tomllib.TOMLDecodeError:
                    want = INVALID
                rows[text] = dict(text=text,want=want,role=role,rule=reason)
        result[c] = list(rows.values())
    save(out/'known_inputs.json',result)


if __name__=='__main__':
    build(Path(sys.argv[1]))
