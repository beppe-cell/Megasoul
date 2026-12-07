"""Attack/defence movesets with weapon + shield: fills the free hand of each moveset frame (hands.json, picked by eye) with the other item, same views/angles as the walk/idle grips. Light (cutter) sheets get the lid in the left hand; shield sheets get the cutter or the pallet-jack handle in the right hand. Writes art/sprites/player/frames/src/armed/moveset-*-{cutter,transpallet}-shield.png and moveset-combo.json.
  python tools/movesetcombo/build.py"""
import sys,json,math,numpy as np
from PIL import Image
import os; S=None; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,'/home/user/Megasoul/tools')
from cands import STR, frames, skin
from applyweapon import load_views, draw_sprite
from holdcut import draw_cutter
H=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/hands.json'))
SV=load_views('/home/user/Megasoul/art/weapons/coperchio'); TV=load_views('/home/user/Megasoul/art/weapons/transpallet/views')
OUT='/home/user/Megasoul/art/sprites/player/frames/src/armed/'
P=110
def fist(f,x,y,r=3.5):
    sk=skin(f); ys,xs=np.nonzero(sk); m=np.hypot(xs-x,ys-y)<=r
    return list(zip(xs[m],ys[m]))
def view_of(k): return 'front' if 'front' in k else 'back' if 'back' in k else 'side'
def place(k,i,h,weapon):
    v=view_of(k); x,y=h[0],h[1]; hidden=len(h)>2
    if weapon=='shield':
        if v=='side':
            return dict(view='tq-right',angle=0,x=x+4,y=y,behind=False)
        if v=='front':
            return dict(view='front',angle=0,x=x+2,y=y+3,behind=False,nocover=True)
        return dict(view='back',angle=0,x=x-2,y=y+4,behind=True)
    beh = hidden
    if weapon=='cutter':
        if len(h)>2 and h[2]=='h': return None
        ang={'side':-60,'front':-120,'back':-60}[v]
        return dict(cutter=True,angle=ang,x=x,y=y,behind=beh)
    vw,ang={'side':('d-head-upright',30),'front':('v-head-up',179),'back':('v-head-up-tilt',180)}[v]
    return dict(view=vw,angle=ang,x=x,y=y,behind=True)
def draw(c,g,views):
    if g.get('cutter'):
        a=math.radians(g['angle']); x0=g['x']-2.5*math.cos(a); y0=g['y']-2.5*math.sin(a)
        draw_cutter(c,x0,y0,g['angle'],5,5)
    else: draw_sprite(c,dict(g,scale=1),views)
def build(k,weapon,body_frames=None):
    fr=body_frames or frames(k); res=[]; grips=[]
    for i,f in enumerate(fr):
        h=H[k][i]; base=np.zeros((f.shape[0]+2*P,f.shape[1]+2*P,4),np.uint8); base[P:-P,P:-P]=f
        if h is None:
            if weapon=='shield' and view_of(k)=='side':
                ys,xs=np.nonzero(f[...,3]>0); cx=int(np.median(xs)); h=[cx+11,91,'h']
            else: res.append(base); grips.append(None); continue
        g=place(k,i,h,weapon)
        if g is None: res.append(base); grips.append(None); continue
        if h is not None and len(h)>2 and weapon=='shield': g=dict(view='back',angle=17,x=h[0],y=h[1],behind=True)
        views=SV if weapon=='shield' else TV
        G=dict(g,x=g['x']+P,y=g['y']+P)
        if g['behind']:
            c=np.zeros_like(base); draw(c,G,views); body=base[...,3]>0; c[body]=base[body]
        else:
            c=base.copy(); draw(c,G,views)
            if not g.get('nocover'):
                for x,y in fist(f,h[0],h[1]): c[y+P,x+P]=base[y+P,x+P]
        res.append(c); grips.append(g)
    return res,grips
def save(k,name,res):
    a=np.stack(res); al=a[...,3].max(0)>0; ys,xs=np.nonzero(al)
    h,w=a.shape[1]-2*P,a.shape[2]-2*P
    side=max(0,P-xs.min(),xs.max()+1-(P+w)); top=max(0,P-ys.min()); bot=max(0,ys.max()+1-(P+h))
    a=a[:,P-top:P+h+bot,P-side:P+w+side]
    Image.fromarray(np.concatenate(list(a),1)).save(OUT+name)
    return a.shape[1:3],(side,top,bot)
meta={}
for k in STR:
    if k.startswith('light'):
        r,g=build(k,'shield'); meta[f'moveset-{k}-cutter-shield']=dict(zip(['size','pad'],save(k,f'moveset-{k}-cutter-shield.png',r)),grips=g)
    else:
        for w in ['cutter','transpallet']:
            r,g=build(k,w); meta[f'moveset-{k}-{w}-shield']=dict(zip(['size','pad'],save(k,f'moveset-{k}-{w}-shield.png',r)),grips=g)
json.dump(meta,open(OUT+'moveset-combo.json','w'),indent=1,default=int)
for m,v in meta.items(): print(m,v['size'],v['pad'])
