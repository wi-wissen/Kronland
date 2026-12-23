"""check.py: do hammer, handle, gloves, crate, sleeves cut into other parts? (nearest surface point, sign from the posed normal)"""
from clips import *
from scipy.spatial import cKDTree
import trimesh
M=asm.assemble(); J,w=weights(M); C={n:None for n in CL}; nm=np.array(asm.NAMES)[M['id']]; f=M['f']
A_={'hammer':('hammer','handle'),'gloves':('gloves','forearm'),'crate':('crate',)}; Bs={'head':('skin','beard','cuff','dome','ear','brow','hair'),'scarf':('scarf',),'torso':('torso','straps','belt'),'apron':('apron','pockets'),'legs':('pants','tcuff','boots'),'props':('anvil','block')}
for n in C:
    ps=poses(n); cloth.drape(ps,n,sub=3,it=5); clear(M,J,w,ps,rounds=2)
    res={}
    for t in range(0,len(ps)-1,max(2,len(ps)//14)):
        Y=skinned(M,J,w,ps[t]); m=trimesh.Trimesh(Y,f,process=False); N=np.array(m.vertex_normals)
        for b,bs in Bs.items():
            if b=='props' and n!='hammer': continue
            ib=np.isin(nm,bs); fb=f[ib[f].all(1)]; T=trimesh.Trimesh(Y,fb,process=False); S,fi=trimesh.sample.sample_surface(T,20000,seed=1); SN=T.face_normals[fi]; tr=cKDTree(S)
            for a,as_ in A_.items():
                if (a=='crate')!=(n=='carry') and a!='gloves': continue
                p=Y[np.isin(nm,as_)]; d,k=tr.query(p); s=((p-S[k])*SN[k]).sum(1); bad=(s<-2)&(d<45)
                if bad.any():
                    q=(int(bad.sum()),round(float(-s[bad].min()),0),t); o=res.get((a,b)); res[(a,b)]=q if o is None or q[1]>o[1] else o
    print(n,{'%s in %s'%k:v for k,v in res.items()},flush=True)
