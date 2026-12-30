# Copyright (c) 2026 Tzach Aldes (צח אלדס). All rights reserved. See LICENSE.
import pymupdf as fitz, sys, json, numpy as np
from rapidocr_onnxruntime import RapidOCR
pdf=sys.argv[1]; x0,y0,x1,y1,z=map(float,sys.argv[2:7]); out=sys.argv[7]
p=fitz.open(pdf)[0]; eng=RapidOCR()
T=450/ z*z  # tile in pts
tile=500; ov=60; res=[]
y=y0
while y<y1:
  x=x0
  while x<x1:
    clip=fitz.Rect(x,y,min(x+tile,x1),min(y+tile,y1))
    pix=p.get_pixmap(matrix=fitz.Matrix(z,z),clip=clip,colorspace=fitz.csRGB)
    img=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.h,pix.w,3)
    for rot in (0,1):
      im=np.rot90(img,1) if rot else img   # rot90 ccw: vertical text reading bottom-to-top becomes horizontal
      r,_=eng(im)
      for box,txt,conf in (r or []):
        xs=[b[0] for b in box]; ys=[b[1] for b in box]
        if rot:  # map back: rotated (u,v) -> original (w-1-v... ) for ccw: orig x = W-1-v? compute
          H,W=img.shape[:2]
          pts=[(W-1-v, u) for u,v in box]  # ccw rot: new[u,v]=old[v', ...]
          pts=[(W-1-b[1],b[0]) for b in box]
          xs=[q[0] for q in pts]; ys=[q[1] for q in pts]
        res.append([round(clip.x0+min(xs)/z,1),round(clip.y0+min(ys)/z,1),round(clip.x0+max(xs)/z,1),round(clip.y0+max(ys)/z,1),'V' if rot else 'H',txt,round(float(conf),2)])
    x+=tile-ov
  y+=tile-ov
json.dump(res,open(out,'w'),ensure_ascii=False); print(len(res))
