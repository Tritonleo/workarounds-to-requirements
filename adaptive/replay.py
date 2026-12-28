"""Rebuild real application outputs. Use a disposable environment with pinned tools."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from subject_sandbox import run as sandbox_run

from corpus import examples
from markup import normal
from screen import history

PYTHON = """
import io, json, sys
from pathlib import Path
sys.path.insert(0, str(Path('src' if Path('src/mistune').exists() else '.').resolve()))
import mistune
assert Path(mistune.__file__).is_relative_to(Path.cwd())
out = []
output_stream, sys.stdout = sys.stdout, io.StringIO()
for doc in json.load(sys.stdin):
    render = mistune.create_markdown(escape=False, plugins=None)
    try:
        value = render(doc)
    except Exception as exc:
        value = None
    out.append(value)
print(json.dumps(out), file=output_stream)
"""
NODE = """
const render = require('./app.cjs').parse;
const docs = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const output = docs.map(doc => {
  try { return render(doc, {gfm:false, headerIds:false, mangle:false}); }
  catch (error) { return null; }
});
process.stdout.write(JSON.stringify(output));
"""


def dump(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(',', ':'))+'\n'


def render(root, name, sha, documents):
    with tempfile.TemporaryDirectory(dir=root) as d:
        work = Path(d)
        env = {'PATH': os.environ['PATH'], 'HOME': d, 'LC_ALL': 'C.UTF-8', 'TZ': 'UTC'}

        def call(*cmd, payload='', subject=False, writable=False):
            runner = sandbox_run if subject else subprocess.run
            mounts = [work] + ([root / 'node_modules'] if (root / 'node_modules').exists() else [])
            extra = dict(readable=mounts,
                         writable=[work] if writable else []) if subject else {}
            return runner(cmd, env=env, cwd=work, check=True, input=payload,
                          capture_output=True, encoding='utf8', timeout=25, **extra).stdout

        paths = ['src'] if name == 'marked' else ['src/mistune', 'mistune']
        found = call('git', '-C', root/name, 'ls-tree', '--name-only', '-d', sha, '--', *paths).splitlines()
        if not found:
            raise ValueError('missing package')
        archive = subprocess.check_output(['git', '-C', root/name, 'archive', sha, *found])
        with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
            for f in bundle:
                if f.isfile() and f.name.endswith(('.js', '.ts', '.py')):
                    bundle.extract(f, work, filter='data')
        if name == 'mistune':
            text = call(sys.executable, '-IB', '-c', PYTHON, payload=documents, subject=True)
        else:
            entry = 'src/marked.ts' if (work/'src/marked.ts').is_file() else 'src/marked.js'
            call(root/'node_modules/.bin/esbuild', entry, '--bundle', '--platform=node',
                 '--format=cjs', '--outfile=app.cjs', subject=True, writable=True)
            text = call('node', '--permission', '--allow-fs-read='+d, '-e', NODE,
                        payload=documents, subject=True)
        values = json.loads(text)
        if not all(v is None or isinstance(v, str) for v in values) or not values:
            raise ValueError('no usable result')
        return values


def collect(root, filename, dest):
    rows = examples(filename)
    documents = dump([r['markdown'] for r in rows.values()])
    expected = {i: normal(r['html']) for i, r in rows.items()}
    cache = {}
    dest.mkdir(parents=True, exist_ok=True)

    def snapshot(name, sha):
        if (name, sha) not in cache:
            try:
                out = render(root, name, sha, documents)
                if len(out) != len(rows) or not any(out):
                    raise ValueError('missing outputs')
                delta = {i: v for i, v in zip(rows, out) if normal(v) != expected[i]}
                data = dump(delta)
                key = hashlib.sha256(data.encode()).hexdigest()
                cache[name, sha] = key, delta
            except (subprocess.SubprocessError, ValueError) as exc:
                print('Unavailable', name, sha[:10], type(exc).__name__,
                      str(getattr(exc, 'stderr', '') or '')[-420:], flush=True)
                cache[name, sha] = '', {}
        return cache[name, sha]

    deltas = {}
    with (dest/'screen.csv').open('w', newline='', encoding='utf8') as handle:
        writer = None
        for record in history(root):
            record.update(old='', new='', transitions='', regressions='')
            if record['status'] == 'run':
                name = record['project']
                a, before = snapshot(name, record['parent'])
                b, after = snapshot(name, record['sha'])
                record.update(old=a, new=b)
                if not a or not b:
                    record.update(status='unavailable')
                else:
                    fixed = sorted(set(before)-set(after))
                    lost = sorted(set(after)-set(before))
                    record.update(status='review' if fixed else 'no-change',
                                  transitions=' '.join(map(str, fixed)), regressions=' '.join(map(str, lost)))
                    if fixed:
                        deltas[a], deltas[b] = before, after
                        print(name, record['sha'][:9], fixed, record['subject'][:83], flush=True)
            if not writer:
                writer = csv.DictWriter(handle, fieldnames=list(record), lineterminator='\n')
                writer.writeheader()
            writer.writerow(record)
    (dest/'deltas.json').write_text(dump(deltas), encoding='utf8')
    print('Executed', len(cache), 'versions', len(deltas), 'distinct residual maps retained')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work', type=Path, help='contains repositories, esbuild and spec.json')
    cli.add_argument('out', type=Path)
    args = cli.parse_args()
    collect(args.work.resolve(), args.work/'spec.json', args.out)
