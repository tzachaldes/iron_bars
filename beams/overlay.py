# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import pymupdf as fitz, json, sys
from PIL import Image, ImageDraw, ImageFont
p=fitz.open('work/input.pdf')[0]
C=json.load(open('work/callouts.json')); S=json.load(open('work/stirrups.json'))
x0,y0,x1,y1,z=map(float,sys.argv[1:6]); out=sys.argv[6]
pix=p.get_pixmap(matrix=fitz.Matrix(z,z),clip=fitz.Rect(x0,y0,x1,y1),colorspace=fitz.csRGB)
im=Image.frombytes('RGB',(pix.w,pix.h),pix.samples)
im=Image.eval(im,lambda v:200+v//5*1 if False else v)  # keep
im=Image.blend(im,Image.new('RGB',im.size,'white'),0.35)
d=ImageDraw.Draw(im); F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(14*z/1.0) if z<1.2 else 16)
T=lambda x,y:((x-x0)*z,(y-y0)*z)
for c in C:
  if x0<=c['x']<=x1 and y0<=c['y']<=y1:
    d.text(T(c['x']-4,c['y']-14),'C%d'%c['id'],fill=(220,0,0),font=F)
for s in S:
  if x0<=s['x']<=x1 and y0<=s['y']<=y1:
    d.text(T(s['x']-10,s['y']+8),s['id'],fill=(0,0,230),font=F)
im.save(out); print(im.size)
