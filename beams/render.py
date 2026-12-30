# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,sys
sys.path.insert(0,'beams')
from shapes import bar, stirrup, _canvas, _txt
D=json.load(open('work/out/order.json'))
def tie(path,L,inner):
    import math
    im,d=_canvas(); y=22; r=12; xl,xr=60,240; t=20
    a=lambda cx,sg:[(cx-sg*r*math.sin(k/16*math.pi),y+r-r*math.cos(k/16*math.pi)) for k in range(17)]
    pts=[(xl+r+t,y+2*r),(xl+r,y+2*r)]+[(xl+r-r*math.sin(k/16*math.pi),y+r+r*math.cos(k/16*math.pi)) for k in range(17)]
    pts+=[(xr-r,y)]+[(xr-r+r*math.sin(k/16*math.pi),y+r-r*math.cos(k/16*math.pi)) for k in range(17)]+[(xr-r-t,y+2*r)]
    d.line(pts,fill='black',width=5,joint='curve')
    _txt(d,(150,y+2*r+24),f'L={L} · {inner}'); im.save(path)
for r in D['rows']:
    p=f"work/out/shapes/F{r['fig']}.png"
    if r['shape']=='stirrup': stirrup(p,r['segs'][0],r['segs'][1],r['L'])
    elif r['shape']=='tie': tie(p,r['L'],r['segs'][0])
    elif r['shape']=='u':
        im,d=_canvas(); a,b,c=r['segs']; d.line([(105,12),(105,72),(195,72),(195,12)],fill='black',width=4)
        _txt(d,(88,42),a); _txt(d,(150,84),b); _txt(d,(212,42),c); im.save(p)
    else: bar(r['segs'],p)
print('ok',len(D['rows']))
