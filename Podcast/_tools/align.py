from layout import paths
from pathlib import Path
import os,json,re,difflib,sys,time
import numpy as np,soundfile as sf
from render import plan,root
os.environ['HF_HUB_OFFLINE']='1'
from faster_whisper import WhisperModel
def norm(t):
 return re.findall(r"[a-z0-9]+",t.lower().replace("’","'").replace("'","").replace("metre","meter").replace("litre","liter").replace("tonnes","tons").replace("sulph","sulf"))
def align(j,w):
 k=j['key'];f=paths['audio']/'cache'/k;wav=f.with_suffix('.wav');o=f.with_suffix('.json')
 if o.exists() and o.stat().st_mtime>wav.stat().st_mtime:return
 segs,info=w.transcribe(str(wav),language='en',word_timestamps=True,beam_size=4,condition_on_previous_text=False)
 words=[a for s in segs for a in s.words];actual=[];times=[]
 for a in words:
  for word in norm(a.word):actual.append(word);times.append(a.start)
 expected=[];bounds=[]
 for line in j['lines']:
  bounds.append(len(expected));expected.extend(norm(line.split(': ',1)[1]))
 match=difflib.SequenceMatcher(None,expected,actual,autojunk=False)
 pairs={i+q:b+q for i,b,n in match.get_matching_blocks() for q in range(n)}
 if not pairs:raise ValueError('no alignment '+k)
 starts=[];scores=[];issues=[]
 for i,b in enumerate(bounds):
  end=(bounds+[len(expected)])[i+1];hits=[p for p in range(b,end) if p in pairs]
  starts.append(max(0,times[pairs[hits[0]]]-.29*(hits[0]-b)-.08) if hits else info.duration*b/len(expected))
  scores.append(round(len(hits)/(end-b),2))
 starts[0]=0
 for op,a,b,c,d in match.get_opcodes():
  if op!='equal' and (max(b-a,d-c)>=5 or (b==len(expected) and b-a>=2)):
   issues.append([' '.join(expected[a:b]),' '.join(actual[c:d])])
 x,s=sf.read(wav);pitch=[]
 for a,b in zip(starts,starts[1:]+[info.duration]):
  hz=[]
  for u in range(int((a+.15)*s),int((b-.14)*s),1440):
   y=x[u:u+1440];r=np.correlate(y,y,'full')[1439:]
   if len(r)<400 or r[0]<.16:continue
   p=r[74:356].argmax()+74
   if r[p]>.58*r[0]:hz.append(s/p)
  pitch.append(int(np.median(hz)) if hz else 0)
 data=dict(duration=info.duration,times=starts,score=scores,pitch=pitch,issues=issues,heard=''.join(a.word for a in words))
 t=o.with_suffix('.tmp');t.write_text(json.dumps(data),encoding='utf8');t.replace(o)
 print(k,round(info.duration),scores,pitch,issues,flush=True)
