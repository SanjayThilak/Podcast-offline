"""Local dialogue generator. Only source excerpts are passed to the writer."""
from pathlib import Path
import os,sys,re,hashlib
from render import root,plan
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
source=Path(sys.argv[1]);out=Path(sys.argv[2])
from layout import LAB
model=LAB/'writer'
device=os.getenv('PODCAST_WRITER_DEVICE','cuda')
torch.set_num_threads(4)
tok=AutoTokenizer.from_pretrained(model,local_files_only=True)
m=AutoModelForCausalLM.from_pretrained(model,torch_dtype=torch.bfloat16,device_map=device,local_files_only=True).eval()
text=source.read_text(encoding='utf-8-sig')
parts=[];buf=''
for line in re.findall(r'(?:[^\s]+[ \t]*){1,400}',text):
 if len(buf.split())>850 and (re.match(r'^\s*(?:figure |[0-9]\.[0-9])',line,re.I) or len(buf.split())>=1250):
  parts.append(buf);buf=''
 buf+=line+'\n'
if buf.strip():parts.append(buf)
if len(parts)>1 and len(parts[-1].split())<220:parts[-2:]=['\n'.join(parts[-2:])]
drafts=out.parent/'drafts';drafts.mkdir(exist_ok=True,parents=True)
chunks=[]
for i,part in enumerate(parts):
 print(f'Writing {i+1}/{len(parts)}',flush=True)
 f=drafts/(hashlib.sha256((part+'v4Frank').encode()).hexdigest()[:16]+'.txt')
 if not f.exists():
  prompt="""Turn the supplied notes into an English teaching interview. Only discuss the facts supplied. Keep technical terms, units, examples, calculations and caveats. Explain equations in spoken words. No greetings or lecturer names. Frank is curious, Maya gives longer, clear answers. Make the next question follow from the answer. Write at least four distinct questions. Output only plain text alternating lines, no markdown. Start with Frank and end with Maya. Every Frank line must start with Frank: followed by a real question about the notes. Every Maya line must start with Maya: followed by a factual answer to that question. Never write placeholders. Write four complete pairs for short inputs."""
  messages=[dict(role='system',content=prompt),dict(role='user',content=part)]
  inputs=tok.apply_chat_template(messages,add_generation_prompt=True,return_tensors='pt',return_dict=True).to(device)
  for attempt in range(3):
   torch.manual_seed(54+attempt)
   with torch.inference_mode():ids=m.generate(**inputs,max_new_tokens=2100,do_sample=True,temperature=.45+attempt*.1,repetition_penalty=1.05)
   raw=tok.decode(ids[0,inputs.input_ids.shape[1]:],skip_special_tokens=True)
   raw=raw.strip().replace('*','')
   if not raw.startswith('Frank:') and '?' in raw.split(chr(10))[0]:raw='Frank: '+raw
   turns=re.findall(r'(?im)^\s*(Frank|Maya)\s*:\s*([^\n]+)',raw.replace('*',''))
   if not any(t.strip().lower() in ('question?','explanation.') for r,t in turns) and len(turns)>=8 and len(turns)%2==0 and all(r.lower()==('frank','maya')[j%2] for j,(r,l) in enumerate(turns)) and sum('?' in t for r,t in turns[::2])>=4 and ids[0,-1].item() in [tok.eos_token_id,151643]:break
  else:
   f.with_suffix('.review').write_text(raw,encoding='utf8')
   raise ValueError('Review incomplete dialogue in '+str(f.with_suffix('.review')))
  f.write_text('\n'.join(r.title()+': '+t.strip() for r,t in turns),encoding='utf8')
 t=f.read_text(encoding='utf8')
 chunks.append('# '+str(i+1)+' · '+t.splitlines()[0][7:100]+'\n'+t)
 print(f'Written {i+1}/{len(parts)}',flush=True)
out.write_text('\n'.join(chunks),encoding='utf8')
plan(out)

