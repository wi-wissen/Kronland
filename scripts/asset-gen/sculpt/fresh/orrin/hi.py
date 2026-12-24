"""hi.py scale [part ...]: detailed meshes of all parts (parallel), cached in cache/"""
import sys,time,os,numpy as np
from multiprocessing import Pool
import trimesh
import parts as A
from sdf import mesh
def job(a):
    i,q=a; n,f,c,lo,h,vx,r,sp,s_,s=A.P[i]; t=time.time()
    if n in A.MIRROR: h=(8 if s=='h' else 3,)+tuple(h[1:])
    V,F=mesh(f,lo,h,vx*q)
    if n in A.MIRROR:                                   # keep one side only
        cc=trimesh.Trimesh(V,F,process=False); F=F[V[F][:,:,0].max(1)<0]
    if n=='hair':                                       # no crumbs
        cc=trimesh.Trimesh(V,F,process=False); from scipy.sparse.csgraph import connected_components as CC; g=cc.edges_sparse; l=CC(g,directed=False)[1]; b=np.bincount(l[F[:,0]]); F=F[b[l[F[:,0]]]>.1*b.max()]; u_,F=np.unique(F,return_inverse=True); F=F.reshape(-1,3); V=V[u_]
    M=A.toM(V,s); m=trimesh.Trimesh(M,F,process=False); np.savez('cache/%s.npz'%n,V=M.astype(np.float32),F=F.astype(np.int32),N=np.array(m.vertex_normals,np.float32)); return n,len(F),round(time.time()-t,1)
if __name__=='__main__':
    os.makedirs('cache',exist_ok=True); q=float(sys.argv[1]); w=sys.argv[2:]; J=[(i,q) for i,p in enumerate(A.P) if not w or p[0] in w]
    with Pool(2) as p:
        for r in p.imap_unordered(job,J,1): print(*r,flush=True)
