"""skinwrap.py: one closed outer surface around several shells (beard, face, hat ... become one skin for the far version)"""
import numpy as np, numba as nb
@nb.njit(cache=True,parallel=False,fastmath=True)
def _wind(P,V,F):
    o=np.zeros(len(P))
    for i in range(len(P)):
        s=0.;px,py,pz=P[i]
        for t in range(len(F)):
            ax=V[F[t,0],0]-px;ay=V[F[t,0],1]-py;az=V[F[t,0],2]-pz;bx=V[F[t,1],0]-px;by=V[F[t,1],1]-py;bz=V[F[t,1],2]-pz;cx=V[F[t,2],0]-px;cy=V[F[t,2],1]-py;cz=V[F[t,2],2]-pz
            la=np.sqrt(ax*ax+ay*ay+az*az);lb=np.sqrt(bx*bx+by*by+bz*bz);lc=np.sqrt(cx*cx+cy*cy+cz*cz)
            d=ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx); e=la*lb*lc+(ax*bx+ay*by+az*bz)*lc+(bx*cx+by*cy+bz*cz)*la+(ax*cx+ay*cy+az*cz)*lb
            s+=np.arctan2(d,e)
        o[i]=s/(2*np.pi)
    return o
def sample(V,F,step):
    """points on the triangles with triangle and weights"""
    a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2; n=np.minimum(np.ceil(a/step**2*2).astype(int)+1,400); t=np.repeat(np.arange(len(F)),n); r=np.random.default_rng(1).random((len(t),2)); k=r.sum(1)>1; r[k]=1-r[k]; b=np.c_[1-r.sum(1),r]; return np.einsum('nk,nkj->nj',b,V[F[t]]),t,b
def wrap(V,F,h,seen,grow=0.,smooth=.8,most=4500,sheet=False):
    """V heights, F triangles of the shells, seen mask per triangle, h voxel -> vertices, triangles, source triangle, weights, distance to the nearest seen place
    sheet: cloth without thickness becomes a thin closed body, grow = half its thickness"""
    from scipy.spatial import cKDTree
    from scipy.ndimage import label,gaussian_filter
    from skimage.measure import marching_cubes
    S,st,sb=sample(V,F,h*.5); lo=S.min(0)-4*h; n=np.ceil((S.max(0)+4*h-lo)/h).astype(int)+1; g=np.stack(np.meshgrid(*[np.arange(k) for k in n],indexing='ij'),-1).reshape(-1,3); X=lo+g*h; tr=cKDTree(S); d=tr.query(X,distance_upper_bound=2.6*h,workers=2)[0]; near=np.isfinite(d); w=np.zeros(len(X)); w[near]=0 if sheet else _wind(X[near],V,F); s=np.where(near,d,3*h); ins=np.zeros(len(X),bool); ins[near]=w[near]>.5
    free,_=label((~near).reshape(n)); out=free[0,0,0]; core=(~near)&(free.ravel()!=out); ins|=core&(not sheet); f=np.where(ins,-s,s).reshape(n)-grow
    f=gaussian_filter(f,smooth); v,t,_,_=marching_cubes(f,0.); v=lo+v*h; t=t[:,::-1] if np.einsum('ij,ij->',np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),v[t].mean(1)-v.mean(0))<0 else t
    if len(t)>most: import fast_simplification as fs; v,t=fs.simplify(v.astype('f4'),t.astype('i4'),target_count=most,agg=3); v=v.astype(float);t=t.astype(int)      # quick first pass, the pose-aware one follows
    ds=cKDTree(S[seen[st]]).query(v)[0]; ds=np.maximum(ds-grow,0); dd,j=tr.query(v,k=1); return v,t,st[j],sb[j],ds
def refit(P,F,H,Nh,ah,rounds=4,keep=.15):
    """corners of a coarse mesh lie on the round surface, so its flat triangles cut the curves and the figure gets thinner: move the
    corners outwards until the triangles run through the fine surface H (normals Nh, area ah). Heights."""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix,vstack,identity
    from scipy.sparse.linalg import lsqr
    P0=P;P=P.copy(); w=np.sqrt(ah/ah.mean())
    for _ in range(rounds):
        S,t,b=sample(P,F,.004); n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12; d,j=cKDTree(S).query(H); ok=((n[t[j]]*Nh).sum(1)>.35)&(d<.03); r=(H-S[j])[ok]*w[ok,None]; k=np.flatnonzero(ok); i=np.repeat(np.arange(len(k)),3); A=coo_matrix(((b[j[k]]*w[k,None]).ravel(),(i,F[t[j[k]]].ravel())),shape=(len(k),len(P))); L=vstack([A,identity(len(P))*keep*np.sqrt(len(k)/len(P))]).tocsr(); P+=.8*np.stack([lsqr(L,np.r_[r[:,c],np.zeros(len(P))],iter_lim=60)[0] for c in range(3)],1); m=P-P0; l=np.linalg.norm(m,axis=1,keepdims=True); P=P0+m*np.minimum(1,.013/np.maximum(l,1e-9))
    return P
