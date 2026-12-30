# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,collections,re,sys
W=json.load(open('work/words.json'))
labs=[w for w in W if re.fullmatch(r'101-\d+-A',w[4]) and w[0]<4950]
rows={663:(150,660),1180:(690,1175),1166:(690,1175),1795:(1210,1790),1802:(1210,1790),2418:(1830,2405),2408:(1830,2405),2398:(1830,2400)}
out={}
for l in labs:
  y0,y1=rows[l[1]]
  same=sorted([m[0] for m in labs if abs(rows[m[1]][0]-y0)<5])
  i=same.index(l[0]); x0=l[0]-120; x1=(same[i+1]-120) if i+1<len(same) else 4950
  ws=[w for w in W if x0<=w[0]<x1 and y0<=w[1]<=y1+10]
  lines=collections.defaultdict(list)
  for w in ws: lines[(w[5],w[6])].append(w)
  txt=[]
  for k,v in sorted(lines.items(),key=lambda kv:(kv[1][0][1],kv[1][0][0])):
    s=' '.join(x[4] for x in v)
    if re.search(r'\d',s): txt.append(s)
  out[l[4]]=(x0,y0,x1,y1)
  print('##',l[4],(x0,y0,x1,y1),' | '.join(txt))
json.dump(out,open('work/sect_boxes.json','w'))
