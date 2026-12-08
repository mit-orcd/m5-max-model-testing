import collections, contextlib, fcntl, hashlib, json, os, re, shutil, socket, subprocess, sys, time, urllib.request
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
os.environ.update(BENCH_PINNED='1',BENCH_SEED='42')
sys.path.insert(0,str(root/'scripts'))
import bench, bench_concurrent, eval_framing_brutal as transfer
from eval_operations import atomic_json
transfer.PY=sys.executable
out=root/'out'
out.mkdir(exist_ok=True)
lock=open('lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
models=json.loads(Path('models.json').read_text())
newbin=Path('/home/maik/tmp/m5-new-models.B4EYIkd4/runtime/build/bin')
oldbin=Path('/home/maik/tmp/m5-amd-bench.lOGbqaij/runtime/llama-b12900')
port=18089
def weight(m):
 path=Path(m['path'])
 if path.is_file():return path,[]
 dest=root/'temporary-weights'/m['target'];dest.mkdir(parents=True,exist_ok=True)
 paths=[]
 for f in m['files']:
  p=dest/Path(f['name']).name
  if not p.exists():
   part=p.with_suffix('.partial')
   if shutil.disk_usage(dest).free < f['size']-(part.stat().st_size if part.exists() else 0)+10*1024**3:raise ValueError('insufficient space')
   url=f"https://huggingface.co/{m['repo']}/resolve/{m['revision']}/{f['name']}"
   subprocess.run(['curl','-4','-fLsS','--retry','5','--retry-all-errors','--connect-timeout','20','-C','-','-o',str(part),url],check=True)
   with part.open('rb') as fp: assert hashlib.file_digest(fp,'sha256').hexdigest()==f['sha256'],p
   part.rename(p)
  paths.append(p)
 return dest/path.name,paths
@contextlib.contextmanager
def server(m,p,slots):
 b=newbin if m['ppl'] else oldbin
 t=m['target'];alias=bench.pinned_model(t,t)
 cmd=[str(b/'llama-server'),'-m',str(p),'--alias',alias,'--host','127.0.0.1','--port',str(port),'-ngl',str(m['gpu_layers']),'-c',str(16384*slots),'-np',str(slots),'--threads','16','--flash-attn','on','--jinja','--chat-template-kwargs','{"enable_thinking":false}','--fit','off','--no-host','--load-mode','none']
 with socket.socket() as s:
  if s.connect_ex(('127.0.0.1',port))==0:raise RuntimeError('port already occupied')
 bench.TARGETS[t]={'port':port,'model':alias,'kind':'openai','base':f'http://127.0.0.1:{port}/v1','other':18090}
 with open(t+'-server.log','a') as log:
  proc=subprocess.Popen(cmd,stdout=log,stderr=log)
  try:
   for _ in range(1000):
    if proc.poll() is not None:raise RuntimeError('server exited')
    try:
     with urllib.request.urlopen(f'http://127.0.0.1:{port}/v1/models',timeout=2) as r: ready=any(x['id']==alias for x in json.load(r)['data'])
     if ready:break
    except OSError:pass
    time.sleep(1)
   else:raise TimeoutError('model loading')
   profile=bench.harness_fingerprint(port)
   assert profile['server']['total_slots']==slots and profile['server']['n_ctx_per_slot']==16384
   yield dict(command=cmd,harness=profile,revision=m['revision'])
  finally:
   proc.terminate()
   try:proc.wait(timeout=40)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
def quality(m,profile):
 t=m['target'];f=out/(t+'-quality.json')
 if not m['quality'] or f.exists():return
 d=bench.run_quality(t,1200,3)
 assert d['total']==18
 d.update(profile);atomic_json(f,[d])
def framing(m,profile):
 t=m['target'];f=out/(t+'-framing-brutal.json')
 if f.exists():return
 temp=root/('sampled-checkpoint-'+t+'.json')
 scores=json.loads(temp.read_text()) if temp.exists() else {}
 original=transfer.run_one
 def measured(target,lang,task,cond,temperature,timeout):
  key='|'.join((lang,task['name'],cond['name']))
  i=counter[key];counter[key]+=1
  arr=scores.setdefault(key,[])
  if len(arr)>i:return arr[i]
  sampling=bench.request_sampling
  extra={'chat_template_kwargs':{'enable_thinking':False,'reasoning_effort':'off'}} if t=='qwen4-35b' else {}
  bench.request_sampling=lambda: {'seed':42+i,**extra}
  try:status=original(target,lang,task,cond,temperature,timeout)
  finally:bench.request_sampling=sampling
  if status=='http_error':raise RuntimeError('HTTP failure '+key)
  arr.append(status);atomic_json(temp,scores)
  return status
 counter=collections.Counter()
 transfer.run_one=measured;transfer.RESULTS=root/'transfer'
 sys.argv=['eval_framing_brutal','--target',t,'--timeout','1200']
 try:assert transfer.main()==0
 finally:transfer.run_one=original
 doc=json.loads(max(transfer.RESULTS.glob(t+'-*.json'),key=lambda p:p.stat().st_mtime).read_text())
 assert len(doc['conditions'])==4 and all(x['total']==24 for x in doc['conditions'].values())
 doc.update(profile,temperature=0.7,trial_seeds=[42,43,44,45]);atomic_json(f,doc)
def perplexity(m,p):
 t=m['target'];f=out/(t+'-wikitext-perplexity.txt')
 if not m['ppl'] or f.exists():return
 cmd=[str(newbin/'llama-perplexity'),'-m',str(p),'-f','wiki.test.raw','--chunks','50','-c','512','--seed','0','-ngl',str(m['gpu_layers']),'--fit','off','--no-host','--load-mode','none']
 log=root/(t+'-perplexity.log')
 with log.open('w') as fp:subprocess.run(cmd,stdout=fp,stderr=subprocess.STDOUT,check=True)
 data=log.read_text()
 assert '[50]' in data and re.search(r'Final estimate: PPL = [0-9.]+',data),log
 f.write_text('Command: '+json.dumps(cmd)+'\nCorpus SHA256: '+hashlib.sha256(Path('wiki.test.raw').read_bytes()).hexdigest()+'\n'+data)
def concurrency(m,p):
 t=m['target'];f=out/(t+'-concurrency.json')
 if t!='laguna-s' or f.exists():return
 with server(m,p,8) as profile:
  bench_concurrent.RESULTS=root/'concurrency'
  sys.argv=['bench_concurrent','--target',t,'--levels','1,2,4,8','--timeout','1200']
  assert bench_concurrent.main()==0
  doc=json.loads(max(bench_concurrent.RESULTS.glob(t+'-*.json'),key=lambda p:p.stat().st_mtime).read_text())
  assert all(x['requests']==8 and 'http_error' not in x['statuses'] for x in doc['levels'])
  doc.update(profile);atomic_json(f,doc)
for m in models:
 t=m['target']
 if (out/(t+'-complete')).exists():continue
 try:
  print('Preparing',t,flush=True)
  p,temporary=weight(m)
  with server(m,p,1) as profile:
   quality(m,profile);framing(m,profile)
  concurrency(m,p)
  perplexity(m,p)
  (out/(t+'-complete')).touch()
  for file in temporary:file.unlink()
  print('Completed',t,flush=True)
 except Exception as e:
  import traceback;traceback.print_exc()
