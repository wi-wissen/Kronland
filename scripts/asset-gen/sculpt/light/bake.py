"""bake.py: textures of the light versions, computed per texel from the master, no renderer needed"""
import numpy as np, numba as nb
from PIL import Image
@nb.njit(cache=True)
def _raster(uv,F,S,pad):
    """triangle and barycentric per texel; pad: also the nearest triangle a little outside"""
    tri=np.full((S,S),-1); bc=np.zeros((S,S,3),np.float32); far=np.full((S,S),1e9,np.float32)
    for t in range(len(F)):
        a,b,c=uv[F[t,0]],uv[F[t,1]],uv[F[t,2]]; d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-9: continue
        la=np.sqrt((b[0]-c[0])**2+(b[1]-c[1])**2);lb=np.sqrt((a[0]-c[0])**2+(a[1]-c[1])**2);lc=np.sqrt((b[0]-a[0])**2+(b[1]-a[1])**2); ad=abs(d)
        for y in range(max(0,int(min(a[1],b[1],c[1])-pad-.5)),min(S,int(max(a[1],b[1],c[1])+pad+1.5))):
            for x in range(max(0,int(min(a[0],b[0],c[0])-pad-.5)),min(S,int(max(a[0],b[0],c[0])+pad+1.5))):
                px=x+.5;py=y+.5; w1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/d; w2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/d; w0=1-w1-w2
                e=max(-w0*ad/la,-w1*ad/lb,-w2*ad/lc,0.)
                if e<=pad and e<far[y,x]: far[y,x]=e;tri[y,x]=t;bc[y,x,0]=w0;bc[y,x,1]=w1;bc[y,x,2]=w2
    return tri,bc,far
def size(a,S): return a if a.shape[0]==S else np.array(Image.fromarray(a).resize((S,S),Image.LANCZOS))
unit=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def frame(m,F,bc): mix=lambda a:np.einsum('nk,nkj->nj',bc,a[F]); n=mix(m['N']); t=mix(m['T'][:,:3]); w=np.sign(m['T'][F[:,0],3])[:,None]; return n,t,np.cross(n,t)*w
def enc(v): return np.clip(np.round((unit(v)*.5+.5)*255),0,255).astype(np.uint8)
def renormal(f,m,nm,S,twin):
    """same UV as the master: per texel the master's normal, written again for the smoothed normals of the light mesh"""
    nm=size(nm,S); fF=f.F[~twin[f.F].any(1)]; mF=m['F'][~twin[m['id'][m['F']]].any(1)]; ta,ba,fa=_raster(f.UV*S,fF,S,4.); tb,bb,fb=_raster(m['UV']*S,mF,S,4.)      # mirrored twins share texels: only one side counts
    k=(ta>=0)&(tb>=0); v=nm[k]/127.5-1; A=dict(N=f.N,T=f.T); n,t,b=frame(A,fF[ta[k]],ba[k]); w=unit(v[:,:1]*t+v[:,1:2]*b+v[:,2:]*n)
    n,t,b=frame(m,mF[tb[k]],bb[k]); M=np.stack([t,b,n],-1); x=np.linalg.solve(M+np.eye(3)*1e-6,w[...,None])[...,0]; x[:,2]=np.maximum(x[:,2],.08); o=nm.copy(); e=enc(x); ok=np.isfinite(x).all(1); q=np.zeros((S,S),bool); q[k]=ok; o[q]=e[ok]; return o
def tangents(P,N,UV,F):
    a,b,c=(P[F[:,j]] for j in range(3)); u=UV[F]; d1,d2=u[:,1]-u[:,0],u[:,2]-u[:,0]; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-12,1e-12,det); T=np.zeros_like(P);B=np.zeros_like(P); t=((b-a)*d2[:,1:]-(c-a)*d1[:,1:])/det[:,None]; bt=(-(b-a)*d2[:,:1]+(c-a)*d1[:,:1])/det[:,None]; w=np.abs(det)[:,None]
    for j in range(3): np.add.at(T,F[:,j],t*w); np.add.at(B,F[:,j],bt*w)
    T-=N*(T*N).sum(1,keepdims=True); l=np.linalg.norm(T,axis=1,keepdims=True); al=np.cross(N,np.where(np.abs(N[:,:1])<.9,[[1.,0,0]],[[0,1.,0]])); T=unit(np.where(l>1e-9,T,al)); s=np.sign((np.cross(N,T)*(-B)).sum(1)); s[s==0]=1; return np.c_[T,s]
def unwrap(P,F,N,w,H,S,q):
    """new atlas; w enlarges places on the texture. Returns mesh and corner -> old corner"""
    import xatlas
    k=np.maximum(w[F].max(1),.05); at=xatlas.Atlas(); order=[]
    for v in np.unique(k): i=np.flatnonzero(k==v); u,j=np.unique(F[i],return_inverse=True); order.append(u); at.add_mesh((P[u]/H*v).astype('f4'),j.reshape(-1,3).astype('u4'),N[u].astype('f4'))
    co=xatlas.ChartOptions(); co.max_iterations=4; co.max_cost=q.get('chart_cost',6.); co.normal_deviation_weight=q.get('chart_normal',.6); co.normal_seam_weight=.5; po=xatlas.PackOptions(); po.resolution=S; po.padding=4; po.bruteForce=True; po.bilinear=True; at.generate(co,po); V=[];U=[];FF=[];n=0; W_=max(at.width,at.height)
    for i,u in enumerate(order): vm,fi,uv=at[i]; uv=uv*[at.width/W_,at.height/W_] if uv.max()<=1.001 else uv/W_; V.append(u[vm]);U.append(uv);FF.append(fi.astype(int)+n);n+=len(vm)
    V=np.concatenate(V);U=np.concatenate(U);FF=np.concatenate(FF); m=dict(P=P[V],N=N[V],UV=U,F=FF); m['T']=tangents(m['P'],m['N'],U,FF); return m,V
def project(f,m,H,S,SH,group,hits,C,seen):
    """colour and normal per texel: ray from outside onto the master; only shells of the same group are hit"""
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    SS=S*2; tri,bc,_=_raster(m['UV']*SS,m['F'],SS,7.); k=tri>=0; F=m['F'][tri[k]]; b=bc[k]; bcl=np.clip(b,0,1); bcl/=bcl.sum(1,keepdims=True); p=np.einsum('nk,nkj->nj',bcl,m['P'][F]); n,t,bt=frame(m,F,bcl); un=unit(n); col=np.array(f.image('color')); nm=np.array(f.image('normal')); out=np.zeros((k.sum(),3)); wn=n.copy(); done=np.zeros(len(p),bool)
    tg=group[F[:,0]]
    for g in np.unique(tg):
        ft=np.flatnonzero(np.isin(SH[f.F[:,0]],hits[g])&seen); ft=ft if len(ft) else np.flatnonzero(np.isin(SH[f.F[:,0]],hits[g])); r=RayMeshIntersector(trimesh.Trimesh(f.P,f.F[ft],process=False)); idx=np.flatnonzero(tg==g); reach=C['far'].get('reach',.02)*H
        for lift,sg in((reach,-1),(reach*2.5,-1),(0,1)):
            i=idx[~done[idx]]
            if not len(i): break
            o=p[i]+un[i]*lift; loc,ri,ti=r.intersects_location(o,sg*un[i],multiple_hits=False)
            if not len(ri): continue
            d=np.linalg.norm(loc-p[i][ri],axis=1); ff=ft[ti]; fn=np.cross(f.P[f.F[ff,1]]-f.P[f.F[ff,0]],f.P[f.F[ff,2]]-f.P[f.F[ff,0]]); ok=(d<reach*(2.6 if lift>reach else 1.6))&((fn*un[i][ri]).sum(1)>0); hit(f,loc[ok],ff[ok],i[ri[ok]],out,wn,col,nm); done[i[ri[ok]]]=True
        i=idx[~done[idx]]
        if len(i):                                                             # nothing hit: nearest corner of the group
            from scipy.spatial import cKDTree
            v=np.unique(f.F[ft]); j=v[cKDTree(f.P[v]).query(p[i])[1]]; uv=np.clip((f.UV[j]*col.shape[0]).astype(int),0,col.shape[0]-1); out[i]=col[uv[:,1],uv[:,0]]   # normal stays that of the light mesh
    M=np.stack([t,bt,n],-1); x=np.linalg.solve(M+np.eye(3)*1e-6,unit(wn)[...,None])[...,0]; x[:,2]=np.maximum(x[:,2],.15); x=unit(x); a=np.zeros((SS,SS,3)); c=np.zeros((SS,SS,3)); a[k]=x; c[k]=out; w=k.astype(float); dn=lambda z:z.reshape(S,2,S,2,*z.shape[2:]).sum((1,3)); ws=dn(w)[...,None]; c=dn(c)/np.maximum(ws,1); a=dn(a)/np.maximum(ws,1); hole=ws[...,0]==0; a[hole]=[0,0,1]
    from scipy.ndimage import distance_transform_edt
    j=distance_transform_edt(hole,return_distances=False,return_indices=True); c=c[j[0],j[1]]; return np.clip(np.round(c),0,255).astype(np.uint8),enc(a)
def hit(f,loc,tri,i,out,wn,col,nm):
    import trimesh
    F=f.F[tri]; b=np.nan_to_num(trimesh.triangles.points_to_barycentric(f.P[F],loc)); b=np.clip(b,0,1); b/=np.maximum(b.sum(1,keepdims=True),1e-9); uv=np.einsum('nk,nkj->nj',b,f.UV[F])*col.shape[0]-.5; n,t,bt=frame(dict(N=f.N,T=f.T),F,b)
    from scipy.ndimage import map_coordinates
    s=lambda im:np.stack([map_coordinates(im[...,c].astype('f4'),[uv[:,1],uv[:,0]],order=1,mode='nearest') for c in range(3)],1)
    out[i]=s(col); v=s(nm)/127.5-1; wn[i]=v[:,:1]*t+v[:,1:2]*bt+v[:,2:]*n
