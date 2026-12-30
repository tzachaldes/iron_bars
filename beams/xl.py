# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import json, openpyxl
from openpyxl.drawing.image import Image as XImg
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
D=json.load(open('work/out/order.json')); R=D['rows']; EN={e['code']:e['name'] for e in D['elems']}
wb=openpyxl.Workbook(); ws=wb.active; ws.title='הזמנה'; ws.sheet_view.rightToLeft=True
H=['פיגורה','אלמנט','סוג','קוטר','כמות','אורך L (ס"מ)','צורה (מידות בס"מ)','ק"ג ליח\'','סה"כ ק"ג','מיקום והערות','ודאות %','מה לבדוק']
ws.append(['הזמנת ברזל קורות. טיוטה לבדיקה, לא נשלחה לספק.'])
ws['A1'].font=Font(bold=True,size=13); ws.append([]); ws.append(H)
hf=PatternFill('solid',fgColor='DDEBF7'); gf=PatternFill('solid',fgColor='E3ECF0'); yf=PatternFill('solid',fgColor='FFF2CC'); rf=PatternFill('solid',fgColor='F8CBAD')
for c in ws[3]: c.font=Font(bold=True); c.fill=hf; c.alignment=Alignment(wrap_text=True)
cur=None; sub=0
def close():
    if cur is None: return
    ws.append(['',f'סה"כ {cur}','','','','','','',round(sub,1),f'{sub/1000:.2f} טון'])
    for c in ws[ws.max_row]: c.font=Font(bold=True)
for r in R:
    if r['el']!=cur:
        close(); cur=r['el']; sub=0
        ws.append(['',f"{cur} · {EN[cur]}"]); 
        for c in ws[ws.max_row]: c.fill=gf; c.font=Font(bold=True)
    sub+=r['kg']
    sh=('×'.join(map(str,r['segs']))+' חישוק') if r['shape']=='stirrup' else ('U '+'-'.join(map(str,r['segs'])) if r['shape']=='u' else ('סיכה' if r['shape']=='tie' else ('ישר' if len(r['segs'])==1 else '-'.join(map(str,r['segs'])))))
    ws.append([r['fig'],r['el'],r['kind'],r['d'],r['n'],r['L'],None,round(r['L']/100*0.00617*r['d']**2,2),r['kg'],r['loc'],r['cert'],r['why'] if r['cert']<85 else ''])
    rr=ws.max_row; img=XImg(f"work/out/shapes/F{r['fig']}.png"); img.width,img.height=200,60
    ws.add_image(img,f'G{rr}'); ws.row_dimensions[rr].height=48
    for c in ws[rr]: c.alignment=Alignment(vertical='center',wrap_text=True)
    if r['cert']<85:
        for c in ws[ws.max_row]: c.fill=yf if r['cert']>=75 else rf
close()
T=sum(r['kg'] for r in R)
ws.append([]); ws.append(['','סה"כ הזמנה','','','','','','',round(T,1),f'{T/1000:.2f} טון'])
for c in ws[ws.max_row]: c.font=Font(bold=True,size=12)
for col,w in zip('ABCDEFGHIJKL',[8,12,8,7,7,10,30,9,10,44,8,50]): ws.column_dimensions[col].width=w
s2=wb.create_sheet('סיכום'); s2.sheet_view.rightToLeft=True
s2.append(['אלמנט','תיאור','ק"ג','טון','שורות','שורות לבדיקה'])
for c in s2[1]: c.font=Font(bold=True); c.fill=hf
for e in D['elems']:
    rr=[r for r in R if r['el']==e['code']]; kg=sum(r['kg'] for r in rr)
    s2.append([e['code'],e['name'],round(kg),round(kg/1000,2),len(rr),sum(1 for r in rr if r['cert']<85)])
s2.append(['סה"כ','',round(T),round(T/1000,2),len(R),sum(1 for r in R if r['cert']<85)])
for c in s2[s2.max_row]: c.font=Font(bold=True)
s2.append([]); s2.append(['קוטר','מטר','ק"ג','טון'])
for c in s2[s2.max_row]: c.font=Font(bold=True); c.fill=hf
for d in sorted({r['d'] for r in R}):
    rr=[r for r in R if r['d']==d]; kg=sum(r['kg'] for r in rr)
    s2.append([f'Ø{d}',round(sum(r['n']*r['L']/100 for r in rr)),round(kg),round(kg/1000,2)])
for col,w in zip('ABCDEF',[12,40,10,8,8,14]): s2.column_dimensions[col].width=w
out='work/out/order.xlsx'
wb.save(out); print(out)
w2=openpyxl.load_workbook(out); print(w2['סיכום'].max_row, w2['הזמנה'].max_row, w2['סיכום'].cell(w2['סיכום'].max_row-12,4).value)
