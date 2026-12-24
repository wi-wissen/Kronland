"""distance between the turning sails and everything that stands still"""
import numpy as np
D=np.load('out/lod0.npz') if 0 else None
from farm2 import build; from blib.geo import N
P=build().parts; piv=np.array([-.43,.405,-.32]); ax=N([.97,0,-.235])
def cyl(p): V=p.arr(0)[0]; w=np.random.default_rng(0).dirichlet([.7]*3,60); q=np.einsum('ij,tjk->tik',w,V).reshape(-1,3); q=np.r_[q,V.reshape(-1,3)]-piv; a=q@ax; return a,np.linalg.norm(q-a[:,None]*ax,axis=1)
m=[cyl(p) for p in P if p.move and p.group=='sail']; a=np.concatenate([x[0] for x in m]);r=np.concatenate([x[1] for x in m]); bins=np.linspace(a.min(),a.max(),13); print('sails along',a.min().round(3),a.max().round(3),'radius',r.max().round(3))
from collections import defaultdict; g=defaultdict(lambda:9.)
for p in P:
    if p.move: continue
    b,q=cyl(p); k=q<r.max()+.01
    if k.any(): d=np.maximum(a.min()-b[k],b[k]-a.max()).min(); g[p.group]=min(g[p.group],d)
print('clearance along the axis inside the swept disc (negative = touches):',{k:round(float(v),3) for k,v in g.items() if v<.06})
