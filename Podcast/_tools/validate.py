import sys
from pathlib import Path
from render import plan
source=Path(sys.argv[1])
if not source.read_text(encoding='utf-8-sig').startswith('# '):raise ValueError('Start with # Section name')
jobs=plan(source)
if not jobs:raise ValueError('Empty script')
for title in {j['section'] for j in jobs}:
 if sum('?' in line for j in jobs if j['section']==title for line in j['lines'][::2])<4:raise ValueError('Need four questions in '+title)
print(len(jobs),'batch(es) ready')
