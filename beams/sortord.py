# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json,re
P='work/out/order.json'; D=json.load(open(P))
def key(code):
    m=re.match(r'101-(\d+)',code)
    return (0,int(m.group(1)),code) if m else (1,0,code)
D['elems'].sort(key=lambda e:key(e['code']))
order={e['code']:i for i,e in enumerate(D['elems'])}
D['rows'].sort(key=lambda r:(order[r['el']],r['fig']))
for i,r in enumerate(D['rows']): r['fig']=i+1
D.pop('SH',None);D.pop('FS',None)
json.dump(D,open(P,'w'),ensure_ascii=False)
print([e['code'] for e in D['elems']])
