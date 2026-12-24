from rep import *
J={}
def job(f): J[f.__name__]=f; return f
def flagc(m,t=.3):  # component(s) that carry the flag
    l=m.lab(); g=m.mag()>t; g&=m.ct[:,1]>.2; return np.isin(l,np.unique(l[g]))
def small(m,k): return k.sum()<.3*len(m.f)
@job
def foundry(m):
    k=flagc(m); assert small(m,k),m.lv; P=m.v[m.f[k]].reshape(-1,8)[:,:3]; b=P[P[:,1]<P[:,1].min()+.05].mean(0); q=m.p[abs(m.p[:,0]-b[0])<.2]; q=q[(q[:,2]>.35)&(q[:,2]<.52)]
    m.move(k,[0,q[:,1].max()-.035-P[:,1].min(),.44-b[2]])
@job
def cannon(m):
    k=m.mag()>.0; l=m.lab(); k=l==np.bincount(l[m.mag()>.5]).argmax(); P=m.v[m.f[k]].reshape(-1,8)[:,:3]; e=P[P[:,2]>P[:,2].max()-.02].mean(0); q=m.v[m.f[~k]].reshape(-1,8)[:,:3]; q=q[q[:,1]>.6]; c=(q.min(0)+q.max(0))/2; print(e,c,q.min(0),q.max(0)); m.move(k,[c[0]-e[0],q[:,1].max()-.035-P[:,1].max(),q[:,2].min()+.012-P[:,2].max()])
@job
def castle2(m):
    k=flagc(m); assert small(m,k),m.lv; P=m.v[m.f[k]].reshape(-1,8)[:,:3]; m.move(k,[-.002-P[P[:,2]>P[:,2].max()-.02].mean(0)[0],0,-.014-P[:,2].max()])
@job
def castle3(m):
    k=flagc(m); assert small(m,k),m.lv; P=m.v[m.f[k]].reshape(-1,8)[:,:3]; q=m.v[m.f[~k]].reshape(-1,8)[:,:3]; m.move(k,[0,q[:,1].max()-.02-P[:,1].min(),0])

@job
def sulfur_mine2(m):
    l=m.lab(); g=m.mag()>.5; k=l==np.bincount(l[g&(m.ct[:,0]>.27)]).argmax(); assert small(m,k),m.lv; P=m.v[m.f[k]].reshape(-1,8)[:,:3]
    # two sheets in a V: keep the one towards -z.. (the longer), move its inner edge to the pole
    c=m.ct; e=P[P[:,0]<P[:,0].min()+.03]; inner=e.mean(0); print('  inner',inner,P.min(0),P.max(0)); m.sm=(k,P)
    d=k&(c[:,2]>.135); m.rm(d); k=k[~d]; m.move(k,[.205-inner[0]+.01,.012,.1-inner[2]])
@job
def smithy(m): m.rm(m.box([-.5,.36,.028],[-.2,.63,.3])&(m.mag()>.02)); stray(m,m.mag()>.3)
@job
def university(m): m.rm(m.box([-.4,.55,.022],[-.15,.8,.3])&(m.mag()>.02))
@job
def fountain(m): m.rm(m.box([-.06,.6,.03],[.25,.92,.3]))
@job
def chapel3(m): m.rm(m.box([-.3,.42,.7],[-.02,.6,.85])&(m.mag()>.02))
@job
def clay_mine2(m): m.rm(m.box([-.3,.3,-.6],[-.045,.65,0])&(m.mag()>.02))
@job
def iron_mine(m):
    l=m.lab(); r=np.isin(l,np.unique(l[m.box([-.04,.1,-.04],[.04,.3,.04])])); assert small(m,r),m.lv; m.move(r,[-.095,-.02,0])
    t=m.v[m.f][:,:,:3]; m.rm(((t[:,:,2]>-.05)&(t[:,:,1]>.405)).all(1)|((t[:,:,2]>.40)&(t[:,:,0]>-.29)&(t[:,:,0]<-.17)).all(1)&(t[:,:,1].max(1)>.1))
    stray(m,m.mag()*(m.ct[:,1]>.3)>.3,lambda L:np.stack([L*.9,L*.92,L*1.0],-1))
@job
def storehouse(m):
    paint(m); cloth(m,[-.098,.862,.012],[.75,-.66],.36,.2)
@job
def archery2(m):
    paint(m); pole(m,[-.525,.40,-.035],.86); cloth(m,[-.525,.835,-.035],[-.45,.9],.34,.19)
@job
def farm2(m):
    paint(m); pole(m,[.45,.05,.27],.52); cloth(m,[.45,.495,.27],[.82,-.57],.335,.19)
@job
def village3(m):
    paint(m); pole(m,[.4,.1,.215],.62,.014); cloth(m,[.4,.597,.215],[.5,-.87],.27,.155)
@job
def university2(m):
    paint(m); pole(m,[.345,-.03,.345],.42); cloth(m,[.345,.395,.345],[.8,-.6],.32,.18)
@job
def tower2(m):
    a=-np.pi/4; R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]); c=np.array([0,0,0.]); m.v[:,:3]=(m.v[:,:3]-c)@R.T+c; m.v[:,3:6]=m.v[:,3:6]@R.T; m.log.append('rot 45')

TERRA=np.array([196,66,34.])
def sat(x): return (x.max(-1)-x.min(-1))/np.maximum(x.max(-1),1)
@job
def farm3(m):
    c=m.ct; n=m.nrm(); 
    if m.lv=='': print(np.histogram(c[:,0],8),np.histogram(c[:,2],8))
    k=(n[:,1]>.3)&(c[:,1]>-.25)&(c[:,2]>-.3)&(m.mag()<.02)
    recol(m,k,lambda x:(sat(x)<.56)&(lum(x)<125)&(x[...,0]<140),lambda L:TERRA*(np.asarray(L)[...,None]*.0085+.38),1)
MILL=(.0,-.5)
@job
def sawmill2(m):
    c=m.ct; n=m.nrm(); k=(n[:,1]>.35)&(c[:,1]>.05)&(c[:,1]<.75)&(abs(c[:,0])<.75)&(m.mag()<.02)
    m.k=k; recol(m,k,lambda x:(sat(x)<.62)&(lum(x)>95)&(x[...,0]-x[...,2]<140),lambda L:np.array([205,72,38.])*(np.clip(np.asarray(L)[...,None],90,190)*.0025+.62),1)
@job
def house3(m):
    t=m.v[m.f][:,:,:3]; a=t[:,:,1]-(.65-t[:,:,2]); W=window(m,[-.25,.28],[.25,.36],.075,.06)
    pl=lambda x,z:.650-z
    for s_ in (0,1):
        t=m.v[m.f][:,:,:3]; c=t.mean(1); a=t[:,:,1]-(.65-t[:,:,2]); k=((t[:,:,2]>.0)&(t[:,:,2]<.47)&(t[:,:,1]<.78)).all(1)&((a.mean(1)>.03)|(a.max(1)>.05))
        k&=((t[:,:,0]>-.31)&(t[:,:,0]<-.04)).all(1) if s_==0 else ((t[:,:,0]>.05)&(t[:,:,0]<.385)).all(1)&((c[:,2]>.222)|(c[:,0]>.172)); m.rm(k)
    uv=m.v[m.f][:,:,6:8].mean(1); H,W_=m.im.shape[:2]; x=m.im[np.clip((uv[:,1]*H).astype(int),0,H-1),np.clip((uv[:,0]*W_).astype(int),0,W_-1)].astype(float)
    t=m.v[m.f][:,:,:3]; k=((((t[:,:,0]>.12)&(t[:,:,0]<.32))|((t[:,:,0]>-.29)&(t[:,:,0]<-.05)))&(t[:,:,2]>.03)&(t[:,:,2]<.33)&(t[:,:,1]<.72)).all(1)&(lum(x)<95)&(x[:,0]-x[:,2]<75)&((t[:,:,1]-(.65-t[:,:,2])).max(1)>.0); m.rm(k)
    # chimney side where the strut met it: new face with the texture of the chimney's front
    t=m.v[m.f][:,:,:3]; n=m.nrm(); k=(n[:,2]>.85)&((t[:,:,0]>.0)&(t[:,:,0]<.18)&(t[:,:,2]>.12)&(t[:,:,2]<.25)&(t[:,:,1]>.44)).all(1); A=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)*k; q=m.v[m.f[A.argmax()]]; c=q.mean(0); e=q[:,6:8]*.7+c[6:8]*.3
    f0=t[(n[:,0]>.8)&(abs(t[:,:,0].mean(1)-.16)<.025)&(t[:,:,1].mean(1)>.5)&(t[:,:,2].mean(1)<.22)&(t[:,:,2].mean(1)>.03)]; X=.1615; print('  chimney side x',X,f0.reshape(-1,3).min(0),f0.reshape(-1,3).max(0))
    P=np.array([[X+.006,.40,.205],[X+.006,.40,.055],[X,.62,.065],[X,.62,.198]]); m.add(np.c_[P,np.tile([1.,0,0],(4,1)),e[[0,1,2,0]]],[[0,1,2],[0,2,3]])
    for x in ((-.285,-.182,-.075),(.158,.25,.335)):
        for r,(z0,z1) in enumerate(((.215,.315),(.12,.232),(.02,.137))):
            q=[x[0],x[1]+(.018 if r==1 else -.014),x[2]]
            for i in (0,1): shingle(m,q[i]+.002,q[i+1]-.002,z0+.006*i,z1+.007*i,pl,W,.026)
@job
def village(m):
    l=m.lab(); k=l==np.bincount(l[m.box([-.65,-.34,.34],[-.4,-.26,.59])]).argmax()
    if small(m,k): m.rm(k)
    else: print('  village: not separate',m.lv)
@job
def smithy2(m):
    k=m.box([-.5,.0,.5],[-.2,.3,.76])&(m.nrm()[:,1]>.3)
    if m.c is None:
        uv=m.v[m.f][:,:,6:8].mean(1); H,W_=m.im.shape[:2]; x=m.im[np.clip((uv[:,1]*H).astype(int),0,H-1),np.clip((uv[:,0]*W_).astype(int),0,W_-1)].astype(float)
    else: x=255*m.c[m.f][:,:,:3].mean(1)**(1/2.2)
    k&=(x[:,0]-x[:,2]<60)
    for i in np.where(k)[0]: print('  ',m.lv,i,m.v[m.f[i]][:,:3].round(3).tolist(),x[i].astype(int))
    if m.c is not None: return
    W=window(m,[-.62,.0],[-.3,.5],.07,.07)
    for i in np.where(k)[0]:
        t=m.v[m.f[i]].copy(); q=t[:,[0,2]]; q=q-(q.min(0)+q.max(0))/2; q=q/np.maximum(np.ptp(q,axis=0),1e-6)*.07; t[:,6:8]=np.c_[q,np.ones(3)]@W[2]; m.f[i]=np.arange(3)+len(m.v); m.v=np.r_[m.v,t]
    m.log.append('reuv %d'%k.sum())
@job
def chapel2(m): stray(m,m.mag()*(m.ct[:,1]>.32)>.3,lambda L:np.stack([L*1.75,L*.72,L*.35],-1))
@job
def barracks2(m): stray(m,m.mag()*(m.ct[:,1]>.33)>.3,lambda L:np.stack([L*1.7,L*.55,L*.35],-1))
@job
def weather_plant(m): stray(m,m.mag()*(m.ct[:,1]>.2)>.3,lambda L:np.stack([L*1.7,L*.72,L*.42],-1))
@job
def clay_mine(m): stray(m,m.mag()*(m.ct[:,1]>.35)>.3)

def cloth1(m):
    """lod1 lost part of the cloth when it was simplified: take the cloth of the full model (same atlas)"""
    if m.lv!='.lod1': return
    k=(m.mag()>.3)&(m.ct[:,1]>.25); m.rm(k); b=m.base; q=(b.mag()>.3)&(b.ct[:,1]>.25); t=b.f[q]; u,r=np.unique(t,return_inverse=True); m.add(b.v[u],r.reshape(-1,3)); m.log.append('cloth from full model')
for _n in ('chapel3','sawmill2','university'):
    J[_n]=(lambda f:lambda m:(f(m),cloth1(m)))(J[_n])
if __name__=='__main__': run({n:J[n] for n in (sys.argv[1:] or J)})
