import sys,json,math,numpy as np
from PIL import Image, ImageDraw
import os as _os
ROOT=_os.path.abspath(_os.path.join(_os.path.dirname(__file__),'..','..'))+'/'
HERE=_os.path.dirname(_os.path.abspath(__file__))+'/'
sys.path.insert(0,ROOT+'tools'); sys.path.insert(0,HERE)
from cands import STR, frames, skin
from applyweapon import load_views, draw_sprite
from holdcut import draw_cutter, _comps
SV=load_views(ROOT+'art/weapons/coperchio')
TV=load_views(ROOT+'art/weapons/transpallet/views')
# hand on the loop's end bar: the loop hangs under the fist, the shaft runs on to the floor
TV['bar']=(TV['v-head-up'][0],18,102); TV['bar-tilt']=(TV['v-head-up-tilt'][0],22,95)
P=120
def lid(f):
    r,g,b,a=[f[...,i].astype(int) for i in range(4)]; lum=.3*r+.59*g+.11*b
    return (a>0)&(b>r+4)&(lum>45)
def snap(f,x,y,r=4):
    sk=skin(f); ys,xs=np.nonzero(sk); m=np.hypot(xs-x,ys-y)<=r
    return (float(xs[m].mean()),float(ys[m].mean())) if m.any() else (x,y)
def fistmask(f,x,y,r=4.5):
    sk=skin(f); m=np.zeros(sk.shape,bool); ys,xs=np.nonzero(sk); k=np.hypot(xs-x,ys-y)<=r; m[ys[k],xs[k]]=True
    # include the dark outline pixels touching those fist pixels (fingers' contour)
    a=f[...,3]>0; lum=(.3*f[...,0]+.59*f[...,1]+.11*f[...,2]); dark=a&(lum<45)
    g=np.zeros_like(m); g[1:]|=m[:-1]; g[:-1]|=m[1:]; g[:,1:]|=m[:,:-1]; g[:,:-1]|=m[:,1:]
    return m|(g&dark)
def forearm(f,x,y):
    sk=skin(f)
    for c in _comps(sk):
        d=np.hypot(c[:,1]-x,c[:,0]-y)
        if d.min()<=2.5:
            far=c[(d>=6)&(d<=14)]
            if len(far)>=4: return math.degrees(math.atan2(y-far[:,0].mean(),x-far[:,1].mean()))
    return None
def floor(f): return int(np.nonzero((f[...,3]>0).any(1))[0].max())
def render(f,s):
    """s: dict w,x,y,(view,a,layer,near,masks,off,hide)"""
    H,W=f.shape[:2]; base=np.zeros((H+2*P,W+2*P,4),np.uint8); base[P:P+H,P:P+W]=f
    if not s or s.get('skip'): return base
    x,y=s['x'],s['y']
    if s.get('snap',True): x,y=snap(f,x,y)
    X,Y=x+P,y+P
    wl=np.zeros_like(base)
    if s['w']=='cutter':
        a=s['a']; d=(math.cos(math.radians(a)),math.sin(math.radians(a)))
        draw_cutter(wl,X-8*d[0],Y-8*d[1],a,13,6)
        nx,ny=-d[1],d[0]; tmp=np.zeros_like(wl); draw_cutter(tmp,X-8*d[0]+nx,Y-8*d[1]+ny,a,13,6)
        m=(tmp[...,3]>0)&(wl[...,3]==0); wl[m]=tmp[m]
        # keep the 2-px core of the first pass on top so the body stays 3 px wide with one outline
    else:
        views=SV if s['w']=='shield' else TV
        ox,oy=s.get('off',[0,0])
        draw_sprite(wl,dict(view=s['view'],angle=s['a'],x=X+ox,y=Y+oy,scale=s.get('scale',1),flipX=s.get('flipX',False)),views)
    for r in s.get('hide',[]): wl[r[1]+P:r[3]+P,r[0]+P:r[2]+P]=0
    wm=wl[...,3]>0; body=base[...,3]>0
    if s['layer']=='behind':
        show=wm&~body
        if s.get('near'):
            yy,xx=np.mgrid[:base.shape[0],:base.shape[1]]; show|=wm&(np.hypot(xx-X,yy-Y)<=s['near'])
    else: show=wm.copy()
    front=np.zeros_like(body); fp=np.zeros(f.shape[:2],bool)
    for m in s.get('masks',[]):
        if m=='skin': fp|=skin(f)
        elif m=='fist': fp|=fistmask(f,x,y)
        elif m=='lid': fp|=lid(f)
        elif m=='body': fp|=f[...,3]>0
    for x0,y0,x1,y1,w in s.get('keep',[]):   # body pixels along a segment (a weapon shaft) stay on top
        im=Image.new('L',(f.shape[1],f.shape[0])); ImageDraw.Draw(im).line([x0,y0,x1,y1],fill=1,width=w)
        fp|=(np.array(im)>0)&(f[...,3]>0)
    front[P:P+H,P:P+W]=fp
    show&=~front
    out=base.copy(); out[show]=wl[show]
    return out
def strip(frs,specs):
    outs=[render(f,s) for f,s in zip(frs,specs)]
    a=np.stack(outs); al=a[...,3].max(0)>0; ys,xs=np.nonzero(al)
    h,w=frs[0].shape[:2]
    side=max(0,P-xs.min(),xs.max()+1-(P+w)); top=max(0,P-ys.min()); bot=max(0,ys.max()+1-(P+h))
    return a[:,P-top:P+h+bot,P-side:P+w+side],(side,top,bot)
def review(a,path,K=4,specs=None):
    n,h,w=a.shape[:3]
    b=Image.new('RGBA',(w*K*n,h*K),(40,40,44,255)); d=ImageDraw.Draw(b)
    for i in range(n):
        b.alpha_composite(Image.fromarray(a[i]).resize((w*K,h*K),Image.NEAREST),(i*w*K,0))
        d.line([i*w*K,0,i*w*K,h*K],fill=(90,90,120,255)); d.text((i*w*K+4,4),str(i),fill='white')
    b.save(path)
def review2(a,path,K=3,cols=6):
    n=a.shape[0]; al=a[...,3].max(0)>0; ys,xs=np.nonzero(al)
    a=a[:,max(0,ys.min()-2):ys.max()+3,max(0,xs.min()-2):xs.max()+3]; h,w=a.shape[1:3]
    rows=(n+cols-1)//cols; cols=min(cols,n)
    b=Image.new('RGBA',(w*K*cols,h*K*rows),(40,40,44,255)); d=ImageDraw.Draw(b)
    for i in range(n):
        ox,oy=(i%cols)*w*K,(i//cols)*h*K
        b.alpha_composite(Image.fromarray(a[i]).resize((w*K,h*K),Image.NEAREST),(ox,oy))
        d.rectangle([ox,oy,ox+w*K-1,oy+h*K-1],outline=(90,90,120,255)); d.text((ox+4,oy+4),str(i),fill='white')
    b.save(path)
