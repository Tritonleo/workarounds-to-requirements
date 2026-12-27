"""Single-session local classification. Inputs are the probe and the frozen task definitions."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from urllib import error, request

from tasks import requests

BASE = Path(__file__).resolve().parent
SETTINGS = dict(temperature=0, seed=20261227, max_tokens=8, stream=False, cache_prompt=True)


def digest(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()


def run(args):
    models = json.loads((BASE.parent / 'pilot/models.json').read_text())
    weights = args.weights / models[args.model]['file']
    with weights.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != models[args.model]['sha256']:
            raise ValueError('weights do not match the archived model')
    out = args.dest / f'{args.model}.jsonl'
    pending = out.with_suffix('.running')
    if out.exists() or pending.exists():
        raise FileExistsError('use a fresh output directory')
    cmd = [str(args.server.resolve()), '-m', str(weights.resolve()), '--host', '127.0.0.1',
           '--port', str(args.port), '-t', '4', '-tb', '4', '-np', '1', '-c', '2048',
           '--no-webui', '--cache-ram', '0', '--jinja', '--no-warmup']
    ep = 'http://127.0.0.1:' + str(args.port)
    opener = request.build_opener(request.ProxyHandler({}))
    args.dest.mkdir(parents=True, exist_ok=True)
    probe = json.loads(args.probe.read_text())
    with out.with_suffix('.log').open('w') as log:
        server = subprocess.Popen(cmd, stdout=log, stderr=log)
        try:
            for _ in range(300):
                if server.poll() is not None:
                    raise RuntimeError('llama-server exited early')
                try:
                    if opener.open(ep + '/health', timeout=2).status == 200:
                        break
                except (error.URLError, TimeoutError):
                    time.sleep(0.4)
            else:
                raise TimeoutError('llama-server not ready')
            start = time.monotonic()
            with pending.open('x') as output:
                for idx, (order, arm, goal, prompt) in enumerate(requests(probe), 1):
                    body = dict(messages=[dict(role='user', content=prompt)], **SETTINGS)
                    req = request.Request(ep + '/v1/chat/completions', json.dumps(body).encode(),
                                          headers={'Content-Type': 'application/json'})
                    tic = time.monotonic()
                    with opener.open(req, timeout=180) as r:
                        res = json.load(r)
                    choice = res['choices'][0]
                    row = dict(order=order, arm=arm, goal=goal, prompt_sha256=digest(prompt),
                               answer=choice['message']['content'], finish=choice['finish_reason'],
                               usage=res['usage'], elapsed_ms=round((time.monotonic()-tic)*1000))
                    output.write(json.dumps(row, ensure_ascii=False) + '\n')
                    output.flush()
                    if idx % 6 == 0:
                        print(args.model, idx, order, arm, round(time.monotonic()-start, 1), flush=True)
            os.replace(pending, out)
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('server', type=Path)
    parser.add_argument('weights', type=Path, help='Directory containing the GGUF files')
    parser.add_argument('model', choices=['qwen', 'ministral'])
    parser.add_argument('dest', type=Path)
    parser.add_argument('--probe', type=Path, default=BASE/'results/probe.json')
    parser.add_argument('--port', type=int, default=18378)
    run(parser.parse_args())
