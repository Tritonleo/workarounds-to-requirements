"""Replay read-only historical Python packages from git archives. One parse per probe per side."""
from pathlib import Path
import argparse
import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import require_active, run as sandbox_run

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT, INVALID, normalize, pack, read, save, sign, tokens
from policy import Planner


def worker(folder, app):
    require_active()
    import importlib
    sys.path.insert(0,str(folder/'src'))
    sys.path.insert(0,str(folder))
    mod = importlib.import_module(app)
    assert Path(mod.__file__).resolve().is_relative_to(folder)
    if app == 'tomlkit':
        rejection = importlib.import_module('tomlkit.exceptions').TOMLKitError
    else:
        rejection = mod.TOMLDecodeError if app=='tomli' else mod.TomlDecodeError

    def one(s):
        try:
            result = mod.loads(s)
        except rejection as e:
            if type(e).__name__ in ('InternalParserError','NonExistentKey'):
                return ['exception',type(e).__name__]
            return INVALID
        except Exception as e:
            return ['exception',type(e).__name__]
        try:
            return normalize(result.value if app=='tomlkit' else result)
        except Exception as e:
            return ['conversion-error',type(e).__name__]

    print(pack([one(s) for s in json.load(sys.stdin)]))


def extract(work, app, sha, base):
    dest = base/sha
    if dest.is_dir():
        return dest
    data = subprocess.check_output(['git','-C',work/app,'archive',sha])
    dest.mkdir()
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        for f in archive:
            if f.isfile() and f.name.endswith('.py') and (f.name == app+'.py' or f.name.startswith((app+'/', 'src/'+app+'/'))):
                archive.extract(f,dest,filter='data')
    return dest


def run(work, dest, live, versions=None):
    docs, tasks = read('inputs.json'), read('tasks.json')
    if versions is not None:
        tasks = {c:dict(tasks[c], **pair) for c,pair in versions.items() if pair.get('sha')}
    outputs = {}
    with tempfile.TemporaryDirectory(dir=work) as directory:
        for c,t in tasks.items():
            app = t['project']
            folders = [extract(work, app, t[s], Path(directory)) for s in ('parent','sha')]

            def execute(folder, ids):
                req = [docs[k]['text'] for k in ids]
                p = sandbox_run([sys.executable,'-I','-B',ROOT/'run.py','--worker',folder,app],
                                input=pack(req),capture_output=True,text=True,cwd=folder,timeout=25,
                                readable=[folder],
                                env={'HOME':str(folder),'TZ':'UTC','PATH':os.defpath})
                if p.returncode:
                    raise RuntimeError((c,folder.name,p.stderr[-1000:]))
                vals = json.loads(p.stdout)
                assert len(vals) == len(req)
                return vals

            if live:
                trace = []
                features = {k:tokens(docs[k],*x) for k,x in t['visible'].items()}
                plan = Planner(features,t['manual'],t['fixed'],t['anchor'])

                def observe(k):
                    old,new = (execute(f,[k])[0] for f in folders)
                    trace.append([k,old,new])
                    return sign(docs[k]['want'],old,new)
                plan.run('A',observe)
                outputs[c] = trace
            else:
                ids = list(t['visible'])+list(t['hidden'])
                pairs = list(zip(*(execute(f,ids) for f in folders),strict=True))
                for j in (0,1):
                    assert any(x[j] == docs[k]['want'] != INVALID for k,x in zip(ids,pairs))
                outputs[c] = {k:pair for k,pair in zip(ids,pairs,strict=True)
                              if sign(docs[k]['want'],*pair)!='='}
            print(app, c, len(outputs[c]), flush=True)
            save(dest,outputs)


if __name__ == '__main__':
    if sys.argv[1]=='--worker':
        worker(Path(sys.argv[2]),sys.argv[3])
    else:
        cli = argparse.ArgumentParser(description=__doc__)
        cli.add_argument('work',type=Path)
        cli.add_argument('output',type=Path)
        cli.add_argument('--live',action='store_true')
        args = cli.parse_args()
        run(args.work.resolve(),args.output,args.live)
