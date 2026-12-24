"""cloth.py: the leather apron below the belt as a baked cloth: a 21 x 17 sheet hangs from the belt, keeps its lengths, rests on thighs, knees and
boot cuffs; twenty bones follow the sheet."""
from rig import *
NC,NR=21,17; CU=np.linspace(-1,1,NC); RW=np.interp(np.arange(NR)/4.,np.arange(5.),AROW); X0=np.array([[u*float(AHW(r)) for u in CU] for r in RW]); REST=np.stack([X0,1250-np.repeat(RW[:,None],NC,1),np.array([asurf(x,r) for x,r in zip(X0,RW)])],-1)
ID=np.arange(NC*NR).reshape(NR,NC)
def cons():
    G=[]
    def add(a,b,k): a,b=a.ravel(),b.ravel(); G.append((a,b,np.linalg.norm(REST.reshape(-1,3)[a]-REST.reshape(-1,3)[b],axis=1)[:,None],k))
    for o in(0,1): add(ID[:,o:-1:2],ID[:,o+1::2],1.); add(ID[o:-1:2],ID[o+1::2],1.)
    for o in(0,1): add(ID[o:-1:2,:-1],ID[o+1::2,1:],.7); add(ID[o:-1:2,1:],ID[o+1::2,:-1],.7)
    for st,k in((2,.25),(4,.12)):
        for o in range(st*2):
            if o<st:
                c=np.concatenate([np.arange(q,min(q+1,NC-st)) for q in range(o,NC-st,st*2)]) ; add(ID[:,c],ID[:,c+st],k*.8); c=c+st; c=c[c<NC-st]
                if len(c): add(ID[:,c],ID[:,c+st],k*.8)
                c=np.arange(o,NR-st,st*2); add(ID[c],ID[c+st],k); c=c+st; c=c[c<NR-st]
                if len(c): add(ID[c],ID[c+st],k)
    return G
CONS=cons()
def lim(d,over): return np.where(over>0,np.sqrt(np.maximum(d,0)**2+over**2),d)
def legs_d(p,X):
    """distance to trousers, cuffs and shafts, each in the resting frame of its bone"""
    f=lambda b:(X-p.P[ix[b]])@p.R[ix[b]]+BP[ix[b]]; D=[]
    a=f('hips'); y=1250-a[:,1]; yc=np.clip(y,660,800); D.append(lim(B.loft(a[:,0],a[:,2],B.PW(yc),118.+0*yc,122.,2.3),np.abs(y-yc)))
    for s,q in(('R',-1),('L',1)):
        a=f('thigh_'+s); y=1250-a[:,1]; yc=np.clip(y,790,945); D.append(lim(B.ell2(a[:,0]*q-B.LC(yc),a[:,2]-B.LZ(yc),B.LW(yc),B.LD(yc),2.2)*.9,np.abs(y-yc)))
        a=f('shin_'+s); y=1250-a[:,1]; yc=np.clip(y,935,1010); d=lim(B.ell2(a[:,0]*q-B.LC(yc),a[:,2]-B.LZ(yc),B.LW(yc),B.LD(yc),2.2)*.9,np.abs(y-yc)); D.append(d)
        yc=np.clip(y,1020,1084); D.append(lim(B.ell2(a[:,0]*q-122,a[:,2]+30,78,87,2.3),np.abs(y-yc)))
    return np.min(D,0)
TE=np.array([[1,-1,-1],[-1,-1,1],[-1,1,-1],[1,1,1.]])
def drape(ps,name,sub=8,it=10,margin=12.):
    dr_=.22
    if name=='run': margin=21.; dr_=.5
    N=len(ps)-1; G=9.81/K/900.                                                         # px per frame^2
    top=lambda t:(REST[0]-BP[1])@interp_R(ps,t,1).T+interp_P(ps,t,1); Bk=[f(ps[0]) for f in(lambda p:(REST.reshape(-1,3)-BP[1])@p.R[1].T+p.P[1],)][0]; x=Bk.copy(); v=np.zeros_like(x); im=np.ones(len(x)); im[:NC]=0; ncy=max(2,int(np.ceil(150/N))); rec=np.zeros((N+1,NC*NR,3)); dt=1./sub
    cyc=ncy+1 if N<60 else 2
    for c in range(cyc):
        for n in range(N):
            if c==cyc-1: rec[n]=x
            for k in range(sub):
                t=n+(k+1)*dt; p=mid(ps,t); v[:,1]-=G*dt; v*=(1-dr_*dt); xo=x.copy(); x=x+v*dt; x[:NC]=(REST[0]-BP[1])@p.R[1].T+p.P[1]
                for i in range(it):
                    for a,b,l0,kk in CONS:
                        d=x[a]-x[b]; l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; w=(im[a]+im[b])[:,None]; cr=np.where(w>0,(l-l0)/l/np.maximum(w,1e-9),0)*d*kk
                        if kk<.5: cr=np.where(l<l0*.985,cr,cr*.0+np.where(l>l0,cr,0))
                        x[a]-=cr*im[a][:,None]; x[b]+=cr*im[b][:,None]
                    if i%3==2 or i==it-1:
                        near=x[NC:]; dd=legs_d(p,near)
                        if name=='hammer': pass
                        m=np.where(dd<margin)[0]
                        if len(m):
                            q=near[m]; g_=sum(legs_d(p,q+t_*1.5)[:,None]*t_ for t_ in TE); g_/=np.linalg.norm(g_,axis=1,keepdims=True)+1e-9; bad=g_[:,2]<-.2; g_[bad]=[0,0,1.]; x[NC+m]+=g_*(margin-dd[m])[:,None]*.9
                v=(x-xo)/dt; hit=legs_d(p,x[NC:])<margin+1; v[NC:][hit]*=.9; sp=np.linalg.norm(v,axis=1,keepdims=True); v*=np.minimum(1,90/np.maximum(sp,1e-6))
        if c==cyc-1: rec[N]=x
    gap=rec[N]-rec[0]; rec-=gap[None]*(np.arange(N+1)/N)[:,None,None]; gp=float(np.abs(gap).max())
    S=rec.reshape(N+1,NR,NC,3); nodes=[(r*4,c*5) for r in range(1,5) for c in range(5)]; 
    def fr(Y,r,c):
        du=Y[r,min(c+3,NC-1)]-Y[r,max(c-3,0)]; dv=Y[max(r-2,0),c]-Y[min(r+2,NR-1),c]; return frame(dv,du)
    F0={k:fr(REST,*k) for k in nodes}
    for n in range(N+1):
        for (r,c) in nodes: p=ps[n]; p.set('apron_%d%d'%(r//4,c//5),fr(S[n],r,c)@F0[(r,c)].T,S[n][r,c]) if n<N or ps[N] is not ps[0] else None
    ed=max(float((np.linalg.norm(S[:,-1,1:]-S[:,-1,:-1],axis=-1).sum(1)/np.linalg.norm(REST[-1,1:]-REST[-1,:-1],axis=-1).sum()).max()),0); return dict(loop_gap=round(gp,1),hem=round(ed,3))
def mid(ps,t):
    N=len(ps)-1; i=int(np.floor(t)); f=t-i; a=ps[i%N]; b=ps[(i+1)%N]
    if f<1e-6: return a
    q=Pose.__new__(Pose); q.R=[None]*NB; q.P=a.P*(1-f)+b.P*f
    for j in USE: q.R[j]=a.R[j]@Rot.from_rotvec(Rot.from_matrix(a.R[j].T@b.R[j]).as_rotvec()*f).as_matrix()
    return q
USE=[ix[n] for n in('hips','thigh_R','thigh_L','shin_R','shin_L')]
