"""Facce viste da dietro: il gioco non le disegna e ci si vede attraverso. Raggi in tutte le direzioni dai nodi del grafo.
python buchi.py <dir> <raggi> <parte> <parti> [x y raggio]"""
import sys, numpy as np, math, bpy
from mathutils.bvhtree import BVHTree; from mathutils import Vector
from build import LAYERS
d=np.load(sys.argv[1]+'/world.npz'); nr,pa,np_=map(int,sys.argv[2:5]); G=[float(v) for v in sys.argv[5:8]]
P,I,f=d['P'],d['IDX'],d['FLAG']; k=np.nonzero((f&1)>0)[0]; T=I[k]; V=P[T].astype(float); N=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); A=np.linalg.norm(N,axis=1); ok=A>1e-9; T,N,A=T[ok],N[ok],A[ok]; N/=A[:,None]
u,inv=np.unique(T.ravel(),return_inverse=True); B=BVHTree.FromPolygons(P[u].astype(float).tolist(),inv.reshape(-1,3).tolist(),all_triangles=True)
w=np.load(sys.argv[1]+'/nav.npz')['N']
if G: w=w[np.hypot(w[:,0]-G[0],w[:,1]-G[1])<G[2]]
w=w[pa::np_]; g=np.random.default_rng(1); a=np.arange(nr)*2.399963; Z=1-2*(np.arange(nr)+.5)/nr; r=np.sqrt(1-Z*Z); D=np.c_[r*np.cos(a),r*np.sin(a),Z]; C={}; tot=0
nomi=list(LAYERS)
for x,y,z,_ in w:
    t=g.uniform(0,6.28); R=np.array([[math.cos(t),-math.sin(t),0],[math.sin(t),math.cos(t),0],[0,0,1]]); o=Vector((float(x),float(y),float(z)+1.55))
    for v in D@R.T:
        q=Vector(v); p,n,j,l=B.ray_cast(o,q,30)
        if j is None: continue
        tot+=1
        if N[j]@v<=1e-3 or l<.02: continue
        e=max(0,l-.03); dav=False
        for _ in range(6):
            p2,n2,j2,l2=B.ray_cast(o+q*e,q,.07)
            if j2 is None or e+l2>l+.06: break
            if N[j2]@v<0: dav=True; break
            e+=l2+1e-4
        if dav: continue
        e=l+1e-3; oltre=99
        for _ in range(14):
            p2,n2,j2,l2=B.ray_cast(o+q*e,q,30)
            if j2 is None: break
            e+=l2+1e-3
            if N[j2]@v<0: oltre=e-l; break
        if oltre<.8: continue
        c=C.setdefault(int(j),[0,p,o,oltre]); c[0]+=1
L=d['LAY']; q={}
for j,(c,p,o,ol) in C.items():
    m=P[T[j]].mean(0); s=q.setdefault((round(m[0]/4),round(m[1]/4),int(L[T[j][0]])),[0,0,p,o,ol,N[j]]); s[0]+=c; s[1]+=1
print('raggi',tot,'da dietro',sum(c[0] for c in C.values()))
for key,s in sorted(q.items(),key=lambda x:-x[1][0])[:70]: print(s[0],s[1],nomi[key[2]],'punto',*[round(float(v),2) for v in s[2]],'da',*[round(float(v),1) for v in s[3]],'oltre',round(s[4],1),'n',*[round(float(v),1) for v in s[5]])
