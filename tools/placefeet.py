#!/usr/bin/env python3
"""Place cut frames on the feet of their pose3d dummy (median x of the lowest 10 rows, same ground).
Drops specks under 30 px.
  python tools/placefeet.py dummy16.png cut.png 0,1,2,3,4,5,5,7 0 out.png
(--shirt: polo kept centred, for frames with an arm above the head; --head: head kept centred instead of the feet, no left-right drift; cut.png = cutsheet --out prefix; order = source frame per slot; 0 = first dummy slot)"""
import sys, numpy as np
from PIL import Image
def clean(a, mn=30):
    m=a[...,3]>0; seen=np.zeros_like(m); keep=np.zeros_like(m); H,W=m.shape
    for y0,x0 in zip(*np.nonzero(m)):
        if seen[y0,x0]: continue
        st=[(y0,x0)]; seen[y0,x0]=1; comp=[]
        while st:
            y,x=st.pop(); comp.append((y,x))
            for yy,xx in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if 0<=yy<H and 0<=xx<W and m[yy,xx] and not seen[yy,xx]:
                    seen[yy,xx]=1; st.append((yy,xx))
        if len(comp)>=mn:
            for y,x in comp: keep[y,x]=1
    a=a.copy(); a[~keep]=0; return a
def headx(a):          # centre of the hair: median x of the top 12 rows of the figure
    ys,xs=np.nonzero(a[...,3]); t=ys.min(); return int(np.median(xs[ys<t+12]))
def shirtx(a):         # centre of the red polo: steady even when an arm or a weapon is above the head
    r,g,b,al=[a[...,i].astype(int) for i in range(4)]
    m=(al>0)&(r>110)&(g<70)&(b<80); return int(np.median(np.nonzero(m)[1]))
def feet(a):
    ys,xs=np.nonzero(a[...,3]); b=ys.max(); sel=ys>=b-9
    return int(np.median(xs[sel])), b
dummy=np.array(Image.open(sys.argv[1]).convert("RGBA")); fw=int(sys.argv[sys.argv.index("--fw")+1]) if "--fw" in sys.argv else 112
pre=sys.argv[2]; order=[int(x) for x in sys.argv[3].split(",")]; off=int(sys.argv[4]); out=sys.argv[5]
frames=[]
for k,src in enumerate(order):
    f=clean(np.array(Image.open(f"{pre}-{src:02d}.png").convert("RGBA")))
    d=dummy[:, (off+k)*fw:(off+k+1)*fw]
    dx,db=feet(d); fx,fb=feet(f)
    if "--head" in sys.argv: dx,fx=fw//2,headx(f)      # no left-right drift: the head stays centred
    if "--shirt" in sys.argv: dx,fx=fw//2,shirtx(f)    # same, anchored on the polo (arms above the head)
    c=np.zeros((128,fw,4),np.uint8); H,W=f.shape[:2]
    for y in range(H):
        ty=y+db-fb
        if not 0<=ty<128: continue
        for x in range(W):
            tx=x+dx-fx
            if 0<=tx<fw and f[y,x,3]: c[ty,tx]=f[y,x]
    frames.append(c)
Image.fromarray(np.concatenate(frames,1)).save(out); print(out)
