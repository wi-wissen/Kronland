"""stage tex: colour, normal and occlusion/roughness/metal maps baked from the detailed fields -> <work>/tex_*.png"""
import time,numpy as np
from multiprocessing import get_context
from scipy.spatial import cKDTree
from .figure import fromM,PROCS
from .sdf import ss,mix,vnoise
TE=np.array([[1,-1,-1],[-1,-1,1],[-1,1,-1],[1,1,1.]])
def grad(f,p,e):
    g=0
    for t in TE: q=p+t*e; g=g+np.asarray(f(*q.T))[:,None]*t
    return g/(4*e)
def job(a):
    i,wd,TX=a; F=_F; pt=F.parts[i]; n=pt.name; f=pt.f; M=pt.mat; D=np.load(wd+'/low.npz'); p,nn,uv,T,fi=(D[n+'_'+k] for k in('p','n','uv','t','f')); uv=uv*TX
    H=np.load(f'{wd}/hi/{n}.npz'); O=np.load(f'{wd}/hi/{n}_ao.npz'); V,N=H['V'].astype(float),H['N'].astype(float); tr=cKDTree(V)
    PX=[];FI=[];WW=[];IN=[]
    for j,t in enumerate(fi):
        a,b,d=uv[t]; x0,y0=np.floor(np.minimum(np.minimum(a,b),d)-1).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),d)+1).astype(int)
        x0=max(x0,0);y0=max(y0,0);x1=min(x1,TX-1);y1=min(y1,TX-1); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); X=X.ravel();Y=Y.ravel(); den=(b[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(b[1]-a[1])
        if abs(den)<1e-4: continue
        w1=((X+.5-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y+.5-a[1]))/den; w2=((b[0]-a[0])*(Y+.5-a[1])-(X+.5-a[0])*(b[1]-a[1]))/den; w0=1-w1-w2; e=lambda p,q:np.hypot(*(p-q))/abs(den); k=(w0>-e(b,d))&(w1>-e(a,d))&(w2>-e(a,b))
        if not k.any(): continue
        W=np.clip(np.stack([w0,w1,w2],1)[k],0,1); W/=W.sum(1,keepdims=True); PX.append(np.stack([Y[k],X[k]],1)); WW.append(W); FI.append(np.full(k.sum(),j)); IN.append((np.minimum(np.minimum(w0,w1),w2)>=-1e-4)[k])
    PX=np.vstack(PX);W=np.vstack(WW);J=np.concatenate(FI); od=np.argsort(np.concatenate(IN),kind='stable')[::-1]; PX,W,J=PX[od],W[od],J[od]; _,k=np.unique(PX[:,0]*TX+PX[:,1],return_index=True); PX,W,J=PX[k],W[k],J[k]
    I=lambda a:np.einsum('ij,ijk->ik',W,a[fi[J]]); P=I(p);NN=I(nn);NN/=np.linalg.norm(NN,axis=1,keepdims=True)+1e-9; TT=I(T[:,:3]);TT-=NN*(TT*NN).sum(1,keepdims=True);TT/=np.linalg.norm(TT,axis=1,keepdims=True)+1e-9; BB=np.cross(NN,TT)*T[fi[J],3][:,0:1]; out=[]
    b,s=M.rough; tint=M.tint; st=M.st
    for a in range(0,len(P),150000):
        sl=slice(a,a+150000); pp,nq=P[sl],NN[sl]; dd,k=tr.query(pp,k=6); wt=1/(dd+1e-6); wt*=np.einsum('ijk,ik->ij',N[k],nq)>-.2; z=wt.sum(1)<=0; wt[z]=1; wt/=wt.sum(1,keepdims=True); av=lambda q:(q[k]*wt.reshape(wt.shape+(1,)*(q.ndim-1))).sum(1)
        hn=av(N); hn/=np.linalg.norm(hn,axis=1,keepdims=True)+1e-9; hp=pp+nq*np.einsum('ij,ij->i',av(V)-pp,nq)[:,None]; ao=av(O['ao'].astype(float)); cu=av(O['cu'].astype(float)); q=fromM(hp)
        d0=np.asarray(f(*q.T)); g0=grad(f,q,.9); q=q-g0*np.clip(d0,-3,3)[:,None]/np.maximum((g0*g0).sum(1,keepdims=True),.2)                                    # exactly onto the surface
        g=grad(f,q,.7); gm=np.clip(grad(pt.relief,q,.3),-1.2,1.2); fl=np.array([1,-1,1.]); g*=fl; gm*=fl; l=np.linalg.norm(g,axis=1,keepdims=True); gn=g/np.maximum(l,1e-6)
        ok=((l[:,0]>.4)&(l[:,0]<2.5))*ss(.3,.6,(gn*hn).sum(1)); base=hn*(1-ok[:,None])+gn*ok[:,None]; base/=np.linalg.norm(base,axis=1,keepdims=True)+1e-9
        gm-=base*(gm*base).sum(1,keepdims=True); fn=base-gm; fn/=np.linalg.norm(fn,axis=1,keepdims=True); tn=np.stack([(fn*TT[sl]).sum(1),(fn*BB[sl]).sum(1),np.maximum((fn*nq).sum(1),.12)],1); tn/=np.linalg.norm(tn,axis=1,keepdims=True)
        col=pt.color(q); m0=pt.relief(*q.T); ed=ss(.10,.28,cu)*M.wear; ca=np.clip(ss(.06,.3,-cu)*.8+ss(.15,1.,-m0)*.7,0,1)*M.cav
        col=mix(col,np.minimum(col*1.45+10,255),ed*.55); col=col*(1-.42*ca)[:,None]*(1+.10*M.cav*np.clip(m0,-1,1))[:,None]; o=np.clip(ao*1.12,0,1)**.8; col=col*np.clip(1-(1-o)[:,None]*(1-tint)*st*1.5,0,1)
        x,y,z=q.T; ro=b+s*(1.3*(vnoise((x+z*.6)*.05+3,y*.05+7,91)-.5)+.9*(vnoise((x-z*.5)*.16+3,y*.16+7,92)-.5)); ro=np.clip(ro+.25*ca-.12*ed,.06,1); out.append(np.c_[col,tn,ro,np.full(len(ro),M.metal)*(1-.5*ca)])
    return n,PX,np.vstack(out).astype(np.float32)
_F=None
def run(F,w,TX=2048):
    global _F; _F=F; t=time.time(); B=np.zeros((TX,TX,8),np.float32); cov=np.zeros((TX,TX),bool); D=np.load(w+'/low.npz'); ar=lambda n:-float(np.abs(np.cross(*(D[n+'_uv'][D[n+'_f'][:,k]]-D[n+'_uv'][D[n+'_f'][:,0]] for k in(1,2)))).sum())
    with get_context('fork').Pool(PROCS) as p:
        for n,PX,o in p.imap_unordered(job,[(i,w,TX) for i in sorted(range(len(F.parts)),key=lambda i:ar(F.parts[i].name))],1): B[PX[:,0],PX[:,1]]=o; cov[PX[:,0],PX[:,1]]=True; print('  tex',n,len(PX),round(time.time()-t,1),flush=True)
    from scipy.ndimage import distance_transform_edt
    from PIL import Image
    ix=distance_transform_edt(~cov,return_distances=False,return_indices=True); B=B[ix[0],ix[1]]; im=lambda a:Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8))
    im(B[...,:3]).save(w+'/tex_color.png'); im(B[...,3:6]*127.5+127.5).save(w+'/tex_normal.png'); im(np.stack([np.full((TX,TX),255.),B[...,6]*255,B[...,7]*255],-1)).save(w+'/tex_orm.png'); print('tex done, coverage',round(float(cov.mean()),2),round(time.time()-t,1),'s')
