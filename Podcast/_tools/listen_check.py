from layout import LAB
from voices import labels,catalog
"""CPU-only inspection of the actual encoded episode."""
import os
os.environ.update(OMP_NUM_THREADS="2",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="2")
from layout import ROOT
import sys,json,re,hashlib,html
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
import torch
from safetensors.torch import load_file

torch.set_num_threads(2)
torch.set_grad_enabled(False)
lab=LAB
weights=lab/'ve.safetensors'
if hashlib.sha256(weights.read_bytes()).hexdigest().lower()!='f0921cab452fa278bc25cd23ffd59d36f816d7dc5181dd1bef9751a7fb61f63c':
    raise ValueError('Check voice encoder weights')
state=load_file(str(weights))
net=torch.nn.LSTM(40,256,3,batch_first=True).eval()
net.load_state_dict({k[5:]:v for k,v in state.items() if k.startswith('lstm.')})
mel=np.linspace(0,15+np.log(8)/np.log(6.4)*27,42)
hz=np.where(mel<15,mel*200/3,1000*6.4**((mel-15)/27))
freq=np.arange(201)*40
filters=torch.tensor(np.array([np.maximum(0,np.minimum((freq-a)/(b-a),(c-freq)/(c-b)))*2/(c-a) for a,b,c in zip(hz,hz[1:],hz[2:])]),dtype=torch.float32)
def embed(x,s):
    x=resample_poly(x,16000,s)
    if len(x)<25600:x=np.pad(x,(0,25600-len(x)))
    x=x/(np.max(abs(x))+1e-8)*.8
    st=torch.stft(torch.from_numpy(x.astype('float32')),400,160,window=torch.hann_window(400),return_complex=True)
    spec=(filters@st.abs().square()).T
    starts=list(range(0,len(spec)-159,80))
    if len(spec)-160-starts[-1]>35:starts.append(len(spec)-160)
    frames=torch.stack([spec[i:i+160] for i in starts])
    last=net(frames)[1][0][-1]
    vec=torch.relu(last@state['proj.weight'].T+state['proj.bias'])
    return np.array(starts)/100,torch.nn.functional.normalize(vec).numpy()
def reference(name):
    x,s=sf.read(catalog[labels[name]],dtype='float32')
    v=embed(x if x.ndim==1 else x.mean(1),s)[1].mean(0)
    return v/np.linalg.norm(v)
refs=np.stack([reference(n) for n in ('Frank','Maya')])
def measure(mp3):
    body=mp3.with_suffix('.html').read_text(encoding='utf8')
    turns=[(float(a),b) for a,b in re.findall(r'<button data-t="([\d.]+)" class="(Frank|Maya)"',body)]
    rows=[]
    with sf.SoundFile(mp3) as f:
        s=f.samplerate
        if not turns or f.channels!=1:raise ValueError('Missing transcript or unexpected channel count')
        for i,(start,name) in enumerate(turns):
            end=turns[i+1][0] if i+1<len(turns) else len(f)/s
            f.seek(round(start*s))
            x=f.read(round(end*s)-round(start*s),dtype='float32')
            if len(x)<s//4:raise ValueError('Invalid timestamp '+str(start))
            times,v=embed(x,s)
            sims=v@refs.T
            if name=='Maya':sims=sims[:,::-1]
            n=s//100
            levels=10*np.log10(1e-12+np.mean(x[:len(x)//n*n].reshape(-1,n)**2,axis=1))
            level=float(np.percentile(levels,90))
            floor=float(np.percentile(levels,5))
            peak=np.abs(x)
            diff=np.abs(np.diff(x))
            # Compare a sudden step with the surrounding waveform.
            d=diff[:len(diff)//n*n].reshape(-1,n)
            jumps=d.max(1)/(np.sqrt((d*d).mean(1))+1e-7)
            clicks=np.where((jumps>10)&(d.max(1)>.075))[0]/100
            minor=[]
            if os.getenv('STRICT_CLICKS') != '1':
                for c in clicks:
                    k=round(c*100)
                    # Only low-amplitude, isolated transients within active speech.
                    if k<10 or k+10>=len(levels):continue
                    nearby=np.r_[levels[k-8:k-1],levels[k+2:k+9]]
                    if (d[k].max()<.18 and jumps[k]<14 and
                        np.count_nonzero(abs(clicks-c)<.15)==1 and
                        np.count_nonzero(nearby>level-18)>=4):
                        minor.append(float(c))
            rows.append(dict(minor=minor,start=start,end=end,name=name,level=level,floor=floor,
                windows=np.column_stack([times,sims]).round(4).tolist(),clicks=clicks.tolist(),
                peak=float(peak.max()),clipped=int((peak>.998).sum()),
                silence=float(np.mean(levels<-65)),levels=levels.round(1).tolist()))
    return rows
def analyse(rows,checks):
    mapping=[]
    for batch,(job,data,issues) in enumerate(checks,1):
        for i,line in enumerate(job['lines']):
            mapping.append((batch,line.split(':',1)[0],data['score'][i],issues))
    if len(mapping)!=len(rows):raise ValueError('Transcript and batch counts disagree')
    findings=[]
    for i,d in enumerate(rows):
        batch,name,score,flags=mapping[i]
        if name!=d['name']:raise ValueError('Speaker order mismatch')
        start=d['start']
        def flag(kind,text,offset=0):
            findings.append(dict(priority=kind,time=round(start+float(offset),2),batch=batch,turn=i+1,speaker=labels[name],reason=text))
        if i==0 or mapping[i-1][0]!=batch:
            if flags:flag('Hold','Batch alignment flags: '+', '.join(flags))
            if i:
                prior=rows[i-1]['levels']
                if max(prior[-48:-4])>-58:flag('Hold','Sound in the inserted gap before this batch',-.45)
                if i>=2 and abs(rows[i-2]['level']-d['level'])>4:
                    flag('Check','Same speaker changes level by over 4 dB across join')
        if score<.8:flag('Check',f'Text match {score:.0%}. Check names, numbers and missing words.')
        w=np.array(d['windows'])
        margin=w[:,1]-w[:,2]
        weak=np.where(margin<.02)[0]
        if len(weak)>1 and np.any(np.diff(weak)<=2):
            flag('Hold','Repeated low speaker separation. Check for a voice switch.',w[weak[np.where(np.diff(weak)<=2)[0][0]],0])
        elif np.median(margin)<.15 or np.median(w[:,1])<.73:
            flag('Check','Weak match to the expected voice',w[margin.argmin(),0])
        elif margin.min()<-.02:
            flag('Check','Brief closer match to the other speaker',w[margin.argmin(),0])
        if d['floor']>-43 or d['level']-d['floor']<28:
            flag('Hold',f'Raised quiet level ({d["floor"]:.0f} dBFS). Listen for background sound.')
        if d['clipped']>=3:flag('Hold','Possible clipping')
        for c in d['clicks']:
            if c not in d.get('minor',[]):flag('Check','Sharp transient. Check for a click or consonant.',c)
        levels=np.array(d['levels'])
        edges=np.diff(np.r_[0,(levels<-85).astype(int),0])
        for a,b in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1)):
            if a>3 and b<len(levels)-3 and b-a>=5 and min(levels[a-3:a].max(),levels[b:b+3].max())>-28:
                flag('Hold','Abrupt silence between loud frames',a/100)
    return sorted(findings,key=lambda v:(v['priority']!='Hold',v['time']))

def report(mp3,rows,checks):
    events=analyse(rows,checks)
    holds=sorted(set(e['batch'] for e in events if e['priority']=='Hold'))
    result='REVIEW REQUIRED' if events else 'No automated flags'
    summary=f'{result} | {len(rows)} turns | {len(checks)-1} joins | {len(events)} findings | priority batches {holds}'
    notes=[round(d['start']+c,2) for d in rows for c in d.get('minor',[])]
    data=dict(minor_speech_transients_seconds=notes,summary=summary,mp3=mp3.name,sha256=hashlib.sha256(mp3.read_bytes()).hexdigest(),events=events)
    dest=mp3.parent
    (dest/'inspection.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    page="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
    <title>Listening review</title><style>body{max-width:850px;margin:auto;padding:20px;font:17px/1.5 system-ui;color:#172734;background:#f4f6fb}
    header{position:sticky;top:0;background:#f4f6fb;padding:8px 0}audio,button{width:100%}button{text-align:left;font:inherit;background:white;margin:4px 0;padding:12px;border:1px solid #ccd6e2;border-radius:8px;cursor:pointer}button:focus{outline:3px solid #2266cc}b{color:#8f3418}</style>"""
    page+=f'<header><strong>{html.escape(mp3.name)} · {summary}</strong><br><audio controls src="{html.escape(mp3.name)}"></audio></header><p>Select a finding to start two seconds earlier. Hold items come first. These signals need listening confirmation.</p>'
    for e in events:
        t=e['time']
        page+=f"""<button onclick="const a=document.querySelector('audio');a.currentTime={max(0,t-2):.2f};a.play()"><b>{e['priority']} · {int(t)//60:02}:{int(t)%60:02} · Batch {e['batch']} · {e['speaker']}</b><br>{html.escape(e['reason'])}</button>"""
    (dest/'Listen and review.html').write_text(page,encoding='utf8')
    (dest/'INSPECTION.txt').write_text(summary,encoding='utf8')
    print(summary)
if __name__=='__main__':
    mp3=Path(sys.argv[1])
    checks=json.loads((mp3.parent/'checks.json').read_text(encoding='utf8'))
    report(mp3,measure(mp3),checks)
