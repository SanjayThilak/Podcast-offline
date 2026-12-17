from layout import paths
from voices import labels,pair
from quality import *
import subprocess,html
import numpy as np,soundfile as sf,imageio_ffmpeg as ff
def publish(n,path,folder=None,preview=False):
 out=folder or paths['publish']/f'Episode{n}'
 out.mkdir(exist_ok=True,parents=True)
 rows=list(inspect(path))
 if preview:rows=rows[:1]
 if not rows or any(not d for _,d,_ in rows):raise ValueError('Missing audio or timestamps')
 bad=[str(i+1) for i,(_,d,issues) in enumerate(rows) if issues]
 title='Episode '+str(n)+(' - Review' if bad else '')
 target=out/(title+'.mp3')
 tmp=out/'encoding.tmp.mp3'
 body=[];nav=[];last=None;pos=0;marks=[];trans=[]
 esc=html.escape
 with subprocess.Popen([ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','f32le','-ar','24000','-ac','1','-i','pipe:0','-af','loudnorm=I=-17:TP=-1.5:LRA=11','-ar','48000','-b:a','128k',str(tmp)],stdin=subprocess.PIPE) as proc:
  for i,(job,d,issues) in enumerate(rows):
   x,s=sf.read(cache/(job['key']+'.wav'),dtype='float32')
   if s!=24000 or not np.isfinite(x).all() or abs(len(x)/s-d['duration'])>.1:raise ValueError(job['key'])
   if 'order' not in issues:
    y=[];offsets=[];count=0
    bounds=[round(t*s) for t in d['times']]+[len(x)]
    for ix,(a,b) in enumerate(zip(bounds,bounds[1:])):
     piece=x[a:b]
     if ix%2 and len(piece)>s:
      piece=np.frombuffer(subprocess.check_output([ff.get_ffmpeg_exe(),'-loglevel','error','-f','f32le','-ar',str(s),'-ac','1','-i','pipe:0','-af','atempo=1.05','-f','f32le','pipe:1'],input=piece.tobytes()),dtype='float32')
     if ix and os.getenv('STUDIO_PAUSES'):
      gap=np.zeros(int(s*(.55 if ix%2 else .7)),dtype='float32')
      y.append(gap);count+=len(gap)
     offsets.append(count/s);y.append(piece);count+=len(piece)
    x=np.concatenate(y);d['times']=offsets
   section=job['section']
   if pos:
    gap=int(s*(1.1 if last!=section else .65));proc.stdin.write(bytes(gap*4));pos+=gap
   if last!=section:
    nav.append(f'<option value="{pos/s}">{esc(section)}</option>')
    body.append('<h2>'+esc(section)+'</h2>');last=section
   if len(d['times'])!=len(job['lines']):raise ValueError('turn count')
   for t,line in zip(d['times'],job['lines']):
    t=pos/s+t
    if marks and t<=marks[-1]:t=marks[-1]+.01
    marks.append(t);speaker,text=line.split(': ',1);stamp=f'{int(t//60):02}:{int(t%60):02}'
    trans.append(f'{stamp} {labels[speaker]}: {text}')
    body.append(f'<button data-t="{t:.3f}" class="{speaker}"><b>{stamp} · {labels[speaker]}</b>{esc(text)}</button>')
   fade=np.linspace(0,1,128);x[:128]*=fade;x[-128:]*=fade[::-1]
   proc.stdin.write(x.tobytes());pos+=len(x)
  proc.stdin.close()
  if proc.wait():raise RuntimeError('MP3 encode failed')
 if abs(sf.info(tmp).duration-pos/24000)>.15 or marks[-1]>=pos/24000:raise ValueError('duration mismatch')
 msg='Review needed for batches '+', '.join(bad) if bad else f'{pair[0]} & {pair[1]} · Select a turn to play'
 page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Podcast | TITLE</title>
<style>body{margin:auto;max-width:780px;background:#faf9f5;color:#142d37;font:17px/1.6 system-ui;padding:0 16px 70vh}header{position:sticky;top:0;background:#faf9f5;padding:12px 0;border-bottom:1px solid #ccc}strong{font-size:21px}small,b{display:block;color:#12695c}audio{width:100%;display:block;margin:8px 0}select,input{font:inherit;max-width:100%;box-sizing:border-box;padding:5px;border:1px solid #b1c2c1;border-radius:6px}select{width:55%}input{width:42%}button{font:inherit;color:inherit;width:100%;text-align:left;background:transparent;border:0;border-left:4px solid transparent;padding:12px;cursor:pointer;scroll-margin-top:255px}.Maya{font-weight:600}.Maya b{color:#985121}b{font-size:14px}button:hover,.on{background:#e2f2eb;border-color:#207763}h2{font-size:22px;margin-top:36px}</style>
<header><strong>Podcast · TITLE</strong><small>MSG</small><audio id="p" controls preload="metadata" src="AUDIO"></audio><select aria-label="Section" id="nav"><option value="">Jump to section</option>OPTIONS</select> <input type="search" id="find" placeholder="Search transcript" aria-label="Search transcript"><br><label><input style="width:auto" type="checkbox" id="follow" checked> Follow playback</label></header><main>BODY</main>
<script>const p=document.querySelector('#p'),rows=[...document.querySelectorAll('button')],q=document.querySelector('#find'),nav=document.querySelector('#nav'),follow=document.querySelector('#follow');let last;
function play(t){p.currentTime=+t;p.play()}
rows.forEach(r=>r.onclick=()=>play(r.dataset.t));nav.onchange=()=>{if(nav.value){q.value='';q.oninput();play(nav.value)}};
q.oninput=()=>{rows.forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q.value.toLowerCase()));document.querySelectorAll('h2').forEach(h=>h.hidden=!!q.value)};
p.ontimeupdate=()=>{let r=rows.filter(r=>+r.dataset.t<=p.currentTime+.04).pop();if(r&&r!==last){last?.classList.remove('on');r.classList.add('on');last=r;if(follow.checked&&!q.value)r.scrollIntoView({block:'start'})}}</script></html>"""
 page=page.replace('TITLE',title).replace('MSG',msg).replace('AUDIO',target.name).replace('OPTIONS',''.join(nav)).replace('BODY',''.join(body))
 tmp.replace(target)
 (out/(title+'.html')).write_text(page,encoding='utf8')
 (out/(title+'.txt')).write_text('\n'.join(trans),encoding='utf8')
 return f'{title} | {len(rows)} batches | {len(marks)} turns | {pos/24000:.1f} seconds | {msg}'
if __name__=='__main__':print(publish(sys.argv[1],Path(sys.argv[2])))
