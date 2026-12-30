# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,sys
sys.path.insert(0,'beams')
from shapes import bar, stirrup, _canvas, _txt
D=json.load(open('work/out/order.json'))
def tie(path,L,inner):
    import math
    im,d=_canvas(); y=50; r=12; xl,xr=66,234
    pts=[(xl,y-r-8),(xl,y-r)]+[(xl+r-r*math.cos(t/10*math.pi/2),y-r+r*math.sin(t/10*math.pi/2)) for t in range(11)]
    pts+=[(xr-r,y)]+[(xr-r+r*math.sin(t/10*math.pi/2),y-r+r*math.cos(t/10*math.pi/2)) for t in range(11)]+[(xr,y-r-8)]
    d.line(pts,fill='black',width=5,joint='curve')
    _txt(d,(150,y+22),f'L={L} · {inner}'); im.save(path)
for r in D['rows']:
    p=f"work/out/shapes/F{r['fig']}.png"
    if r['shape']=='stirrup': stirrup(p,r['segs'][0],r['segs'][1],r['L'])
    elif r['shape']=='tie': tie(p,r['L'],r['segs'][0])
    elif r['shape']=='u':
        im,d=_canvas(); a,b,c=r['segs']; d.line([(105,12),(105,72),(195,72),(195,12)],fill='black',width=4)
        _txt(d,(88,42),a); _txt(d,(150,84),b); _txt(d,(212,42),c); im.save(p)
    else: bar(r['segs'],p)
print('ok',len(D['rows']))
