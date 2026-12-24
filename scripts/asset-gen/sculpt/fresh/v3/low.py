"""low.py: occlusion, hidden surface removal, decimation, unwrap -> low.npz (and occlusion/curvature in cache)"""
import time,numpy as np,trimesh,xatlas,bpy
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector
import parts as A, body as B
t0=time.time(); TX=2048
BUD=dict(skin=3500,neck=420,eye=420,ear=600,beard=3010,brow=300,hair=500,cuff=1650,dome=1200,torso=1250,sleeve=820,forearm=150,gloves=2800,handle=190,hammer=300,apron=1000,pockets=760,belt=360,straps=190,buttons=60,scarf=1520,pants=1880,tcuff=400,boots=900,bstrap=300,sole=240,anvil=250,block=240,tongs=230,hot=12,crate=250)
UVW=dict(skin=2.2,eye=2.6,brow=1.9,beard=1.75,ear=1.5,hair=1.1,cuff=1.15,dome=.85,neck=.8,pants=.85,torso=.95,sleeve=1.1,forearm=.9,sole=.95,boots=1.15,bstrap=1.2,pockets=1.2,apron=1.05,hammer=1.1,gloves=1.05,anvil=.6,block=.4,tongs=.5,hot=.8,crate=.6,buttons=1.3,scarf=.95)
ARMS=('sleeve','forearm','gloves','handle','hammer'); PROP=('anvil','block','tongs','hot'); names=[p[0] for p in A.P]
hi={n:dict(np.load('cache/%s.npz'%n)) for n in names}
def both(n):
    V,F=hi[n]['V'],hi[n]['F']
    return (np.vstack([V,V*[-1,1,1]]),np.vstack([F,F[:,::-1]+len(V)])) if n in A.MIRROR else (V,F)
def rays(L):
    off=0;VV=[];FF=[]
    for n in L: v,f=both(n); VV.append(v);FF.append(f+off);off+=len(v)
    return RayMeshIntersector(trimesh.Trimesh(np.vstack(VV),np.vstack(FF),process=False))
body=[n for n in names if n not in ARMS+PROP+('crate',)]
R=dict(full=rays([n for n in names if n not in PROP+('crate',)]),arm=rays(ARMS),armo=rays(('forearm','gloves')),body=rays(body),tors=rays([n for n in body if n not in('straps','scarf')]),legs=rays(('pants','tcuff','boots','bstrap','sole','belt')),prop=rays(PROP),crate=rays(('crate',)))
K=40
def occl(ray,P,Nn):
    u=(np.arange(K)+.5)/K; a=np.arange(K)*2.39996; r=np.sqrt(u); D=np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-u)],1)
    up=np.where(np.abs(Nn[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); T=np.cross(up,Nn);T/=np.linalg.norm(T,axis=1,keepdims=True);Q=np.cross(Nn,T); esc=np.zeros(len(P))
    for d in D: esc+=~ray.intersects_any(P+Nn*.0012,T*d[0]+Q*d[1]+Nn*d[2])
    return esc/K
bpy.ops.wm.read_factory_settings(use_empty=True); at=xatlas.Atlas(); LV={};LF={};LN={}
for n in names:
    V,F,Nn=hi[n]['V'],hi[n]['F'],hi[n]['N']; g='arm' if n in ARMS else 'prop' if n in PROP else 'crate' if n=='crate' else 'legs' if n in('pants','tcuff','boots','bstrap','sole') else 'body'
    if n=='forearm': g='armo'
    if n in('torso','neck'): g='tors'
    ao=occl(R[g],V,Nn); vis=ao>0
    if n=='neck': vis[:]=True
    if n in('torso','neck'): ao=np.minimum(ao,occl(R['body'],V,Nn)+.0)
    if g in('arm','armo','legs'): ao=.65*ao+.35*np.maximum(occl(R['full'],V,Nn),.35)
    if n=='sleeve': p=A.fromM(V,'b'); vis&=B.torso(*p.T)>-62
    if n=='apron':                                    # below the belt one single layer: no inner side, nothing under the pocket (they would cut through each other in motion)
        p=A.fromM(V,'b'); s_=B.aprons(*p.T); lo_=p[:,1]>700; vis|=lo_; vis&=~(lo_&(s_<1.5)&(B.AP(p[:,0],p[:,1])<-3)); vis&=~(lo_&(B.PM[1](p[:,0],p[:,1])<-13)); ao=np.where(lo_,np.maximum(ao,.55),ao)
    if n=='torso': p=A.fromM(V,'b'); vis&=~((p[:,1]<400)&(np.abs(p[:,0])<104)&(p[:,2]>14))
    if n=='pants': vis&=V[:,1]<(1250-662)*4*A.U
    m=trimesh.Trimesh(V,F,process=False); e=m.edges_unique
    for _ in range(4):
        v2=vis.copy(); np.logical_or.at(v2,e[:,0],vis[e[:,1]]); np.logical_or.at(v2,e[:,1],vis[e[:,0]]); vis=v2
    tr=cKDTree(V)
    k=tr.query(V,k=20,workers=4)[1]; h=np.median(np.linalg.norm(V[k[:,-1]]-V,axis=1)); cu=-np.einsum('ij,ij->i',V[k].mean(1)-V,Nn)/h; cu=cu[k].mean(1)
    if n in('skin','ear','neck','forearm','cuff','dome','scarf'): md=np.median(ao[tr.query(V,k=48,workers=4)[1]],1); ao=np.where(ao<md-.12,md,ao)
    np.savez('cache/%s_ao.npz'%n,ao=ao.astype(np.float32),cu=cu.astype(np.float32))
    F2=F[vis[F].any(1)]; u,inv=np.unique(F2,return_inverse=True); V2=V[u];F2=inv.reshape(-1,3)
    me=bpy.data.meshes.new(n); me.from_pydata(V2.tolist(),[],F2.tolist()); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active=o
    d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,BUD[n]/len(F2)); e2=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e2.calc_loop_triangles()
    lv=np.array([v.co[:] for v in e2.vertices]); lf=np.array([t.vertices[:] for t in e2.loop_triangles])
    a_=np.linalg.norm(np.cross(lv[lf[:,1]]-lv[lf[:,0]],lv[lf[:,2]]-lv[lf[:,0]]),axis=1); lf=lf[a_>1e-11]
    q=tr.query(lv,k=4)[1]; nn=Nn[q].sum(1); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
    LV[n],LF[n],LN[n]=lv,lf,nn; bpy.data.objects.remove(o); at.add_mesh((lv*UVW.get(n,1.)).astype(np.float32),lf.astype(np.uint32),nn.astype(np.float32))
    print(n,len(F2),len(lf),round(time.time()-t0,1),flush=True)
co=xatlas.ChartOptions();co.max_iterations=2;co.max_cost=5;co.normal_deviation_weight=1.0; po=xatlas.PackOptions();po.resolution=TX;po.padding=5;po.bruteForce=False;po.max_chart_size=0;po.bilinear=True
at.generate(co,po); print('atlas',at.width,at.height,at.utilization,round(time.time()-t0,1)); S=TX/max(at.width,at.height); D={}
for i,n in enumerate(names):
    vm,fi,uv=at[i]; uv=uv*([at.width*S,at.height*S] if uv.max()<=1.001 else S)
    p=LV[n][vm];nn=LN[n][vm]; T=np.zeros_like(p);Bt=np.zeros_like(p)
    a,b,c=(p[fi[:,j]] for j in range(3)); ua,ub,uc=(uv[fi[:,j]] for j in range(3)); d1,d2=ub-ua,uc-ua; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-9,1e-9,det)
    tt=((b-a)*d2[:,1:2]-(c-a)*d1[:,1:2])/det[:,None]; bb=(-(b-a)*d2[:,:1]+(c-a)*d1[:,:1])/det[:,None]; ar=np.abs(det)[:,None]
    for j in range(3): np.add.at(T,fi[:,j],tt*ar); np.add.at(Bt,fi[:,j],bb*ar)
    T-=nn*(T*nn).sum(1,keepdims=True); l=np.linalg.norm(T,axis=1,keepdims=True); al=np.cross(nn,np.where(np.abs(nn[:,:1])<.9,[[1.,0,0]],[[0,1.,0]])); T=np.where(l>1e-9,T/np.maximum(l,1e-9),al); T/=np.linalg.norm(T,axis=1,keepdims=True)
    # glTF: v runs down in the image, bitangent = cross(N,T)*w points to +v of the UV set flipped by the +Y convention
    w=np.sign((np.cross(nn,T)*(-Bt)).sum(1)); w[w==0]=1
    D.update({n+'_p':p,n+'_n':nn,n+'_uv':uv/TX,n+'_t':np.c_[T,w],n+'_f':fi})
np.savez('low.npz',**D); print('tris',sum(len(LF[n])*(2 if n in A.MIRROR else 1) for n in names),round(time.time()-t0,1))
