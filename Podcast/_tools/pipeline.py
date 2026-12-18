from layout import LAB,paths,config,claim
from pathlib import Path
import argparse,sys,os,subprocess as sp,hashlib,time,json,re
tools=Path(__file__).parent
os.environ.update(FRANK_HOST='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
p=argparse.ArgumentParser()
p.add_argument('episode',type=int)
g=p.add_mutually_exclusive_group()
for name in ['document','script']:g.add_argument('--'+name,type=Path)
for flag in ['check','draft','quiet']:p.add_argument('--'+flag,action='store_true')
p.add_argument('--writer',choices=['Online','Offline'],default='Online')
import voices
for key in ['host','expert','preview']:p.add_argument('--'+key)
p.add_argument('--list',action='store_true')
a=p.parse_args()
if a.list:
 for name,path in voices.catalog.items():print(name,path.name)
 sys.exit()
if a.preview and (a.document or a.script or a.draft or a.check):p.error('Run previews separately')
if a.preview:choices=list(voices.catalog) if a.preview.lower()=='all' else [voices.lookup(a.preview)]
def extract(path):
 ext=path.suffix.lower()
 if ext=='.pdf':
  if len(config)>1:sys.path.insert(0,config[1])
  import pymupdf
  with pymupdf.open(path) as d:
   pages=[pg.get_text(sort=True).strip() for pg in d]
   blank=[i+1 for i,t in enumerate(pages) if not t]
   if blank:raise ValueError(f'No selectable text on pages {blank}. OCR the file first.')
   text='\n\n'.join(pages)
 elif ext in ('.md','.markdown'):text=path.read_text(encoding='utf-8-sig')
 else:raise ValueError('Use PDF or Markdown')
 if not text.strip():raise ValueError('Empty document')
 return text
def validate(path):
 sp.run([sys.executable,'-X','utf8',tools/'validate.py',path],check=True)
if a.check:
 if a.document:print('Extracted words:',len(extract(a.document).split()))
 else:validate(a.script or paths['scripts']/f'Episode{a.episode or 1}.txt')
 sys.exit()
if a.episode<0:raise ValueError('Use a positive episode number')
digest=hashlib.sha256((b'online-v1:' if a.writer=='Online' else b'')+a.document.read_bytes()).hexdigest() if a.document else ''
n=a.episode or (int(digest[:8],16) if digest else 1)
script=paths['scripts']/f'Episode{n}.txt'
out=paths['publish']/script.stem
if a.preview:out=paths['publish']/'Voices'
out.mkdir(exist_ok=True)
producer_lock=claim(out,'producer')
if producer_lock is None:
 raise SystemExit('This episode is already running. See '+str(out))
selection=out/'voices.json'
if not a.preview and not a.draft:
 old=json.loads(selection.read_text()) if selection.exists() else ['Frank','Maya']
 pair=[voices.lookup(a.host or old[0]),voices.lookup(a.expert or old[1])]
 if pair[0]==pair[1]:p.error('Choose two different voices')
 os.environ.update(FM_HOST=pair[0],FM_EXPERT=pair[1],FM_KEY='pair-v1-'+''.join(map(voices.signature,pair)))
 print('Host:',pair[0],'Expert:',pair[1])
log=out/'run.log'
start=time.time()
last=''
def update(msg,end=False):
 global last,start
 if msg!=last:print(msg,flush=True)
 if msg.startswith('Pass') and 'rendering and' in msg and msg!=last:start=time.time()
 last=msg
 m=re.search(r'(Writing|Written|CPU checking|inspected) (\d+)/(\d+)',msg)
 done,total=(int(m[2])-int(m[1] in ('Writing','CPU checking')),int(m[3])) if m else (int(end),1)
 eta=f'~{round((time.time()-start)*(total-done)/done)}s left' if done and done<total else ''
 pct=0;gpu='Preparing';remain=''
 if msg.startswith(('Writing','Written')):gpu='Voice generation' if a.preview else 'Dialogue writer';pct=100*done/total
 elif msg.startswith('Pass'):
  gpu='Rendering and inspecting'
  batch=re.search(r'inspecting (\d+) batches',msg)
  if batch:total=int(batch[1]);m=batch
  if log.exists() and log.stat().st_mtime>=start:
   with log.open('rb') as f:
    f.seek(max(0,f.seek(0,2)-16384))
    tail=f.read().decode('utf8','ignore').rsplit('Rendering ',1)[-1]
   frames=re.findall(r'Generating [^\r\n]*?(\d+)%[^\r\n]*?\[([\d:]+)<([\d:]+)',tail)
   if 'Saved ' in tail:pct=100;gpu='Batch saved'
   elif frames:
    pct=int(frames[-1][0]);gpu=f'GPU clip estimate {pct}%';remain=frames[-1][2]
 if end:pct=100;gpu='Finished'
 state=dict(title='Voice previews' if a.preview else script.stem,phase=msg[:66],gpu=gpu,pct=pct,eta=remain,done=f'{done} / {total} completed' if m else '',progress=done*100/total,estimate=eta,cpu=msg[:135],history='Estimates cover the current stage. Further retries depend on inspection.')
 tmp=out/'progress.tmp'
 tmp.write_text(json.dumps(state),encoding='utf8')
 try:tmp.replace(out/'progress.json')
 except PermissionError:pass
def run(exe,mod,*args):
 import threading,queue
 q=queue.Queue()
 with sp.Popen([exe,'-X','utf8','-u',tools/mod,*args],stdout=sp.PIPE,encoding='utf8',errors='replace') as proc:
  def reader():
   for line in proc.stdout:q.put(line.strip())
   q.put(None)
  threading.Thread(target=reader,daemon=True).start()
  while True:
   try:line=q.get(timeout=2)
   except queue.Empty:update(last);continue
   if line is None:break
   update(re.sub(r'^\d\d:\d\d:\d\d \| ','',line))
  if proc.wait():raise RuntimeError(mod+' failed')
try:
 print(out)
 update('Preparing input')
 if not a.quiet:
  try:sp.Popen([Path(sys.executable).with_name('pythonw.exe'),tools/'dashboard.py',out],creationflags=sp.CREATE_NO_WINDOW,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
  except OSError as e:print('Dashboard unavailable:',e)
 if a.preview:
  if not choices:raise ValueError('No references installed')
  run(LAB/'q/Scripts/python.exe','render.py','--preview',*choices)
  from gallery import build
  build(out)
  update('Exported | Voice previews ready',True)
  print(out/'Voices.html')
 elif a.document:
  stamp=script.with_suffix('.sha256')
  if script.exists() and (not stamp.exists() or stamp.read_text()!=digest):raise ValueError('Episode occupied. Choose another number.')
  if not script.exists():
   source=out/'source.txt'
   source.write_text(extract(a.document),encoding='utf8')
   update('Sending extracted text to online Codex writer' if a.writer=='Online' else 'Loading offline writer')
   temp=script.with_suffix('.partial')
   if a.writer=='Online':run(sys.executable,'online.py',source,temp)
   else:run(LAB/'q/Scripts/python.exe','draft.py',source,temp)
   validate(temp)
   stamp.write_text(digest)
   temp.replace(script)
 elif a.script:
  validate(a.script)
  if script.exists() and script.read_bytes()!=a.script.read_bytes():raise ValueError('Episode occupied')
  if not script.exists():script.write_bytes(a.script.read_bytes())
 if a.preview:sys.exit(0)
 validate(script)
 if a.draft:update('Draft ready',True);print(script)
 else:
  if script.with_suffix('.hold').exists():raise RuntimeError('Episode on hold')
  selection.write_text(json.dumps(pair))
  update('Starting local audio and inspection')
  run(sys.executable,'studio.py',str(n))
  if not (out/'inspection.json').exists():raise RuntimeError('Final inspection missing')
  report=json.loads((out/'inspection.json').read_text(encoding='utf8'))
  audio=out/report['mp3']
  if not audio.with_suffix('.html').exists() or hashlib.sha256(audio.read_bytes()).hexdigest()!=report['sha256']:raise RuntimeError('Output verification failed')
  update('Exported | '+report['summary'],True)
  print(audio)
except (Exception,KeyboardInterrupt) as e:
 update('Stopped: '+str(e))
 raise


