"""tex.py: bake colour, normal and metal/roughness maps of all parts from the detailed fields"""
import sys,time,numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
import parts as A, micro as M, variant as VR
from sdf import ss,mix
TX=VR.TX; SK=('skin','lids','ear','neck','hands'); MAG=('brim','crown','sash','tails')
TE=np.array([[1,-1,-1],[-1,-1,1],[-1,1,-1],[1,1,1.]])
def grad(f,p,e):
    g=0
    for t in TE: q=p+t*e; g=g+f(*q.T)[:,None]*t
    return g/(4*e)
def job(i):
    n,f,c,lo,h,vx,r,sp,s_,s=A.P[i]; D=np.load(VR.LOW); p,nn,uv,T,fi=(D[n+'_'+k] for k in('p','n','uv','t','f')); uv=uv*TX
    H=np.load('cache/%s.npz'%n); O=np.load('cache/%s_ao.npz'%n); V,N=H['V'].astype(float),H['N'].astype(float); tr=cKDTree(V)
    PX=[];FI=[];WW=[];IN=[]
    for j,t in enumerate(fi):
        a,b,d=uv[t]; x0,y0=np.floor(np.minimum(np.minimum(a,b),d)-1).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),d)+1).astype(int)
        x0=max(x0,0);y0=max(y0,0);x1=min(x1,TX-1);y1=min(y1,TX-1); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); X=X.ravel();Y=Y.ravel()
        den=(b[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(b[1]-a[1])
        if abs(den)<1e-4: continue
        w1=((X+.5-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y+.5-a[1]))/den; w2=((b[0]-a[0])*(Y+.5-a[1])-(X+.5-a[0])*(b[1]-a[1]))/den; w0=1-w1-w2
        e=lambda p,q:np.hypot(*(p-q))/abs(den); k=(w0>-e(b,d))&(w1>-e(a,d))&(w2>-e(a,b))
        if not k.any(): continue
        W=np.clip(np.stack([w0,w1,w2],1)[k],0,1); W/=W.sum(1,keepdims=True); PX.append(np.stack([Y[k],X[k]],1)); WW.append(W); FI.append(np.full(k.sum(),j)); IN.append((np.minimum(np.minimum(w0,w1),w2)>=-1e-4)[k])
    PX=np.vstack(PX);W=np.vstack(WW);J=np.concatenate(FI); od=np.argsort(np.concatenate(IN),kind='stable')[::-1]; PX,W,J=PX[od],W[od],J[od]
    _,k=np.unique(PX[:,0]*TX+PX[:,1],return_index=True); PX,W,J=PX[k],W[k],J[k]     # one sample per texel, inside wins
    I=lambda a:np.einsum('ij,ijk->ik',W,a[fi[J]]); P=I(p);NN=I(nn);NN/=np.linalg.norm(NN,axis=1,keepdims=True)+1e-9; TT=I(T[:,:3]);TT-=NN*(TT*NN).sum(1,keepdims=True);TT/=np.linalg.norm(TT,axis=1,keepdims=True)+1e-9; w=T[fi[J[:]],3][:,0:1]; BB=np.cross(NN,TT)*w
    out=[]
    for a in range(0,len(P),200000):
        sl=slice(a,a+200000); pp,nq=P[sl],NN[sl]; dd,k=tr.query(pp,k=4)
        if VR.VAR:                                                                 # reduced model: thin shells must not pick up the colour and shade of their other side
            dd,k=tr.query(pp,k=40); pe=dd+np.where((N[k]*nq[:,None]).sum(-1)>.15,0,.02); o_=np.argsort(pe,1)[:,:4]; k=np.take_along_axis(k,o_,1); dd=np.take_along_axis(pe,o_,1)
        wt=1/(dd+1e-6);wt/=wt.sum(1,keepdims=True); av=lambda q:(q[k]*wt.reshape(wt.shape+(1,)*(q.ndim-1))).sum(1)
        hn=av(N); hn/=np.linalg.norm(hn,axis=1,keepdims=True)+1e-9; hp=pp+nq*np.einsum('ij,ij->i',av(V)-pp,nq)[:,None]; ao=av(O['ao'].astype(float)); cu=av(O['cu'].astype(float))
        q=A.fromM(hp,s); u=4. if s=='h' else 1.
        d0=f(*q.T); g0=grad(f,q,.9*u); q=q-g0*np.clip(d0,-3*u,3*u)[:,None]/np.maximum((g0*g0).sum(1,keepdims=True),.2)      # exactly onto the surface
        mf=M.FUN[n]; g=grad(f,q,.7*u); gm=np.clip(grad(mf,q,.3*u),-1.2,1.2)
        fl=np.array([1,-1,1.]); g*=fl; gm*=fl; l=np.linalg.norm(g,axis=1,keepdims=True); gn=g/np.maximum(l,1e-6)
        ok=((l[:,0]>.4)&(l[:,0]<2.5))*ss(.3,.6,(gn*hn).sum(1)); base=hn*(1-ok[:,None])+gn*ok[:,None]; base/=np.linalg.norm(base,axis=1,keepdims=True)+1e-9
        gm-=base*(gm*base).sum(1,keepdims=True); fn=base-gm; fn/=np.linalg.norm(fn,axis=1,keepdims=True)
        tn=np.stack([(fn*TT[sl]).sum(1),(fn*BB[sl]).sum(1),np.maximum((fn*nq).sum(1),.12)],1); tn/=np.linalg.norm(tn,axis=1,keepdims=True)
        col=np.clip(c(q),0,255); m0=mf(*q.T)/ (4. if s=='h' else 1.); rb,rs,mt,we,cv=M.MAT[n]
        if n in('coat','shirt','tails','pockets'): ao=np.maximum(ao,.5*ss(745,775,q[:,1]))
        if n in('brim','shirt','neck','hair','band','collar'): ao=.4+.6*ao
        if n=='feather': ao=.72+.28*ao
        ed=ss(.10,.28,cu)*we; ca=np.clip(ss(.06,.3,-cu)*.8+ss(.15,1.,-m0)*.7,0,1)*cv
        col=mix(col,np.minimum(col*1.45+10,255),ed*.55); col=col*(1-.42*ca)[:,None]*(1+.10*cv*np.clip(m0,-1,1))[:,None]
        o=np.clip(ao*1.12,0,1)**.8; tint=np.array([.74,.38,.29]) if n in SK else np.array([.6,.0,.6]) if n in MAG else np.array([.60,.42,.34]) if n in('coat','collar','sleeve','shirt','linen') else np.array([.75,.62,.58]) if n=='eye' else np.array([.36,.30,.30])
        st=.35 if n in MAG else .45 if n in SK else .5 if n in('coat','collar','sleeve','shirt','linen') else .25 if n=='eye' else .62
        col=col*np.clip(1-(1-o)[:,None]*(1-tint)*st*1.5,0,1)
        ro=np.clip(M.rough(n,*q.T,u)+.25*ca-.12*ed,.06,1); out.append(np.c_[col,tn,ro,np.full(len(ro),mt)*(1-.5*ca)])
    return n,PX,np.vstack(out).astype(np.float32)
if __name__=='__main__':
    t=time.time(); B=np.zeros((TX,TX,8),np.float32); cov=np.zeros((TX,TX),bool)
    _k=np.load(VR.LOW).files; od=sorted([i for i in range(len(A.P)) if A.P[i][0]+'_p' in _k],key=lambda i:-len(np.load('cache/%s.npz'%A.P[i][0])['F']))
    with Pool(2) as p:
        for n,PX,o in p.imap_unordered(job,od,1): B[PX[:,0],PX[:,1]]=o; cov[PX[:,0],PX[:,1]]=True; print(n,len(PX),round(time.time()-t,1),flush=True)
    from scipy.ndimage import distance_transform_edt
    ix=distance_transform_edt(~cov,return_distances=False,return_indices=True); B=B[ix[0],ix[1]]; from PIL import Image
    im=lambda a:Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8))
    im(B[...,:3]).save(VR.TEXN+'color.png'); im(B[...,3:6]*127.5+127.5).save(VR.TEXN+'normal.png'); im(np.stack([np.full((TX,TX),255.),B[...,6]*255,B[...,7]*255],-1)).save(VR.TEXN+'orm.png'); print('coverage',cov.mean(),round(time.time()-t,1))
