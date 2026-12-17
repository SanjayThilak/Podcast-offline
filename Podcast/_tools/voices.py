from layout import LAB
import os,re,hashlib
catalog={}
for path in sorted((LAB/'vv/demo/voices').glob('*.wav')):
 m=re.fullmatch(r'[a-z]+-([A-Za-z0-9]+)_(?:man|woman)(?:_bgm)?',path.stem)
 if m:catalog[m[1]]=path
for name in ['Frank','Maya']:
 path=LAB/f'studio{name}.wav'
 if path.exists():catalog[name]=path
def lookup(value):
 for name in catalog:
  if name.lower()==value.lower():return name
 raise SystemExit('Unknown voice '+value+'. Available: '+', '.join(catalog))
def signature(name):
 return hashlib.sha256(catalog[name].read_bytes()).hexdigest()[:16]
pair=[os.getenv('FM_HOST','Frank'),os.getenv('FM_EXPERT','Maya')]
labels=dict(zip(['Frank','Maya'],pair))
