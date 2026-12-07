import sys,math,numpy as np
import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(__file__),'..','..'))+'/'
HERE=_os.path.dirname(_os.path.abspath(__file__))+'/'
sys.path.insert(0,ROOT+'tools')
from holdcut import _comps
from PIL import Image, ImageDraw
B=ROOT+'art/sprites/player/frames/src/bare/'
STR={'light-a':(B+'moveset-light-a.png',8),'light-b':(B+'moveset-light-b.png',8),'light-front-a':(B+'moveset-light-front-a.png',8),'light-front-b':(B+'moveset-light-front-b.png',8),'light-back-a':(B+'moveset-light-back-a.png',8),'light-back-b':(B+'moveset-light-back-b.png',8),
'shield':(B+'moveset-shield.png',12),'shield-front-a':(B+'moveset-shield-front-a.png',6),'shield-front-b':(B+'moveset-shield-front-b.png',6),'shield-back-a':(B+'moveset-shield-back-a.png',6),'shield-back-b':(B+'moveset-shield-back-b.png',6)}
def frames(k):
    p,n=STR[k]; a=np.array(Image.open(p).convert('RGBA')); w=a.shape[1]//n; return [a[:,i*w:(i+1)*w] for i in range(n)]
def skin(f):
    r,g,b,a=[f[...,i].astype(int) for i in range(4)]; lum=.3*r+.59*g+.11*b
    return (a>0)&(lum>=55)&(r>b+12)&(r<235)&~((r>110)&(g<70))
def blobs(f):
    out=[]
    for c in _comps(skin(f)):
        if len(c)<6: continue
        out.append(c)
    return out
if __name__=='__main__':
    S=sys.argv[1]
    for k in STR:
        fr=frames(k); h,w=fr[0].shape[:2]; K=4
        sheet=Image.new('RGBA',(w*K*len(fr),h*K),(40,40,44,255))
        for i,f in enumerate(fr):
            im=Image.fromarray(f).resize((w*K,h*K),Image.NEAREST); sheet.alpha_composite(im,(i*w*K,0))
            d=ImageDraw.Draw(sheet)
            for j,c in enumerate(sorted(blobs(f),key=len,reverse=True)[:5]):
                ys,xs=c[:,0],c[:,1]
                d.rectangle([i*w*K+xs.min()*K,ys.min()*K,i*w*K+(xs.max()+1)*K,(ys.max()+1)*K],outline=(0,255,0,255))
                d.text((i*w*K+xs.min()*K,ys.min()*K-10),str(j),fill=(255,255,0,255))
            for gy in range(0,h,10): d.line([i*w*K,gy*K,i*w*K+6,gy*K],fill=(200,200,200,255))
            d.text((i*w*K+4,4),str(i),fill=(255,255,255,255))
        sheet.save(f'{S}/atk/c-{k}.png')
