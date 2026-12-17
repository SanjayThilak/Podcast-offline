from layout import paths
from render import *
P=root/'Podcast'
cache=paths['audio']/'cache'
def flags(d):
 result=[]
 for i,(pitch,score) in enumerate(zip(d['pitch'],d['score'])):
  female=pair[i%2]=='Maya' or '_woman' in catalog[pair[i%2]].stem
  if (female and pitch<159) or (not female and (pitch>158 or pitch<75)):result.append(f'voice {i+1}')
  if score<(.62 if i%2 else .57):result.append(f'text {i+1}')
 if any(b<=a for a,b in zip(d['times'],d['times'][1:])):result.append('order')
 if any(len(x.split())>=10 or len(y.split())>=10 for x,y in d['issues']):result.append('omission')
 return result
def inspect(path):
 for i,j in enumerate(plan(path)):
  f=cache/(j['key']+'.json')
  if not f.exists():yield j,None,['pending'];continue
  d=json.loads(f.read_text());yield j,d,flags(d)
if __name__=='__main__':
 for i,(j,d,issues) in enumerate(inspect(Path(sys.argv[1]))):
  if d and (issues or d['issues']):print(i+1,j['key'],issues,d['pitch'],str(d['issues'])[:175])
