# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import pymupdf as fitz, json, numpy as np, sys
p=fitz.open('work/input.pdf')[0]
C=json.load(open('work/callouts.json'))
Z=3.0; S=0.567  # pt per cm real at 1:50
def strip(x0,y0,x1,y1):
    pix=p.get_pixmap(matrix=fitz.Matrix(Z,Z),clip=fitz.Rect(x0,y0,x1,y1),colorspace=fitz.csGRAY)
    return (np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.h,pix.w)<90)
def runs(v):
    out=[];s=None
    for i,b in enumerate(list(v)+[False]):
        if b and s is None: s=i
        if not b and s is not None: out.append((s,i));s=None
    return out
res={}
for c in C:
    Lp=c['L']*S
    if not c['v']:
        cx=(c['x']+c['x1'])/2; ty=c['y']
        X0,X1=cx-Lp*1.1-20,cx+Lp*1.1+20; Y0,Y1=ty-25,ty+40
        A=strip(X0,Y0,X1,Y1)
    else:
        cy=(c['y']+c['y1'])/2; tx=c['x']
        X0,X1=tx-25,tx+40; Y0,Y1=cy-Lp*1.1-20,cy+Lp*1.1+20
        A=strip(X0,Y0,X1,Y1).T   # now rows = x, cols = y
    # find candidate bar row: longest run per row
    best=None
    for r in range(A.shape[0]):
        for a,b in runs(A[r]):
            ln=(b-a)/Z
            if best is None or ln>best[0]: best=(ln,r,a,b)
    ln,r,a,b=best
    # thickness: rows around r with run covering mid
    mid=(a+b)//2
    # hooks: at each end column, vertical dark extent beyond the bar rows
    def ext(col):
        col=max(0,min(A.shape[1]-1,col))
        up=0
        for k in range(r,-1,-1):
            if A[k,max(0,col-2):col+3].any(): up=r-k
            else: break
        dn=0
        for k in range(r,A.shape[0]):
            if A[k,max(0,col-2):col+3].any(): dn=k-r
            else: break
        return max(up,dn)/Z/S
    h1=ext(a+2); h2=ext(b-3)
    res[c['id']]=dict(len_cm=round(ln/S),L=c['L'],h1=round(h1),h2=round(h2))
json.dump(res,open('work/hooks_auto.json','w'))
for k,v in res.items(): print(k,v)
