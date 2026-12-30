# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,collections,re
W=json.load(open('work/words.json'))
lines=collections.defaultdict(list)
for w in W: lines[(w[5],w[6])].append(w)
C=[]
for k,v in lines.items():
  s=' '.join(x[4] for x in v)
  x0=min(x[0] for x in v);x1=max(x[2] for x in v);y0=min(x[1] for x in v);y1=max(x[3] for x in v)
  if 'L=' not in s or x0<4950: continue
  vert=y1-y0>30
  if vert: nb=[w for w in W if x0-4<=w[0]<=x1+4 and y0-40<=w[1]<=y1+90 and (w[5],w[6])!=k]
  else: nb=[w for w in W if abs(w[1]-y0)<=4 and x0-60<=w[0]<=x1+60 and (w[5],w[6])!=k]
  full=s+' '+' '.join(w[4] for w in sorted(nb,key=lambda w:(w[1],w[0])))
  m=re.match(r'(\d+)(@\d+)? L=(\d+)',s)
  d=int(m.group(1)); L=int(m.group(3))
  pos='ע' if re.search(r'ב \. ע|^ע$| ע ',full) else ('ת' if re.search(r'ב \. ת| ת ',full) else '?')
  # count: last integer token in own line, or separate short int
  mm=re.search(r'ב \. [עת] (\d+)$',s); n=int(mm.group(1)) if mm else None
  if n is None:
    ints=[w[4] for w in nb if re.fullmatch(r'\d+|\d+x\d+',w[4])]
    n=ints[-1] if ints else None
  lay=re.findall(r'\.(\d)',full)
  C.append(dict(x=x0,y=y0,x1=x1,y1=y1,v=vert,d=d,L=L,pos=pos,n=n,lay=''.join(lay),raw=full))
C.sort(key=lambda c:(c['y'],c['x']))
for i,c in enumerate(C): c['id']=i+1
json.dump(C,open('work/callouts.json','w'),ensure_ascii=False)
for c in C:
  if c['n'] is None or not isinstance(c['n'],int): print(c['id'],c['x'],c['y'],c['v'],c['raw'],'->',c['n'])
print(len(C))
