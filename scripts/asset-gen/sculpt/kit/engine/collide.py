"""body of the figure as distance grids, one per bone, computed from its own shapes. Points in world px (y up)."""
import numpy as np, numba as nb
from scipy.ndimage import distance_transform_edt,binary_fill_holes,gaussian_filter
from .figure import GROUND
H=7.
@nb.njit(cache=True,fastmath=True)
def tri(g,o,h,q):
    """trilinear distance in one grid, far away: distance to its box added"""
    a=(q[0]-o[0])/h;b=(q[1]-o[1])/h;c=(q[2]-o[2])/h; ex=0.
    n0,n1,n2=g.shape; m0=n0-1.001;m1=n1-1.001;m2=n2-1.001
    if a<0: ex+=a*a;a=0.
    elif a>m0: ex+=(a-m0)**2;a=m0
    if b<0: ex+=b*b;b=0.
    elif b>m1: ex+=(b-m1)**2;b=m1
    if c<0: ex+=c*c;c=0.
    elif c>m2: ex+=(c-m2)**2;c=m2
    if ex*h*h>3600.: return np.sqrt(ex)*h                                       # far away: the box is exact enough
    i=int(a);j=int(b);k=int(c);u=a-i;v=b-j;w=c-k
    d=((g[i,j,k]*(1-u)+g[i+1,j,k]*u)*(1-v)+(g[i,j+1,k]*(1-u)+g[i+1,j+1,k]*u)*v)*(1-w)+((g[i,j,k+1]*(1-u)+g[i+1,j,k+1]*u)*(1-v)+(g[i,j+1,k+1]*(1-u)+g[i+1,j+1,k+1]*u)*v)*w
    return d+np.sqrt(ex)*h if ex>0 else d
@nb.njit(cache=True,parallel=True,fastmath=True)
def many(X,gs,os,Rs,Ps,Bs,h):
    """least distance of the points X to the posed grids and the number of the grid"""
    n=len(X); D=np.empty(n); I=np.empty(n,np.int64)
    for i in nb.prange(n):
        best=1e9;bi=-1
        for b in range(len(gs)):
            q=(X[i]-Ps[b])@Rs[b]+Bs[b]; d=tri(gs[b],os[b],h,q)
            if d<best: best=d;bi=b
        D[i]=best;I[i]=bi
    return D,I
class Body:
    BONES=('head','neck','chest','spine','hips','upperarm_R','upperarm_L','forearm_R','forearm_L','hand_R','hand_L','thigh_R','thigh_L','shin_R','shin_L','foot_R','foot_L')
    def __init__(s,rig,cache=None):
        s.r=rig; s.g={}; s.o={}; F=rig.F; M=rig.M; P=M['p']/rig_K(); import os
        if cache and os.path.exists(cache):
            z=np.load(cache); s.g={k[2:]:z[k] for k in z.files if k[:2]=='g_'}; s.o={k[2:]:z[k] for k in z.files if k[:2]=='o_'}; return
        from .rig import SIDES
        for b in s.BONES:
            i=rig.ix[b]; k=[b]; q=-1 if b.endswith('_R') else 1 if b.endswith('_L') else 0
            if b.startswith('hand'): k+=[n+b[-1] for n in('fingers_','fingertips_','thumb_','thumbtip_') if n+b[-1] in rig.ix]
            if b.startswith('foot'): k+=['toe'+b[4:]]
            if b.startswith('upperarm'): pass
            if b=='chest': k+=['clavicle_R','clavicle_L']
            w=rig.W[:,[rig.ix[n] for n in k]].sum(1); own=[j for j,p in enumerate(F.parts) if p.group not in('prop',) and not(isinstance(p.bind,str) and p.bind.startswith('tool')) and p.solid and (not p.loose or (b=='chest' and '+' not in str(p.bind)))]; m=(w>.42)&np.isin(M['id'],own)
            if m.sum()<6: continue
            Q=P[m]; lo,hi=Q.min(0),Q.max(0); o=lo-6*H; n=np.ceil((hi-lo)/H).astype(int)+13; g=[o[c]+np.arange(n[c])*H for c in range(3)]; X=np.stack(np.meshgrid(*g,indexing='ij'),-1).reshape(-1,3); inb=((X>lo-1)&(X<hi+1)).all(1)
            if q: inb&=X[:,0]*q>-2
            occ=np.zeros(len(X),bool); Y=X[inb]; d=np.full(len(Y),1e3)
            for j in sorted(set(M['id'][m])): d=np.minimum(d,F.parts[j].f(Y[:,0],GROUND-Y[:,1],Y[:,2]))
            occ[inb]=d<0; occ=occ.reshape(n)
            for y in range(n[1]): occ[:,y]=binary_fill_holes(occ[:,y])
            if b.startswith(('upperarm','forearm')):
                for x in range(n[0]): occ[x]=binary_fill_holes(occ[x])
            if not occ.any(): continue
            e=(distance_transform_edt(~occ)-distance_transform_edt(occ))*H; e=np.where(e>0,e-H/2,e+H/2); s.g[b]=gaussian_filter(e,.7).astype(np.float64); s.o[b]=o
        if cache: np.savez_compressed(cache,**{'g_'+k:v for k,v in s.g.items()},**{'o_'+k:v for k,v in s.o.items()})
    def pack(s,p,bones):
        B=[b for b in bones if b in s.g]; r=s.r; return nb.typed.List([s.g[b] for b in B]),nb.typed.List([np.asarray(s.o[b],float) for b in B]),np.array([np.ascontiguousarray(p.R[r.ix[b]]) for b in B]),np.array([p.P[r.ix[b]] for b in B]),np.array([r.BP[r.ix[b]] for b in B])
    def dist(s,p,X,bones): return many(np.ascontiguousarray(X,float),*s.pack(p,bones),H)[0]
def rig_K():
    from .figure import UNIT
    return UNIT
