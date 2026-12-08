"""Resumable, isolated AMD sweep; each published result has an execution manifest."""
import fcntl, json, os, socket, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['BENCH_PINNED']='1'; os.environ['BENCH_SEED']='42'
sys.path.insert(0,str(ROOT/'scripts'))
import bench, eval_code, eval_python, eval_bash, eval_repair, eval_research, eval_framing, eval_perf, bench_concurrent
from eval_operations import atomic_json, fingerprint, run_cases
from operations_core import load_suite
PORT=18086
SERVER=str(ROOT/'runtime/build/bin/llama-server')
lock=(ROOT/'runner.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
manifest=json.loads((ROOT/'manifest.json').read_text())
for d in ['results','logs','audit','failures','failures-perf','framing','perf','concurrency']: (ROOT/d).mkdir(exist_ok=True)
state={'started_at':time.time(),'models':{},'complete':False}
current={}; original=bench.complete_openai_full

def audited(**kwargs):
    record={'time':time.time(),'request':kwargs}
    try:
        response=original(**kwargs);record['response']=response
        if response.get('served_model') not in (None,kwargs['model']): raise RuntimeError('served model mismatch')
        return response
    except Exception as exc:
        record['error']=repr(exc);raise
    finally:
        with (ROOT/'audit'/f"{current['target']}-{current['suite']}.jsonl").open('a') as f: f.write(json.dumps(record)+'\n')
for module in [eval_code,eval_python,eval_bash,eval_repair,eval_research,eval_framing,eval_perf]: module.complete_openai_full=audited

def save(t,stage,**kw):
    state['models'][t]={'stage':stage,'updated_at':time.time(),**kw}
    atomic_json(ROOT/'qwen4-recovery-status.json',state);print(t,stage,kw,flush=True)

def write(path,doc): atomic_json(path,doc)
def stop(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:proc.wait(timeout=30)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()

def errors(doc):
    if isinstance(doc,dict): return any(errors(x) for x in doc.values())
    if isinstance(doc,list): return any(errors(x) for x in doc)
    return doc in ('http_error','response_error') if isinstance(doc,str) else False

def start(model,slots=1):
    with socket.socket() as sock:
        if sock.connect_ex(('127.0.0.1',PORT))==0: raise RuntimeError('benchmark port already in use')
    cmd=[SERVER,'-m',model['path'],'--alias',model['target'],'--host','127.0.0.1','--port',str(PORT),
         '-ngl',str(model['gpu_layers']),'-c',str(16384*slots),'-np',str(slots),'--threads','16',
         '--flash-attn','on','--jinja','--chat-template-kwargs','{"enable_thinking":false}',
         '--fit','off','--no-host','--load-mode','none']
    log=(ROOT/'logs'/f"{model['target']}-server-{slots}.log").open('a')
    proc=subprocess.Popen(cmd,stdout=log,stderr=log); log.close()
    try:
        for _ in range(1200):
            if proc.poll() is not None: raise RuntimeError('server exited during loading')
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/health',timeout=2) as r:
                    if r.status==200:break
            except Exception:pass
            time.sleep(1)
        else:raise RuntimeError('server loading timed out')
        profile=bench.harness_fingerprint(PORT)
        assert profile['server']['n_ctx_per_slot']==16384 and profile['server']['total_slots']==slots,profile
        response=original(port=PORT,model=model['target'],prompt='Reply with the single word READY.',max_tokens=512,timeout=300,temperature=0)
        if not response['text'].strip(): raise RuntimeError('empty compatibility response')
        write(ROOT/'logs'/f"{model['target']}-smoke-{slots}.json",{'profile':profile,'response':response,'command':cmd})
        return proc,cmd
    except BaseException:stop(proc);raise

for model in manifest:
    if model['target'] != 'qwen4-35b': continue
    t=model['target']; proc=None
    bench.TARGETS[t]={'model':t,'port':PORT,'other':18087,'kind':'openai','base':f'http://127.0.0.1:{PORT}/v1'}
    if t=='hypernova60': eval_code.HARMONY_TARGETS.add(t)
    try:
        save(t,'waiting_for_download')
        while not all((ROOT/'models'/t/Path(f['name']).name).exists() for f in model['files']):
            if (ROOT/'downloads-failed.json').exists():raise RuntimeError('download failed')
            time.sleep(10)
        while not Path(SERVER).exists():
            if (ROOT/'build-failed').exists():raise RuntimeError('runtime build failed')
            time.sleep(10)
        save(t,'loading');proc,cmd=start(model)
        execution={'command':cmd,'model_manifest':model,'source_revision':(ROOT/'source-revision.txt').read_text().strip(),
                   'runtime_revision':subprocess.check_output(['git','-C',str(ROOT/'runtime'),'rev-parse','HEAD'],text=True).strip(),
                   'note':'New runtime; compare accuracy under pinned sampling. Speed also depends on runtime and GPU offload.'}
        def run(suite,fn,folder='results',as_list=True):
            out=ROOT/folder/f'{t}-{suite}.json'
            if out.exists():return
            current.update(target=t,suite=suite);save(t,'running',suite=suite)
            result=fn()
            rows=result if isinstance(result,list) else [result]
            for r in rows:
                r['execution']={**execution,'finished_at':time.time()}
                r['date']=time.strftime('%Y-%m-%d %H:%M')
            if errors(result):
                write(out.with_suffix('.incomplete'),result);raise RuntimeError(f'{suite}: infrastructure errors retained')
            write(out,rows if as_list else result)
        for lang,module,easy,hard in [('c',eval_code,'ceval','chard'),('python',eval_python,'python','pyhard'),('bash',eval_bash,'bash','shhard')]:
            for suite,which in [(easy,'easy'),(hard,'hard'),('brutal-'+lang,'brutal')]:
                kwargs={'name':t,'timeout':1200,'trials':3,'dump_dir':str(ROOT/'failures'),'tasks':module.task_set(which)}
                if lang=='python':kwargs['py']=sys.executable
                run(suite,lambda m=module,k=kwargs:m.eval_target(**k))
        run('research',lambda:eval_research.eval_target(t,1200,3,str(ROOT/'failures')))
        run('speed',lambda:bench.run_target(t,['decode','prefill'],3,1200,False))
        run('quality',lambda:bench.run_quality(t,1200,3))
        for lang in ['c','python','bash']:
            run('repair'+('' if lang=='c' else '-'+lang),lambda lang=lang:eval_repair.repair_target(t,1200,5,eval_repair.LANGS[lang]['tasks']('all'),lang))
        if model.get('operations'):
            out=ROOT/'results'/f'{t}-operations.json'
            if not out.exists():
                save(t,'running',suite='operations')
                cases,catalog,keys=load_suite(ROOT/'data/operations');base=f'http://127.0.0.1:{PORT}/v1'
                meta=fingerprint(base,None);meta.update(execution)
                doc=run_cases(cases,catalog,keys,model=t,base_url=base,trials=1,seed=42,max_tokens=4096,timeout=1200,
                              chat_kwargs={'enable_thinking':False,'reasoning_effort':'off'},output=out,metadata=meta)
                if errors(json.loads(out.read_text())):out.rename(out.with_suffix('.incomplete'));raise RuntimeError('operations infrastructure failure')
        # Scenario experiments intentionally retain their historic temperature settings.
        def framing():
            doc=eval_framing.run_target(t,20,1200);eval_framing.attach_p_vs_bare(doc);return doc
        run('framing',framing,'framing',False)
        run('perf',lambda:eval_perf.run_target(t,3,1200,str(ROOT/'failures-perf')),'perf',False)
        out=ROOT/'concurrency'/f'{t}-concurrency.json'
        if not out.exists():
            stop(proc);proc=None
            save(t,'loading_concurrency');proc,cmd=start(model,8);execution={**execution,'command':cmd}
            save(t,'running',suite='concurrency')
            levels=[];tasks=bench_concurrent.build_prompts()
            for n in [1,2,4,8]:
                levels.append(bench_concurrent.run_level(t,n,tasks,1200))
                write(out.with_suffix('.checkpoint'),{'target':t,'levels':levels,'execution':execution})
            for row in levels:row['speedup_vs_1']=row['aggregate_tok_s']/levels[0]['aggregate_tok_s'] if levels[0]['aggregate_tok_s'] else None
            doc={'target':t,'model':t,'date':time.strftime('%Y-%m-%d %H:%M'),'workload':'8 C tasks, identical at every level','levels':levels,'tasks':[x['name'] for x in tasks],'execution':execution,'harness':bench.harness_fingerprint(PORT)}
            if errors(doc):write(out.with_suffix('.incomplete'),doc);raise RuntimeError('concurrency infrastructure error')
            write(out,doc)
        save(t,'complete')
    except Exception as exc:save(t,'failed',error=repr(exc))
    finally:stop(proc)
state['complete']=all(v['stage']=='complete' for v in state['models'].values())
state['finished']=True;state['finished_at']=time.time();write(ROOT/'qwen4-recovery-status.json',state)
