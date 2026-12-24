"""stage low: occlusion, hidden surface removal, decimation, unwrap -> <work>/low.npz (+ occlusion and curvature in hi/*_ao.npz)"""
import time,numpy as np,trimesh,xatlas
from multiprocessing import get_context
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector
from .figure import fromM,PROCS
from .thin import thin
_one=None
def _job(n): return _one(n)
def run(F,w,TX=2048,K=40,tri=1.):
    t0=time.time(); P=F.parts; names=F.names(); hi={n:dict(np.load(f'{w}/hi/{n}.npz')) for n in names}; pt={p.name:p for p in P}
    def both(n):
        V,f=hi[n]['V'],hi[n]['F']; return (np.vstack([V,V*[-1,1,1]]),np.vstack([f,f[:,::-1]+len(V)])) if pt[n].mirror else (V,f)
    cache={}
    def rays(L):
        L=tuple(L)
        if not L: return None
        if L not in cache:
            off=0;VV=[];FF=[]
            for n in L: v,f=both(n); VV.append(v);FF.append(f+off);off+=len(v)
            cache[L]=RayMeshIntersector(trimesh.Trimesh(np.vstack(VV),np.vstack(FF),process=False))
        return cache[L]
    G=lambda *g:[p.name for p in P if p.group in g]
    a=np.arange(K)*2.39996; r=np.sqrt((np.arange(K)+.5)/K); DIR=np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-r*r)],1)
    def occl(L,X,Nn,k=1):
        ray=rays(L)
        if ray is None: return np.ones(len(X))
        up=np.where(np.abs(Nn[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); T=np.cross(up,Nn);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9;Q=np.cross(Nn,T); esc=np.zeros(len(X)); D=DIR[::k]
        for d in D: esc+=~ray.intersects_any(X+Nn*.0012,T*d[0]+Q*d[1]+Nn*d[2])
        return esc/len(D)
    LV={};LF={};LN={}
    def one(n):
        p=pt[n]; V,f,Nn=hi[n]['V'],hi[n]['F'],hi[n]['N']; g=p.group; full=[q.name for q in P if q.group!='prop']
        own=dict(arm=G('arm'),leg=G('leg')+[q.name for q in P if q.bind=='hips'],prop=[q.name for q in P if q.bind==p.bind],body=[q.name for q in P if q.group=='body'])[g]
        firm=[q for q in own if (not pt[q].loose or q==n) and q not in p.under and not (pt[q].group=='arm' and p.bind=='forearm' and 0)]
        # sleeves hang loosely over the skin of the arm: bare skin keeps what they cover for the bent arm
        if g=='prop': ao=occl(own,V,Nn); vis=ao>0
        else:
            ao=occl(firm,V,Nn); vis=ao>0
            if g=='body' and not p.loose: ao=np.minimum(ao,.4+.6*occl([q.name for q in P if q.group=='body'],V,Nn)) if len(firm)<len(G('body')) else ao
            else: ao=.65*ao+.35*np.maximum(occl(full,V,Nn,2),.35)
        if p.all or p.loose: vis[:]=True
        if p.loose: ao=np.maximum(ao,.35)
        m=trimesh.Trimesh(V,f,process=False); e=m.edges_unique
        for _ in range(4): v2=vis.copy(); np.logical_or.at(v2,e[:,0],vis[e[:,1]]); np.logical_or.at(v2,e[:,1],vis[e[:,0]]); vis=v2
        kp=np.ones(len(V),bool) if p.keep is None else np.asarray(p.keep(fromM(V)),bool); vis&=kp
        tr=cKDTree(V); k=tr.query(V,k=min(20,len(V)))[1]; h=np.median(np.linalg.norm(V[k[:,-1]]-V,axis=1)); cu=-np.einsum('ij,ij->i',V[k].mean(1)-V,Nn)/h; cu=cu[k].mean(1)
        md=ao[k].mean(1); ao=np.where(ao<md-.12,md,ao); np.savez(f'{w}/hi/{n}_ao.npz',ao=ao.astype(np.float32),cu=cu.astype(np.float32))
        f2=f[vis[f].all(1)]
        if len(f2)<4: print('  !! part',n,'is completely hidden, kept anyway'); f2=f
        nv=len(f2); lv,lf=thin(V,f2,max(int(p.tri*tri),4))
        ar=np.linalg.norm(np.cross(lv[lf[:,1]]-lv[lf[:,0]],lv[lf[:,2]]-lv[lf[:,0]]),axis=1); lf=lf[ar>1e-10]; q=tr.query(lv,k=4)[1]
        fn=np.cross(lv[lf[:,1]]-lv[lf[:,0]],lv[lf[:,2]]-lv[lf[:,0]]); gn=np.zeros_like(lv)
        for j in range(3): np.add.at(gn,lf[:,j],fn)
        gn/=np.linalg.norm(gn,axis=1,keepdims=True)+1e-20
        nn=Nn[q].astype(float); s=np.einsum('ijk,ik->ij',nn,gn); nn=(nn*(s>-.2)[...,None]).sum(1); l=np.linalg.norm(nn,axis=1,keepdims=True); nn=np.where(l>.3,nn/np.maximum(l,1e-9),gn)      # thin cloth: not the normal of the other side
        return n,nv,lv,lf,nn
    global _one; _one=one; order=sorted(names,key=lambda n:(pt[n].group,-len(hi[n]['V'])))     # same group = same ray scene
    with get_context('fork').Pool(min(PROCS,2)) as ex:
        for n,a_,lv,lf,nn in ex.imap_unordered(_job,order,1): LV[n],LF[n],LN[n]=lv,lf,nn; print('  low',n,a_,'->',len(lf),round(time.time()-t0,1),flush=True)
    at=xatlas.Atlas()
    for n in names: at.add_mesh((LV[n]*pt[n].dens).astype(np.float32),LF[n].astype(np.uint32),LN[n].astype(np.float32))
    co=xatlas.ChartOptions();co.max_iterations=2;co.max_cost=5;co.normal_deviation_weight=1.0; po=xatlas.PackOptions();po.resolution=TX;po.padding=max(2,int(5*TX/2048));po.bruteForce=False;po.max_chart_size=0;po.bilinear=True
    at.generate(co,po); print('  atlas',at.width,at.height,round(at.utilization,2),round(time.time()-t0,1)); S=TX/max(at.width,at.height); D={}
    for i,n in enumerate(names):
        vm,fi,uv=at[i]; uv=uv*([at.width*S,at.height*S] if uv.max()<=1.001 else S); p=LV[n][vm];nn=np.array(LN[n][vm]); nn[~(np.linalg.norm(nn,axis=1)>1e-6)]=[0,0,1]; T=np.zeros_like(p);Bt=np.zeros_like(p)
        a,b,c=(p[fi[:,j]] for j in range(3)); ua,ub,uc=(uv[fi[:,j]] for j in range(3)); d1,d2=ub-ua,uc-ua; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-9,1e-9,det)
        tt=((b-a)*d2[:,1:2]-(c-a)*d1[:,1:2])/det[:,None]; bb=(-(b-a)*d2[:,:1]+(c-a)*d1[:,:1])/det[:,None]; ar=np.abs(det)[:,None]
        for j in range(3): np.add.at(T,fi[:,j],tt*ar); np.add.at(Bt,fi[:,j],bb*ar)
        T-=nn*(T*nn).sum(1,keepdims=True); l=np.linalg.norm(T,axis=1,keepdims=True); al=np.cross(nn,np.where(np.abs(nn[:,:1])<.9,[[1.,0,0]],[[0,1.,0]])); T=np.where(l>1e-9,T/np.maximum(l,1e-9),al); T/=np.linalg.norm(T,axis=1,keepdims=True)
        q=np.sign((np.cross(nn,T)*(-Bt)).sum(1)); q[q==0]=1; D.update({n+'_p':p,n+'_n':nn,n+'_uv':uv/TX,n+'_t':np.c_[T,q],n+'_f':fi})
    np.savez(w+'/low.npz',**D); print('low done: tris',sum(len(LF[n])*(2 if pt[n].mirror else 1) for n in names),round(time.time()-t0,1),'s')
