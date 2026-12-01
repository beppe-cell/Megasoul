#!/usr/bin/env python3
"""Walk keys: step B = step A with the near/far leg colours swapped (shoes kept). Paths are the
scratchpad of the session that made art/sprites/player/frames/src/bare/walk-keys8-right.png;
run as a reference, adapt S and the cut frames."""
import numpy as np
from PIL import Image, ImageDraw
S='/tmp/claude-0/-home-user-Megasoul/ec26d45c-f163-5e2b-9773-443ac12f8f71/scratchpad'
NEAR=[(0x56,0x60,0x7A),(0x4A,0x54,0x68),(0x3C,0x44,0x56),(0x2E,0x34,0x44)]
FARS={(37,38,45),(31,35,44),(24,22,28),(21,19,26),(0x14,0x12,0x18),(27,25,30),(26,24,29),(32,34,43),(28,29,36)}
FARTONE=[(28,29,36),(26,24,29),(24,22,28),(21,19,26)]   # near -> these (darker family), light -> dark
def lum(c): return c[0]*.3+c[1]*.59+c[2]*.11
def swap(a):
  out=a.copy(); op=a[...,3]>0
  r,g,b=[a[...,k].astype(int) for k in range(3)]
  shirt=op&(r>90)&(r-g>50); waist=np.nonzero(shirt.any(1))[0].max()
  colbot={x: np.nonzero(op[:,x])[0].max() for x in range(op.shape[1]) if op[:,x].any()}
  for y,x in zip(*np.nonzero(op)):
    if y<waist-2: continue
    if y>colbot[x]-7: continue          # shoes stay shoes
    c=(int(r[y,x]),int(g[y,x]),int(b[y,x]))
    if c in NEAR: out[y,x,:3]=FARTONE[NEAR.index(c)]
    elif c in FARS:
      L=lum(c); out[y,x,:3]=NEAR[1 if L>33 else 2 if L>24 else 3]
  return out
F=[np.array(Image.open(f'{S}/cut/k-{i:02d}.png').convert('RGBA')) for i in range(4)]
keys=F+[swap(f) for f in F]
def torso(a):
  op=a[...,3]>0; r,g=a[...,0].astype(int),a[...,1].astype(int); s=op&(r>90)&(r-g>50)
  ys=np.nonzero(s.any(1))[0]; s[:ys.max()-12]=False; return np.nonzero(s)[1].mean()
FW=96; out=[]
for a in keys:
  op=a[...,3]>0; ys=np.nonzero(op.any(1))[0]; dx=int(round(FW/2-torso(a))); dy=127-ys.max()
  o=np.zeros_like(a); yy,xx=np.nonzero(op); ny,nx=yy+dy,xx+dx; ok=(nx>=0)&(nx<FW)&(ny>=0)&(ny<128); o[ny[ok],nx[ok]]=a[yy[ok],xx[ok]]; out.append(o)
strip=np.concatenate(out,1); Image.fromarray(strip).save(f'{S}/walk-keys8.png')
im=Image.new('RGBA',(FW*8,128),(255,0,255,255)); im.alpha_composite(Image.fromarray(strip)); d=ImageDraw.Draw(im)
for i in range(8): d.text((FW*i+2,2),str(i+1),fill=(255,255,255))
im.resize((im.width*2,256),Image.NEAREST).save(f'{S}/c/keys8.png')
fr=[]
for o in out:
  bg=Image.new('RGBA',(FW,128),(60,62,70,255)); bg.alpha_composite(Image.fromarray(o)); fr.append(bg.resize((FW*3,384),Image.NEAREST).convert('P'))
fr[0].save('/home/user/Megasoul/art/preview-player-walk-keys8.gif',save_all=True,append_images=fr[1:],duration=130,loop=0)
