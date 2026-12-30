# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import pymupdf as fitz, json, numpy as np, re
from rapidocr_onnxruntime import RapidOCR
p=fitz.open('work/input.pdf')[0]; eng=RapidOCR()
S={s['id']:s for s in json.load(open('work/stirrups.json'))}
for sid in 'S1 S5 S6 S10 S14 S16 S17 S22 S23 S24 S25 S26 S28 S29 S30 S31 S32 S33 S34 S36 S45 S48 S19 S51 S55 S47'.split():
  s=S[sid]; x,y=s['x'],s['y']
  if s['vert']: c=fitz.Rect(x+4,y-45,x+18,y+45)
  else: c=fitz.Rect(x-40,y+5,x+40,y+18)
  z=5
  pix=p.get_pixmap(matrix=fitz.Matrix(z,z),clip=c,colorspace=fitz.csRGB)
  img=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.h,pix.w,3)
  res=[]
  for im in ((np.rot90(img,1),) if s['vert'] else (img,)):
    r,_=eng(np.ascontiguousarray(im)); res+=[q[1] for q in (r or [])]
  print(sid,s['d'],s['s'],res)
