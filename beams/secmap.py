# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,re
sb=json.load(open('work/sect_boxes.json'));O=json.load(open('work/ocr_sect.json'))
d=json.load(open('work/out/order.json'))
def secs(el):
    m=re.match(r'101-(\d+)(?:\.\.(\d+)|/(\d+))?',el)
    if not m: return []
    a=int(m.group(1))
    if m.group(2): return [n for n in range(a,int(m.group(2))+1) if f'101-{n}-A' in sb]
    r=[a]+([int(m.group(3))] if m.group(3) else [])
    return [n for n in r if f'101-{n}-A' in sb]
def boxes(n):
    x0,y0,x1,y1=sb[f'101-{n}-A'];return [b for b in O if x0<=b[0]<=x1 and y0<=b[1]<=y1],(x0,y0,x1,y1)
out={}
for r in d['rows']:
    S=secs(r['el'])
    if not S: continue
    pats=[]
    if r['shape'] in('stirrup','tie','u') or r['kind'] in('חישוק','קלמרה','סיכה'): pats=[f"L={r['L']}"]
    elif r['kind']=='ברזל אמצע ב.א':
        m=re.search(r'Ø(\d+)@(\d+)',r['loc']); pats=[f"{m.group(1)}@{m.group(2)}"] if m else [f"w{r['d']}"]
    else: pats=[f"L={r['L']}"]
    hit=None
    for n in S:
        bx,(x0,y0,x1,y1)=boxes(n)
        for b in bx:
            t=b[5].replace(' ','')
            if any(p in t for p in pats):
                w,h=x1-x0,y1-y0;hit=[n,round((b[0]-x0)/w,4),round((b[1]-y0)/h,4),round((b[2]-b[0])/w,4),round((b[3]-b[1])/h,4)];break
        if hit: break
    out[r['fig']]=hit or [S[0]]
json.dump(out,open('work/out/secmap.json','w'))
print(len(out),sum(1 for v in out.values() if len(v)>1),'with box')
