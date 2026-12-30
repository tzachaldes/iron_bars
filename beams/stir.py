# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,re
R=json.load(open('work/ocr_plan.json'))
W=json.load(open('work/words.json'))
st=[]
for r in R:
  m=re.search(r'(\d{1,2})\s?@\s?(\d{2})',r[5].replace('w','').replace('|','').replace('[',''))
  if not m or 'L' in r[5]: continue
  x0,y0,x1,y1=r[:4]; vert=(y1-y0)>(x1-x0)
  c=((x0+x1)/2,(y0+y1)/2)
  for s in st:
    if abs(s['c'][0]-c[0])<20 and abs(s['c'][1]-c[1])<30: s['hits'].append((m.group(1),m.group(2))); break
  else: st.append(dict(c=c,box=(x0,y0,x1,y1),vert=vert,hits=[(m.group(1),m.group(2))]))
nums=[(r[0],r[1],r[2],r[3],r[5]) for r in R if re.fullmatch(r'\d{2,4}',r[5])]
nums+=[(w[0],w[1],w[2],w[3],w[4]) for w in W if re.fullmatch(r'\d{2,4}',w[4]) and w[0]>4950]
out=[]
for s in st:
  from collections import Counter
  d,sp=Counter(s['hits']).most_common(1)[0][0]
  x0,y0,x1,y1=s['box']
  if s['vert']:
    cand=[n for n in nums if x1+1<=n[0]<=x1+25 and abs((n[1]+n[3])/2-(y0+y1)/2)<30 and n[3]-n[1]>n[2]-n[0]]
    cand.sort(key=lambda n:n[0])
  else:
    cand=[n for n in nums if y1+1<=n[1]<=y1+20 and abs((n[0]+n[2])/2-(x0+x1)/2)<30]
    cand.sort(key=lambda n:n[1])
  z=cand[0][4] if cand else None
  out.append(dict(x=round(s['c'][0]),y=round(s['c'][1]),vert=s['vert'],d=int(d),s=int(sp),zone=int(z) if z else None))
out.sort(key=lambda o:(o['y'],o['x']))
for i,o in enumerate(out): o['id']='S%d'%(i+1)
json.dump(out,open('work/stirrups.json','w'))
for o in out: print(o)
