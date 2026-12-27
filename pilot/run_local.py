"""Re-run locally. The inference path reads no labels, review text or other conversations."""
import argparse,concurrent.futures,hashlib,json,os,pathlib,subprocess,threading,time,urllib.request,urllib.error
P=pathlib.Path(__file__).resolve().parent
def load(name):
    return [json.loads(line) for line in (P/'input'/name).read_text(encoding='utf-8').splitlines() if line]
def prepare():
    prompt=(P/'prompt.txt').read_text(encoding='utf-8')
    a=load('01_actions.jsonl')
    b={x['case_id']:x['mentioned_constraint'] for x in load('02_context.jsonl')}
    c={x['case_id']:x['operations'] for x in load('04_reduced.jsonl')}
    assert len(a)==len(b)==len(c)==12
    def case(x,cond):
        i=x['case_id']
        msg=prompt+(c[i] if cond=='C' else x['action_summary'])
        if cond=='B': msg+='\n补充背景：'+b[i]
        return dict(case_id=i,condition=cond,messages=[dict(role='user',content=msg)])
    return {cond:[case(x,cond) for x in a] for cond in 'ABC'}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('server',type=pathlib.Path);p.add_argument('weights',type=pathlib.Path)
    p.add_argument('alias',choices=['qwen','ministral']);p.add_argument('--port',type=int,default=18377)
    p.add_argument('--conditions',default='ABC');p.add_argument('--out',type=pathlib.Path,default=P/'replication')
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    task=prepare()
    models=json.loads((P/'models.json').read_text())
    weights=args.weights.resolve()
    with weights.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==models[args.alias]['sha256']
    ep='http://127.0.0.1:'+str(args.port)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    cmd=[str(args.server.resolve()),'-m',str(weights),'--host','127.0.0.1','--port',str(args.port),'-t','4','-tb','4','-np','12','-c','12288','--no-webui','--cache-ram','0','--jinja','--no-warmup']
    # Reuse only matching prompt tokens on the larger model. Each call includes one self-contained user message.
    share_prefix=args.alias=='ministral'
    if share_prefix: cmd += ['--kv-unified','--no-context-shift','--swa-full']
    def infer(row):
        body={'messages':row['messages'],'temperature':0,'seed':20261226,'max_tokens':448,'stream':False,'cache_prompt':share_prefix}
        call=urllib.request.Request(ep+'/v1/chat/completions',data=json.dumps(body,ensure_ascii=False).encode('utf8'),headers={'Content-Type':'application/json'})
        try:
            with opener.open(call,timeout=1200) as r: res=json.load(r)
        except urllib.error.HTTPError as e:
            print('server returned',e.read()[:500],flush=True);raise
        choice=res['choices'][0]
        return {'model':args.alias,'condition':row['condition'],'case_id':row['case_id'],'request':body,'response':choice['message']['content'],'finish_reason':choice['finish_reason'],'usage':res['usage']}
    with open(args.out/(args.alias+'.log'),'a',encoding='utf8') as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            for _ in range(300):
                if proc.poll() is not None: raise RuntimeError('llama-server quit early')
                try:
                    if opener.open(ep+'/health',timeout=2).status==200: break
                except (urllib.error.URLError,TimeoutError): pass
                time.sleep(.4)
            else:raise RuntimeError('server never ready')
            for cond in args.conditions:
                out=args.out/(args.alias+'_'+cond+'.jsonl')
                if out.is_file() and len(out.read_text().splitlines())==12:continue
                print('begin',args.alias,cond,time.strftime('%T'),flush=True);tic=time.time()
                with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool,out.with_suffix('.running').open('w',encoding='utf8') as f:
                    runs=[pool.submit(infer,row) for row in task[cond]]
                    for run in concurrent.futures.as_completed(runs):
                        d=run.result();f.write(json.dumps(d,ensure_ascii=False)+'\n'); f.flush()
                        print(cond,d['case_id'],d['finish_reason'],d['usage']['completion_tokens'],round(time.time()-tic,1),flush=True)
                os.replace(out.with_suffix('.running'),out)
        finally:
            proc.terminate()
            try:proc.wait(timeout=12)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':main()
