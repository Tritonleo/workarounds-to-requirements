"""Execute pinned snapshots, with an optional fresh live pass on selected probes."""
import argparse
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import run as sandbox_run

from domains import ROOT, load, packed, prepare, save, canon, attributes
from search import Search


def manifest(work, t, sha):
    if t['project']=='PapaParse':
        return 'd1'
    pkg = json.loads(subprocess.check_output(['git','-C',work/t['project'],'show',sha+':package.json']))
    deps = pkg.get('dependencies',{})
    entities = deps.get('entities','').strip('~^ ')
    linkify = deps.get('linkify-it','').strip('~^ ')
    if entities.startswith('3'):
        return 'd3'
    if entities.startswith('2.0'):
        return 'd20'
    if entities.startswith('2'):
        return 'd2'
    if linkify.startswith('1.1'):
        return 'd11'
    if linkify.startswith('2'):
        return 'd12'
    return 'd1'


def build(work, t, sha, base):
    app = t['project']
    folder = base/sha
    if (folder/'bundle.cjs').exists():
        return folder
    folder.mkdir(exist_ok=True)
    paths = ['papaparse.js'] if app=='PapaParse' else ['lib']
    data = subprocess.check_output(['git','-C',work/app,'archive',sha,*paths])
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        for item in tf:
            if item.isfile() and item.name.endswith(('.js','.mjs','.json')):
                tf.extract(item,folder,filter='data')
    entry = 'papaparse.js' if app=='PapaParse' else 'lib/index.js'
    dependencies = work/manifest(work,t,sha)/'node_modules'
    env = {'PATH':os.environ['PATH'],'HOME':str(folder),'NODE_PATH':str(dependencies)}
    sandbox_run([work/'d1/node_modules/.bin/esbuild', entry, '--platform=node','--bundle',
                 '--format=cjs','--outfile=bundle.cjs','--log-level=error'],cwd=folder,env=env,
                check=True,readable=[work/'d1/node_modules',dependencies],
                writable=[folder],timeout=60)
    shutil.copy(ROOT/'run.cjs',folder)
    return folder


def observe(folder, app, docs):
    req = [[x['text'],x['config']] for x in docs]
    proc = sandbox_run(['node','--permission','--allow-fs-read='+str(folder),'run.cjs',app],
                       cwd=folder,env={'PATH':os.environ['PATH'],'HOME':str(folder),'TZ':'UTC'},
                       input=packed(req),text=True,capture_output=True,timeout=35,
                       readable=[folder])
    if proc.returncode:
        raise RuntimeError(proc.stderr[-800:])
    answer = json.loads(proc.stdout)
    if len(answer)!=len(docs):
        raise ValueError('wrong number of responses')
    return answer


def representation(x):
    return canon(x) if isinstance(x,str) else packed(x)


def status(test, old, new):
    expected = representation(test['want'])
    a,b = map(representation,(old,new))
    if a == expected:
        return '=' if b == expected else '-'
    if b == expected:
        return '+'
    return 'x' if a == b else '~'


def compute(work,out,live):
    corpus, cases = load('corpus.json'), load('selection.json')
    table = {}
    with tempfile.TemporaryDirectory(dir=work) as directory:
        for t in cases:
            case, app = t['sha'][:7], t['project']
            ids, focus, authors, fixed, anchor = prepare(corpus,case)
            folders = [build(work,t,t[k],Path(directory)) for k in ('parent','sha')]
            if live:
                search = Search({k:attributes(v) for k,v in ids.items()},authors,fixed,anchor)
                steps = []
                def response(k):
                    pair = [observe(f,app,[ids[k]])[0] for f in folders]
                    steps.append([k,*pair])
                    return status(ids[k],*pair)
                search.run('D',response)
                table[case] = steps
            else:
                pairs = []
                for folder in folders:
                    outputs = observe(folder,app,list(ids.values()))
                    if all(isinstance(x,dict) for x in outputs):
                        raise ValueError(('unable to run',case,outputs[:1]))
                    pairs.append(outputs)
                delta = {}
                for k,a,b in zip(ids,*pairs,strict=True):
                    if status(ids[k],a,b)!='=':
                        delta[k] = [a,b]
                table[case] = delta
            print(app,case,len(ids),len(table[case]),flush=True)
            save(out,table)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--live',action='store_true')
    a = p.parse_args()
    compute(a.work.resolve(),a.output,a.live)
