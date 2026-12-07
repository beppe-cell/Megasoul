import numpy as np, sys
"""Merge a right-hand weapon strip and the left-hand shield strip on the same bare body: each layer = pixels that differ from the bare frame; on overlap the layer drawn over the body wins (weapon by default). Writes {anim}16-{view}-{weapon}-shield.png. Run inside art/sprites/player/frames/src/armed with the shield editor scratch dir (bare strips) as argument."""
from PIL import Image
S=sys.argv[1]
def L(p): return np.array(Image.open(p).convert('RGBA'))
def split(a,n): w=a.shape[1]//n; return [a[:,i*w:(i+1)*w] for i in range(n)]
def pad(f,W,H,top=8):
    o=np.zeros((H,W,4),np.uint8); x=(W-f.shape[1])//2; o[top:top+f.shape[0],x:x+f.shape[1]]=f; return o
stats=[]
for an in ['walk','run','idle']:
  for v in ['front','back','right','left']:
    src='right' if v=='left' else v
    bare=split(L(f'{S}/shieldeditor/strips/{an}-{src}.png'),16)
    if v=='left': bare=[b[:,::-1] for b in bare]
    sh=split(L(f'{an}16-{v}-shield.png'),16)
    for w in ['cutter','transpallet']:
      wp=split(L(f'{an}16-{v}-{w}.png'),16); out=[]
      for i in range(16):
        B,Sf,Wf=bare[i],sh[i],wp[i]
        if Wf.shape!=B.shape:
          H,W=Wf.shape[:2]; B=pad(B,W,H); Sf=pad(Sf,W,H)
        dW=(Wf!=B).any(2); dS=(Sf!=B).any(2); body=B[...,3]>0
        wFront=(dW&body).any(); sFront=(dS&body).any()
        c=B.copy()
        ov=dW&dS
        shieldWins= sFront and not wFront
        if shieldWins: c[dW]=Wf[dW]; c[dS]=Sf[dS]
        else: c[dS]=Sf[dS]; c[dW]=Wf[dW]
        out.append(c); stats.append((an,v,w,i,int(dW.sum()),int(dS.sum()),int(ov.sum()),'S' if shieldWins else 'W'))
      Image.fromarray(np.concatenate(out,1)).save(f'{an}16-{v}-{w}-shield.png')
for s in stats:
  if s[6]: print(s)
print('max dW',max(s[4] for s in stats),'max dS',max(s[5] for s in stats))
