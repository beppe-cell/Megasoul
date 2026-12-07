import sys,json,math,numpy as np
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from eng import *
D=HERE
H=json.load(open(HERE+'hands.json'))
OV=json.load(open(D+'over.json')) if __import__('os').path.exists(D+'over.json') else {}
def vof(k): return 'front' if 'front' in k else 'back' if 'back' in k else 'side'
MIRROR={('light-front-b',7),('shield-back-b',1)}   # back-b 1: lid in the right hand   # Gemini put the cutter in the left hand: mirror the bare frame so weapon=right, lid=left
def spec(k,i,f,w):
    h=H[k][i]; v=vof(k)
    if (k,i) in MIRROR and h is not None: h=[f.shape[1]-1-h[0]]+list(h[1:])
    if w=='shield':
        if h is None:
            ys,xs=np.nonzero(f[...,3]>0); return dict(w='shield',view='back',a=17,x=int(np.median(xs))+11,y=91,layer='behind',snap=False)
        if v=='side':
            x,y=snap(f,h[0],h[1]); fa=forearm(f,x,y); fa=0 if fa is None else max(-40,min(40,fa))
            m=fistmask(f,x,y)&skin(f); lum=float((.3*f[...,0]+.59*f[...,1]+.11*f[...,2])[m].mean())
            if True:   # one hand, one side: like walk-right the lid hand is the far one; far arm (Gemini shades it darker): lid behind the body, inner face, as in walk-right
                return dict(w='shield',view='back',a=17,x=h[0],y=h[1],layer='behind')
            return dict(w='shield',view='tq-right',a=round(fa),x=h[0],y=h[1],off=[round(5*math.cos(math.radians(fa))),round(5*math.sin(math.radians(fa)))],layer='front')
        if v=='front': return dict(w='shield',view='front',a=0,x=h[0],y=h[1],off=[0,2],layer='front')
        return dict(w='shield',view='back',a=0,x=h[0],y=h[1],layer='behind')
    hid=len(h)>2 and h[2]=='h'
    if w=='cutter':
        if hid: return None
        x,y=snap(f,h[0],h[1]); fa=forearm(f,x,y)
        if fa is None: a=90
        else:
            c=[fa-70,fa+70]; a=max(c,key=lambda t:math.sin(math.radians(t)))
        if v=='back': return dict(w='cutter',a=-60,x=h[0],y=h[1],layer='behind',masks=['fist','lid'])
        return dict(w='cutter',a=round(a),x=h[0],y=h[1],layer='front',masks=['fist','lid'])
    # transpallet: same grips the user placed for idle/walk (dbp grips): front v-head-up 179 deg x0.75 in front,
    # side v-head-up x1 shaft forward to the floor in front, back v-head-up-tilt 180 deg x0.75 behind the body
    x,y=snap(f,h[0],h[1]); m=['fist','lid']
    if v=='front': return dict(w='tp',view='bar',a=179,scale=.75,x=h[0],y=h[1],layer='behind' if hid else 'front',masks=m)
    if v=='back' and hid:   # hand in front of the body: grip at the right flank, only the shaft and head show
        r=np.nonzero(f[h[1],:,3]>0)[0]; x0=int(r.max())-3 if len(r) else h[0]
        return dict(w='tp',view='bar-tilt',a=180,scale=.75,x=x0,y=h[1]+6,snap=False,layer='behind',masks=m)
    if v=='back': return dict(w='tp',view='bar-tilt',a=180,scale=.75,x=h[0],y=h[1],layer='behind',near=0 if hid else 5,masks=m)
    L=102; dy=floor(f)-3-y
    a=180 if dy>=L else math.degrees(math.acos(-dy/L))
    return dict(w='tp',view='bar',a=round(a),scale=1,x=h[0],y=h[1],layer='behind' if hid else 'front',masks=['fist'])   # near hand: in front of the lid
def build(k,w):
    frs=frames(k); frs=[fr[:,::-1].copy() if (k,i) in MIRROR else fr for i,fr in enumerate(frs)]
    sp=[spec(k,i,f,w) for i,f in enumerate(frs)]
    for i,o in OV.get(f'{k}|{w}',{}).items():
        i=int(i); sp[i]=None if o is None else dict(sp[i] or {},**o)
    a,pad=strip(frs,sp); return a,pad,sp
if __name__=='__main__':
    # review sheets go to argv[1] (a scratch dir); then optional strip/name filters
    D=sys.argv[1].rstrip('/')+'/'; todo=sys.argv[2:]
    for k in STR:
        ws=['shield'] if k.startswith('light') else ['cutter','tp']
        for w in ws:
            name=f'{k}|{w}'
            if todo and name not in todo and k not in todo: continue
            a,pad,sp=build(k,w); json.dump(sp,open(D+f'spec-{k}-{w}.json','w'))
            review2(a,D+f'v-{k}-{w}.png',cols=6 if len(a)>8 else 8 if a.shape[2]<120 else 4)
            print(name,a.shape,pad)
