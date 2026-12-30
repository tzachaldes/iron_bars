# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
from PIL import Image, ImageDraw, ImageFont
import math
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
FB=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15)
def _canvas(w=300,h=90): 
    im=Image.new('RGB',(w,h),'white'); return im,ImageDraw.Draw(im)
def _txt(d,xy,s,anchor='mm'): d.text(xy,str(s),fill='black',font=F,anchor=anchor)
def leg_px(v,main): return max(14,min(42,int(v/main*220)))
def bar(segs,path):
    """segs: list of lengths; polyline, every turn 90deg same rotation (U / L / J shapes). Longest seg drawn horizontal."""
    im,d=_canvas()
    if len(segs)==1:
        d.line([(30,45),(270,45)],fill='black',width=4); _txt(d,(150,30),segs[0])
    else:
        i=max(range(len(segs)),key=lambda k:segs[k]); main=segs[i]
        x0,x1,y=40,260,58
        d.line([(x0,y),(x1,y)],fill='black',width=4); _txt(d,(150,y+15),main)
        # segments before main attach at left end going up, after main attach at right end going up
        pts_left=segs[:i][::-1]; pts_right=segs[i+1:]
        for side,lst in ((x0,pts_left),(x1,pts_right)):
            cx,cy=side,y; dirn=(0,-1); sgn=-1 if side==x0 else 1
            for k,v in enumerate(lst):
                L=leg_px(v,main) if dirn[1] else min(80,leg_px(v,main)*2)
                nx,ny=cx+dirn[0]*L,cy+dirn[1]*L
                d.line([(cx,cy),(nx,ny)],fill='black',width=4)
                if dirn[1]: _txt(d,(cx+sgn*16,(cy+ny)/2),v)
                else: _txt(d,((cx+nx)/2,ny-11),v)
                cx,cy=nx,ny
                dirn=(-sgn,0) if dirn[1] else (0,1)   # turn inward
    im.save(path); return path
def crank(path,a,b,c,ang=60):
    """bent bar a-b-c-b-a with crank angle (100-120-94-120-100)"""
    im,d=_canvas(); y0,y1=30,70; dx=int(30/math.tan(math.radians(ang)))+10
    p=[(20,y0),(95,y0),(95+dx,y1),(205-dx,y1),(205,y0),(280,y0)]
    d.line(p,fill='black',width=4,joint='curve')
    _txt(d,(57,y0-12),a); _txt(d,(95,52),b,'rm'); _txt(d,(150,y1+12),c); _txt(d,(205,52),b,'lm'); _txt(d,(243,y0-12),a)
    _txt(d,(150,22),f'{ang}°')
    im.save(path); return path
def stirrup(path,w,h,L,closed=True):
    im,d=_canvas(); ar=w/h if h else 1
    H=58; W=max(14,min(220,int(H*ar)))
    x0=150-W//2; y0=8
    d.rectangle([x0,y0,x0+W,y0+H],outline='black',width=4)
    d.line([(x0+2,y0+2),(x0+16,y0+14)],fill='black',width=3); d.line([(x0+8,y0+1),(x0+20,y0+11)],fill='black',width=3)
    _txt(d,(x0-6,y0+H/2),h,'rm'); _txt(d,(x0+W/2,y0+H+10),w)
    _txt(d,(296,45),f'L={L}','rm') if W<150 else None
    im.save(path); return path
