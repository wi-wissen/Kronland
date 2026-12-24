"""stage hi: detailed meshes of all parts -> <work>/hi/<part>.npz (metres)"""
import os,time,numpy as np
from multiprocessing import get_context
import trimesh
from .figure import toM,PROCS
from .sdf import mesh
_F=None
def build(p,q,cull=True):
    lo,hi=p.box(); hi=list(hi)
    if p.mirror: hi[0]=3
    V,F=mesh(p.f,lo,hi,p.vox*q)
    if p.mirror: F=F[V[F][:,:,0].max(1)<0]; u,i=np.unique(F,return_inverse=True); V=V[u]; F=i.reshape(-1,3)
    return V,F
def job(a):
    i,q,w=a; p=_F.parts[i]; t=time.time(); V,F=build(p,q); M=toM(V); m=trimesh.Trimesh(M,F,process=False)
    k=m.face_normals; vn=np.zeros_like(M); ar=m.area_faces[:,None]*k
    for j in range(3): np.add.at(vn,F[:,j],ar)
    vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-20
    np.savez(f'{w}/hi/{p.name}.npz',V=M.astype(np.float32),F=F.astype(np.int32),N=vn.astype(np.float32)); return p.name,len(F),round(time.time()-t,1)
def run(F,w,q=1.4,names=()):
    global _F; _F=F; os.makedirs(w+'/hi',exist_ok=True); J=[(i,q,w) for i,p in enumerate(F.parts) if not names or p.name in names]; t=time.time()
    with get_context('fork').Pool(PROCS) as pool:
        for r in pool.imap_unordered(job,J,1): print('  hi',*r,flush=True)
    print('hi done',round(time.time()-t,1),'s')
