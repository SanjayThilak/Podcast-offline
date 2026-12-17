from layout import LAB
from voices import catalog,pair
from layout import paths
from pathlib import Path
import os,sys,hashlib,json,re,time
root=Path(__file__).resolve().parents[2]
def batches(script):
 for sec in re.split(r'(?m)^# ',script)[1:]:
  title,*lines=sec.strip().splitlines()
  host,expert=('Frank','Maya')
  pairs=[]
  for l in lines:
   if not l.strip() or l.strip() in ('Frank:','Maya:'):continue
   if l.startswith(host+': '):pairs.append([l])
   elif l.startswith(expert+': ') and pairs:pairs[-1].append(l)
   else:raise ValueError(l)
  if (len(pairs)<4 and not os.getenv("RETAKE_DIR")) or any(len(x)!=2 for x in pairs):raise ValueError(title)
  buf=[]
  for pair in pairs:
   if buf and len(' '.join(buf+pair).split())>395:
    yield title,buf
    buf=[]
   buf+=pair
  if buf:yield title,buf
def plan(path):
 return [dict(section=t,lines=l,key=hashlib.sha256(('\n'.join(l)+os.getenv('FM_KEY','FrankMaya41v2')).encode()).hexdigest()[:16]) for t,l in batches(path.read_text(encoding='utf-8-sig'))]
if __name__=='__main__':
 path=Path(sys.argv[1]).resolve();cache=Path(os.environ.get('RETAKE_DIR',paths['audio']/'cache'));cache.mkdir(exist_ok=True)
 preview=sys.argv[1]=='--preview'
 if preview:
  cache=paths['publish']/'Voices'
  cache.mkdir(exist_ok=True)
 jobs=[dict(section=name,key=name) for name in sys.argv[2:]] if preview else plan(path)
 if not jobs:raise ValueError('No sections')
 todo=[j for j in jobs if not (cache/(j['key']+'.wav')).exists()]
 print(len(jobs),'batches, remaining',len(todo))
 if not todo:quit()
 # Serialise standalone previews and batch renders on Windows.
 import msvcrt
 device_lock=(paths['audio']/'renderer.lock').open('a+b')
 device_lock.seek(0)
 while True:
  try:msvcrt.locking(device_lock.fileno(),msvcrt.LK_NBLCK,1);break
  except OSError:time.sleep(3)
 os.chdir(LAB)
 os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
 sys.path.insert(0,str(Path('vv').resolve()))
 import torch,soundfile as sf,numpy as np
 from vibevoice.modular.modeling_vibevoice_inference import VibeVoiceForConditionalGenerationInference as Model
 from vibevoice.processor.vibevoice_processor import VibeVoiceProcessor
 refs=[] if preview else [str(catalog[n]) for n in pair]
 p=VibeVoiceProcessor.from_pretrained('processor')
 m=Model.from_pretrained('vibe',torch_dtype=torch.bfloat16,device_map='cuda:0',attn_implementation='sdpa').eval()
 m.set_ddpm_inference_steps(num_steps=10)
 for idx,j in enumerate(todo,1):
  k=j['key']
  if preview:
   print(f'Writing {idx}/{len(todo)}',flush=True)
   refs=[str(catalog[k])]
   text=f'Speaker 1: Hi, my name is {k}, and this is how I sound.'
  else:text='\n'.join(j['lines']).replace('Frank:','Speaker 1:').replace('Maya:','Speaker 2:')
  print('Rendering',k,j['section'],flush=True)
  inputs=p(text=[text],voice_samples=[refs],padding=True,return_tensors='pt',return_attention_mask=True)
  torch.manual_seed(int(os.environ.get('PODCAST_SEED','54')))
  with torch.inference_mode():
   out=m.generate(**{k:v.cuda() if torch.is_tensor(v) else v for k,v in inputs.items()},max_new_tokens=2300,cfg_scale=1.3,tokenizer=p.tokenizer,generation_config={'do_sample':False},verbose=False,is_prefill=True)
  x=out.speech_outputs[0].float().cpu().numpy().reshape(-1)
  if not np.isfinite(x).all() or len(x)<24000*(1 if preview else 3):raise ValueError(k)
  tmp=cache/(k+'.temp.wav');sf.write(tmp,x,24000,subtype='FLOAT');tmp.replace(cache/(k+'.wav'))
  if preview:print(f'Written {idx}/{len(todo)}',flush=True)
  del inputs,out
  print('Saved',k,len(x)/24000,flush=True)



