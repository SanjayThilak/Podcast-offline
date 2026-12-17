from layout import LAB
"""Local production queue with pipelined inspection and per-take recovery."""
import ctypes,os,sys,subprocess,time,json,shutil,datetime,msvcrt,traceback
from pathlib import Path
os.environ.update(FRANK_HOST='1',STUDIO_PAUSES='1',OMP_NUM_THREADS='3',MKL_NUM_THREADS='3',OPENBLAS_NUM_THREADS='2')
def limit():
 k=ctypes.windll.kernel32
 mask=(1<<max(1,os.cpu_count()//2))-1
 if not k.SetProcessAffinityMask(ctypes.c_void_p(-1),mask):raise ctypes.WinError()
limit()
from quality import *
from publish import publish
from align import align,WhisperModel

tools=P/'_tools'
def note(text):
 msg=datetime.datetime.now().strftime('%H:%M:%S')+' | '+text
 print(msg,flush=True)
 (out/'STATUS.txt').write_text(msg,encoding='utf8')
def cmd(tool,arg):
 return [LAB/'q/Scripts/python.exe','-X','utf8','-u',tools/(tool+'.py'),arg]
def check(file):
 subprocess.run(cmd('listen_check',file),check=True,stdout=log,stderr=log)
 return json.loads((file.parent/'inspection.json').read_text())
def produce(n):
 global out,log
 out=paths['publish']/f'Episode{n}'
 out.mkdir(exist_ok=True,parents=True)
 script=paths['scripts']/f'Episode{n}.txt'
 if script.with_suffix('.hold').exists():return note('On hold')

 jobs=plan(script)
 assert jobs and all(sum('?' in q for j in jobs if j['section']==title for q in j['lines'][::2])>=4 for title in {j['section'] for j in jobs})

 temp=paths['review']/f'Studio{n}'
 temp.mkdir(exist_ok=True,parents=True)
 with (out/'run.log').open('a',encoding='utf8') as log:
  for attempt,seed in enumerate([41,89,137,54],1):
   goal=len(jobs) if attempt==1 else len(retry)
   done=0
   note(f'Pass {attempt} | rendering and inspecting {goal} batches')
   proc=subprocess.Popen(cmd('render',script),env=dict(os.environ,PODCAST_SEED=str(seed)),stdout=log,stderr=log)
   needed=set(retry) if attempt>1 else None
   retry=[]
   try:
    for index,j in enumerate(jobs,1):
     key=j['key']
     wav=cache/(key+'.wav')
     meta=wav.with_suffix('.json')
     folder=temp/key
     folder.mkdir(exist_ok=True)
     scorefile=folder/'best-score.json'
     if needed is not None and key not in needed:continue
     while not wav.exists():
      if proc.poll() is not None and not wav.exists():raise RuntimeError('Missing render '+key)
      time.sleep(2)
     note(f'Pass {attempt} | CPU checking {done+1}/{goal} | GPU rendering remaining clips')
     one=folder/'one.txt'
     one.write_text('# '+j['section']+'\n'+'\n'.join(j['lines']),encoding='utf8')
     os.environ['RETAKE_DIR']=str(cache)
     try:
      assert plan(one)[0]['key']==key
      align(j,whisper)
      rows=list(inspect(one))
      (folder/'checks.json').write_text(json.dumps(rows),encoding='utf8')
      timing=rows[0][1]
      marks=timing['times']+[timing['duration']]
      if any(b-a<.28 for a,b in zip(marks,marks[1:])):
       raise ValueError('Invalid turn timing. Retry or restore saved take.')
      title=publish(n,one,folder).split(' | ')[0]
      result=check(folder/(title+'.mp3'))
      events=result['events']
      score=[sum(e['priority']=='Hold' for e in events),len(events),sum(1-x for x in rows[0][1]['score'])]
     except ValueError as e:
      print(key,str(e),flush=True)
      score=[999,999,999]
     finally:os.environ.pop('RETAKE_DIR',None)
     if scorefile.exists() and (folder/'best.wav').exists() and json.loads(scorefile.read_text())<score:
      score=json.loads(scorefile.read_text())
      for ext in ['wav','json']:shutil.copy2(folder/('best.'+ext),cache/(key+'.'+ext))
     if score[0]<999:
      scorefile.write_text(json.dumps(score))
      for ext in ['wav','json']:shutil.copy2(cache/(key+'.'+ext),folder/('best.'+ext))
     if score[1] and attempt<4:retry.append(key)
     elif score[0]==999:raise ValueError('No valid take '+key)
     done+=1
     note(f'Pass {attempt} | inspected {done}/{goal}')
   finally:
    proc.wait()
   if proc.returncode:raise RuntimeError('GPU render failed')
   if not retry:break
   note(f'Pass {attempt} | retrying {len(retry)} flagged clips')
   for k in retry:
    for ext in ['wav','json']:
     f=cache/(k+'.'+ext)
     if f.exists():f.replace(temp/k/('last.'+ext))
  rows=list(inspect(script))
  (out/'checks.json').write_text(json.dumps(rows),encoding='utf8')
  note('Checking final MP3 and transitions')
  title=publish(n,script).split(' | ')[0]
  note(title+' | '+check(out/(title+'.mp3'))['summary'])
if __name__=='__main__':
 cache.mkdir(parents=True,exist_ok=True)
 guard=(paths['audio']/'gpu.lock').open('a+b')
 guard.seek(0)
 msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
 whisper=WhisperModel(str(LAB/'whisper') if (LAB/'whisper/model.bin').exists() else 'base.en',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
 for episode in map(int,sys.argv[1:]):produce(episode)
