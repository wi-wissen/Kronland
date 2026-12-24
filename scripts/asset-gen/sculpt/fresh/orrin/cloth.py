"""cloth.py: coat tails (two halves, sewn together at the back down to the vent) and shirt tail with sash ends as baked cloth.
The sheets hang from the belt, keep their lengths, rest on hips, thighs, knees and boot cuffs and on the ground; bones follow the sheets."""
from rig import *
KEY='RLF'; NP=NR*NC; REST=np.concatenate([PANEL[k].reshape(-1,3) for k in KEY]); ID={k:np.arange(NP).reshape(NR,NC)+i*NP for i,k in enumerate(KEY)}; TOP=np.concatenate([ID[k][0] for k in KEY])
MAR0=np.concatenate([np.full(NP,v) for v in(22.,22.,14.)]); SEW=[(ID['R'][r,-1],ID['L'][r,-1]) for r in range(NR) if REST[ID['R'][r,-1],1]>g(822)]; SA=np.array([a for a,_ in SEW]);SB_=np.array([b for _,b in SEW])
def cons():
    G=[]
    def add(prs,k): a=np.concatenate([p[0].ravel() for p in prs]);b=np.concatenate([p[1].ravel() for p in prs]); G.append((a,b,np.linalg.norm(REST[a]-REST[b],axis=1)[:,None],k))
    I=[ID[k] for k in KEY]
    for o in(0,1): add([(q[:,o:-1:2],q[:,o+1::2]) for q in I],1.); add([(q[o:-1:2],q[o+1::2]) for q in I],1.)
    for o in(0,1): add([(q[o:-1:2,:-1],q[o+1::2,1:]) for q in I],.7); add([(q[o:-1:2,1:],q[o+1::2,:-1]) for q in I],.7)
    for st,k in((2,.3),(4,.15)):                                                   # stiffness of the leather
        for o in range(st*2):
            c=np.array([i for i in range(o,NC-st,st*2)]); r=np.array([i for i in range(o,NR-st,st*2)])
            if len(c): add([(q[:,c],q[:,c+st]) for q in I],k)
            if len(r): add([(q[r],q[r+st]) for q in I],k)
    return G
CONS=cons()
def lim(d,over): return np.where(over>0,np.sqrt(np.maximum(d,0)**2+over**2),d)
def legs_d(p,X):
    """distance to trousers, cuffs and shafts, each in the resting frame of its bone"""
    f=lambda b:(X-p.P[ix[b]])@p.R[ix[b]].reshape(3,3)+BP[ix[b]]; D=[]
    a=f('hips'); y=1250-a[:,1]; yc=np.clip(y,700,830); D.append(lim(B.loft(a[:,0],a[:,2],np.interp(yc,[720,800,880],[146,156,158]),122.,np.interp(yc,[720,800,880],[116,124,108]),2.3),np.abs(y-yc)))
    for s,q in(('R',-1),('L',1)):
        a=f('thigh_'+s); y=1250-a[:,1]; yc=np.clip(y,815,958); D.append(lim(B.ell2(a[:,0]*q-B.LC(yc),a[:,2]-B.LZ(yc),B.LW(yc),B.LD(yc),2.2)*.9,np.abs(y-yc)))
        a=f('shin_'+s); y=1250-a[:,1]; yc=np.clip(y,950,1022); D.append(lim(B.ell2(a[:,0]*q-B.LC(yc),a[:,2]-B.LZ(yc),B.LW(yc),B.LD(yc),2.2)*.9,np.abs(y-yc)))
        yc=np.clip(y,1030,1104); D.append(lim(B.ell2(a[:,0]*q-118,a[:,2]+36,83,87,2.2)*.95,np.abs(y-yc)))
    return np.min(D,0)
TE=np.array([[1,-1,-1],[-1,-1,1],[-1,1,-1],[1,1,1.]])
def grad(p,q): g_=sum(legs_d(p,q+t_*1.5)[:,None]*t_ for t_ in TE); return g_/(np.linalg.norm(g_,axis=1,keepdims=True)+1e-9)
MAR0=np.minimum(MAR0,np.maximum(legs_d(Pose(),REST)*.9,3.)); print('cloth rest margin',MAR0.min().round(1),MAR0.max()) if __name__=='__main__' else None
def drape(ps,name,sub=6,it=8,loop=True):
    dr_=.45 if name=='run' else .28; MA=MAR0+(6 if name=='run' else 0); FR=np.arange(len(REST))>=2*NP
    DR=np.where(FR,.75,dr_)[:,None]; GV=np.where(FR,2.2,1.)                       # shirt tail and sash ends: heavy, calm cloth
    N=len(ps)-1; G=9.81/K/900.; hipx=lambda p:(REST[TOP]-BP[1])@p.R[1].T+p.P[1]
    x=(REST-BP[1])@ps[0].R[1].T+ps[0].P[1]; v=np.zeros_like(x); im=np.ones(len(x)); im[TOP]=0; free=np.where(im>0)[0]; rec=np.zeros((N+1,len(x),3)); dt=1./sub
    if loop: pre=max(45,0); L=[(n%N) for n in range(-pre-(N if N<60 else 0),0)]
    else: L=[0]*45
    L=[(n,False) for n in L]+[(n,True) for n in range(N+1)]
    for n,keep in L:
        if keep: rec[n]=x
        still=not loop and not keep
        for k in range(sub):
            t=n+(k+1)*dt; p=ps[0] if still else mid(ps,min(t,N) if not loop else t); v[:,1]-=G*dt*GV; v*=1-DR*dt; xo=x.copy(); x=x+v*dt; x[TOP]=hipx(p)
            for i in range(it):
                for a,b,l0,kk in CONS:
                    d=x[a]-x[b]; l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; w=(im[a]+im[b])[:,None]; cr=np.where(w>0,(l-l0)/l/np.maximum(w,1e-9),0)*d*kk; x[a]-=cr*im[a][:,None]; x[b]+=cr*im[b][:,None]
                m_=(x[SA]+x[SB_])/2; k_=(im[SA]>0)[:,None]; x[SA]=np.where(k_,m_,x[SA]); x[SB_]=np.where(k_,m_,x[SB_])
                if i%3==1 or i==it-1:
                    dd=legs_d(p,x[free]); j=np.where(dd<MA[free])[0]
                    if len(j):
                        q=free[j]; g_=grad(p,x[q]); g_[FR[q]]=p.R[1][:,2]; x[q]+=g_*(MA[q]-dd[j])[:,None]*.9
                    x[free,1]=np.maximum(x[free,1],np.where(FR[free],88.,9.) if name=='die' else 7.)
            v=(x-xo)/dt; h=free[(legs_d(p,x[free])<MA[free]+1)|(x[free,1]<8)]; v[h]*=.85; sp=np.linalg.norm(v,axis=1,keepdims=True); v*=np.minimum(1,90/np.maximum(sp,1e-6))
    gp=0.
    if loop:                                                                    # the last frames run into the first ones
        gap=rec[N]-rec[0]; gp=float(np.abs(gap).max()); e=min(N,20); rec[N-e:]-=gap[None]*(np.arange(e+1)/e)[:,None,None]**2
    PF=(MAR0>0)
    F0={}
    def fr(Y,r,c): du=Y[r,min(c+2,NC-1)]-Y[r,max(c-2,0)]; dv=Y[max(r-2,0),c]-Y[min(r+2,NR-1),c]; return frame(dv,du)
    Y0={k:PANEL[k] for k in KEY}
    for n in range(N+1):
        if n==N and ps[N] is ps[0]: break
        S={k:rec[n][ID[k]] for k in KEY}
        for b,k,r,c in SHEET: ps[n].set(b,fr(S[k],r,c)@fr(Y0[k],r,c).T,S[k][r,c])
    hem=[np.linalg.norm(np.diff(rec[:,ID[k][-1]],axis=1),axis=-1).sum(1)/np.linalg.norm(np.diff(REST[ID[k][-1]],axis=0),axis=1).sum() for k in KEY]; return dict(loop_gap=round(gp,1),hem=[round(float(h.max()),2) for h in hem])
USE=[ix[n] for n in('hips','thigh_R','thigh_L','shin_R','shin_L')]
def mid(ps,t):
    N=len(ps)-1; i=int(np.floor(t)); f=t-i; a=ps[min(i,N)] if t<=N else ps[i%N]; b=ps[i+1] if i+1<=N else ps[(i+1)%N]
    if f<1e-6: return a
    q=Pose.__new__(Pose); q.R=np.zeros((NB,3,3)); q.P=a.P*(1-f)+b.P*f
    for j in USE: q.R[j]=a.R[j]@Rot.from_rotvec(Rot.from_matrix(a.R[j].T@b.R[j]).as_rotvec()*f).as_matrix()
    return q
