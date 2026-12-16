"""Sequential AMD supplemental sweep. Run from isolated staged repository."""
import fcntl, hashlib, json, os, socket, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.environ['BENCH_PINNED']='1';os.environ['BENCH_SEED']='42'
sys.path.insert(0,str(ROOT/'scripts'))
import bench,eval_code,eval_python,eval_bash,eval_repair
from eval_operations import atomic_json, fingerprint, run_cases
from operations_core import load_suite
SERVER='/home/maik/tmp/m5-amd-bench.lOGbqaij/runtime/llama-b12900/llama-server'
PORT=18085
lock=(ROOT/'runner.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
manifest=json.loads((ROOT/'manifest.json').read_text())
state={'started_at':time.time(),'models':{},'complete':False}
for d in ['results','logs','audit','failures']: (ROOT/d).mkdir(exist_ok=True)
original=bench.complete_openai_full
current={}
def audited(**kwargs):
 record={'time':time.time(),'request':kwargs}
 try:
  response=original(**kwargs);record['response']=response;return response
 except Exception as exc:
  record['error']=str(exc);raise
 finally:
  with (ROOT/'audit'/f"{current['target']}-{current['suite']}.jsonl").open('a') as f:f.write(json.dumps(record)+'\n')
for module in [eval_code,eval_python,eval_bash,eval_repair]:module.complete_openai_full=audited

def save(t,stage,**kw):
 state['models'][t]={'stage':stage,**kw};atomic_json(ROOT/'status.json',state);print(t,stage,kw,flush=True)
def write_result(path,result):
 temp=path.with_suffix('.tmp');temp.write_text(bench.result_json([result], __file__)+'\n');temp.replace(path)

for model in manifest:
 t=model['target'];proc=None
 try:
  # Downloads are a separate job so existing models can already be tested.
  path=Path(model['path'])
  if not path.exists():
   save(t,'waiting_for_download')
   while not path.exists():
    if (ROOT/'downloads-failed.json').exists():raise RuntimeError('model download failed; see downloads-failed.json')
    time.sleep(15)
  with socket.socket() as sock:
   if sock.connect_ex(('127.0.0.1',PORT))==0:raise RuntimeError('benchmark port is already owned by another process')
  alias=bench.pinned_model(t,bench.TARGETS[t]['model']);bench.TARGETS[t]['port']=PORT
  cmd=[SERVER,'-m',str(path),'--alias',alias,'--host','127.0.0.1','--port',str(PORT),'-ngl',str(model['gpu_layers']),'-c','16384','-np','1','--threads','16','--flash-attn','on','--jinja','--chat-template-kwargs','{"enable_thinking":false,"reasoning_effort":"none"}','--fit','off','--no-host','--load-mode','none']
  save(t,'loading',command=cmd)
  log=(ROOT/'logs'/f'{t}-server.log').open('a');proc=subprocess.Popen(cmd,stdout=log,stderr=log)
  for _ in range(900):
   if proc.poll() is not None:raise RuntimeError('server exited while loading')
   try:
    with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/health',timeout=2) as r:
     if r.status==200:break
   except Exception:pass
   time.sleep(1)
  else:raise RuntimeError('load timeout')
  profile=bench.harness_fingerprint(PORT)
  assert profile['server']['n_ctx_per_slot']==16384 and profile['server']['total_slots']==1
  smoke=original(port=PORT,model=alias,prompt='Reply with the single word READY.',max_tokens=64,timeout=300,temperature=0)
  if not smoke['text'].strip():raise RuntimeError('empty smoke response')
  atomic_json(ROOT/'logs'/f'{t}-smoke.json',{'profile':profile,'response':smoke})
  suites=[('brutal-'+lang,module,lang) for lang,module in [('c',eval_code),('python',eval_python),('bash',eval_bash)]]
  suites += [('repair'+('' if lang=='c' else '-'+lang),eval_repair,lang) for lang in ['c','python','bash']]
  for suite,module,lang in suites:
   out=ROOT/'results'/f'{t}-{suite}.json'
   if out.exists():continue
   current.update(target=t,suite=suite);save(t,'running',suite=suite)
   if module is eval_repair:result=module.repair_target(t,1200,5,module.LANGS[lang]['tasks']('all'),lang)
   else:
    kwargs={'name':t,'timeout':1200,'trials':3,'dump_dir':str(ROOT/'failures'),'tasks':module.task_set('brutal')}
    if lang=='python':kwargs['py']=sys.executable
    result=module.eval_target(**kwargs)
   result['execution']={'command':cmd,'source_revision':(ROOT/'source-revision.txt').read_text().strip(),'model_manifest':model,'finished_at':time.time(),'note':'24 GPU layers with CPU remainder for large models; timing is not directly comparable to full GPU offload.' if model['gpu_layers']==24 else 'Full GPU offload; ordinary host buffers.'}
   if module is eval_repair:
    errors=[r for task in result['per_task'].values() for r in task['rounds'] if r['status']=='http_error']
   else:errors=[s for ss in result['results'].values() for s in ss if s=='http_error']
   if errors:
    write_result(out.with_suffix('.incomplete'),result);raise RuntimeError('HTTP failures preserved; suite not marked complete')
   write_result(out,result)
  if model.get('operations'):
   out=ROOT/'results'/f'{t}-operations.json'
   if not out.exists():
    current.update(target=t,suite='operations');save(t,'running',suite='operations')
    cases,catalog,keys=load_suite(ROOT/'data/operations');base=f'http://127.0.0.1:{PORT}/v1'
    meta=fingerprint(base,None);meta['server_command']=cmd;meta['model_artifacts']=model
    run_cases(cases,catalog,keys,model=alias,base_url=base,trials=1,seed=42,max_tokens=4096,timeout=1200,chat_kwargs={'enable_thinking':False,'reasoning_effort':'none'},output=out,metadata=meta)
  save(t,'complete')
 except Exception as exc:save(t,'failed',error=repr(exc))
 finally:
  if proc and proc.poll() is None:
   proc.terminate()
   try:proc.wait(timeout=30)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
state['complete']=True;state['finished_at']=time.time();atomic_json(ROOT/'status.json',state)
