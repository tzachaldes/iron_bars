import json,sys
sys.path.insert(0,'beams')
from shapes import bar, stirrup, _canvas, _txt
D=json.load(open('work/out/order.json'))
def tie(path,L,inner):
    im,d=_canvas(); d.line([(60,50),(240,50)],fill='black',width=4)
    d.arc([46,36,74,64],90,270,fill='black',width=4); d.arc([226,36,254,64],270,90,fill='black',width=4)
    _txt(d,(150,34),inner); _txt(d,(150,74),f'L={L}'); im.save(path)
for r in D['rows']:
    p=f"work/out/shapes/F{r['fig']}.png"
    if r['shape']=='stirrup': stirrup(p,r['segs'][0],r['segs'][1],r['L'])
    elif r['shape']=='tie': tie(p,r['L'],r['segs'][0])
    elif r['shape']=='u':
        im,d=_canvas(); a,b,c=r['segs']; d.line([(105,12),(105,72),(195,72),(195,12)],fill='black',width=4)
        _txt(d,(88,42),a); _txt(d,(150,84),b); _txt(d,(212,42),c); im.save(p)
    else: bar(r['segs'],p)
print('ok',len(D['rows']))
