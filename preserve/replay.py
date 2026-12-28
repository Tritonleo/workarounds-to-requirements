"""Execute pinned read-only snapshots on ordinary library inputs. No upstream test runner."""
import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import run as sandbox_run

from generate import ROOT, load, save
from selectors_new import Comparison

INFLECT = """
import sys,json
sys.path.insert(0,sys.argv[1])
import inflection
assert inflection.__file__.startswith(sys.argv[1]+'/')
def one(s):
    try: return inflection.pluralize(s)
    except Exception as e: return {'exception':type(e).__name__}
print(json.dumps(list(map(one,json.load(sys.stdin)))))
"""


def snapshot(work,tmp,t,key):
    app = t['project']
    sha = t[key]
    folder = tmp/(sha+'-'+t['operation'])
    if folder.exists():
        return folder
    folder.mkdir()
    src = {'inflection':'inflection.py','pluralize':'pluralize.js','validator.js':'src/lib'}[app]
    raw = subprocess.check_output(['git','-C',work/app,'archive',sha,src])
    with tarfile.open(fileobj=io.BytesIO(raw)) as arc:
        for member in arc:
            if member.isfile() and member.name.endswith(('.js','.py','.json')):
                arc.extract(member,folder,filter='data')
    if app=='pluralize':
        shutil.copy(folder/src,folder/'bundle.cjs')
    if app=='validator.js':
        js = src+'/'+t['operation']+'.js'
        sandbox_run([work/'node_modules/.bin/esbuild',js,'--bundle','--platform=node',
                     '--format=cjs','--log-level=error','--outfile=bundle.cjs'],cwd=folder,
                    check=True,readable=[work/'node_modules'],writable=[folder],timeout=60)
    shutil.copy(ROOT/'node.cjs',folder)
    return folder


def invoke(folder,t,probes):
    if t['project']=='inflection':
        cmd = [sys.executable,'-I','-B','-c',INFLECT,str(folder)]
        data = probes
    else:
        cmd = ['node','--permission','--allow-fs-read='+str(folder),'node.cjs']
        data = [t['operation'],t['options'],probes]
    return process(folder,cmd,data,len(probes))


def process(folder,cmd,data,count):
    result = sandbox_run(cmd,cwd=folder,input=json.dumps(data),capture_output=True,
                         text=True,timeout=20,readable=[folder],
                         env={'PATH':os.defpath+':'+os.path.dirname(shutil.which('node')),
                              'HOME':str(folder),'TZ':'UTC'})
    if result.returncode:
        raise RuntimeError(result.stderr[-1100:])
    values = json.loads(result.stdout)
    assert len(values)==count
    return values


def sign(want,a,b):
    if a==want:
        return '=' if b==want else '-'
    if b==want:
        return '+'
    return 'x' if a==b else '~'


def main(work,out,live):
    tasks = load('tasks')
    results = {}
    out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        for c,t in tasks.items():
            folders = [snapshot(work,Path(tmp),t,side) for side in ('parent','sha')]
            if live:
                records = []
                def ask(k):
                    a,b = [invoke(f,t,[k])[0] for f in folders]
                    records.append([k,a,b])
                    return sign(t['rows'][k]['want'],a,b)
                Comparison(t,'all').select('N',ask)
                results[c] = records
            else:
                expected = {k:r['want'] for k,r in t['rows'].items()} | t['audit']
                values = [invoke(f,t,list(expected)) for f in folders]
                for folder,side in zip(folders,values,strict=True):
                    if all(isinstance(v,dict) for v in side):
                        # A new mode may not exist yet. Confirm the old default API separately.
                        assert t['operation']=='isTime' and t['options'].get('mode')=='withOptionalSeconds'
                        assert invoke(folder,dict(t,options={}),['10:10','23:01:00'])==[True,False]
                results[c] = {k:[a,b] for k,a,b in zip(expected,*values,strict=True)
                              if sign(expected[k],a,b)!='='}
            print(c,len(results[c]),flush=True)
    save(out/('live.json' if live else 'pairs.json'),results)


def development(work,out):
    sys.path.insert(0,str(ROOT.parent/'acceptance'))
    from run import extract
    old = ROOT.parent/'acceptance'
    tasks = json.loads((old/'results/tasks.json').read_text())
    results = {}
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        for c,inputs in load('known_inputs').items():
            t = tasks[c]
            app = t['project']
            values = []
            for k in ('parent','sha'):
                f = extract(work,app,t[k],Path(tmp))
                cmd = [sys.executable,'-I','-B',old/'run.py','--worker',f,app]
                values.append(process(f,cmd,[r['text'] for r in inputs],len(inputs)))
            results[c] = list(zip(*values,strict=True))
    save(out/'known_pairs.json',results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--known',action='store_true')
    args = parser.parse_args()
    if args.known:
        development(args.work.resolve(),args.out.resolve())
    else:
        main(args.work.resolve(),args.out.resolve(),args.live)
