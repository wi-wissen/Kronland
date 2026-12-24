"""low.py: occlusion, hidden surface removal, decimation, unwrap -> low.npz (and occlusion/curvature in cache)"""
import time,numpy as np,trimesh,xatlas,bpy
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector
import parts as A, body as B, head as H
import variant as VR
t0=time.time(); TX=VR.TX
BUD=dict(skin=3350,lids=300,teeth=60,neck=380,eye=480,ear=330,hair=4100,beard=1300,brow=150,brim=1750,crown=1400,band=200,feather=1250,shirt=1250,laces=110,coat=3150,collar=700,pockets=260,sleeve=1500,cuffs=380,linen=100,hands=2500,sash=480,tails=560,belt=430,brass=980,pouch=400,purse=500,stick=240,knob=400,pants=750,tcuff=320,boots=640,bstrap=240,sole=190)
BUD=VR.BUD or BUD
UVW=dict(skin=2.0,eye=2.6,brow=1.9,beard=1.75,ear=1.4,hair=1.2,neck=.7,brim=.85,crown=.85,band=.9,feather=1.05,hands=1.2,brass=1.35,pants=.75,sole=.8,boots=1.05,bstrap=1.1,shirt=.85,coat=1.0,collar=1.1,sash=.8,stick=.8)
ARMS=('sleeve','cuffs','linen','hands','stick','knob'); HEAD=('skin','lids','teeth','eye','ear','hair','beard','brow','brim','crown','band','feather'); LEGS=('pants','tcuff','boots','bstrap','sole'); LOOSE=('pouch','purse','tails','brass','pockets')
names=[p[0] for p in A.P if p[0] in BUD]
hi={n:dict(np.load('cache/%s.npz'%n)) for n in names}
def both(n):
    V,F=hi[n]['V'],hi[n]['F']
    return (np.vstack([V,V*[-1,1,1]]),np.vstack([F,F[:,::-1]+len(V)])) if n in A.MIRROR else (V,F)
def rays(L):
    off=0;VV=[];FF=[]
    for n in L: v,f=both(n); VV.append(v);FF.append(f+off);off+=len(v)
    return RayMeshIntersector(trimesh.Trimesh(np.vstack(VV),np.vstack(FF),process=False))
R={}
body=[n for n in names if n not in ARMS+HEAD]
if not VR.VAR: R=dict(full=rays(names),arm=rays(ARMS),head=rays(HEAD),body=rays(body),tors=rays([n for n in body if n not in LOOSE]),legs=rays(LEGS))
K=40
def occl(ray,P,Nn):
    u=(np.arange(K)+.5)/K; a=np.arange(K)*2.39996; r=np.sqrt(u); D=np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-u)],1)
    up=np.where(np.abs(Nn[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); T=np.cross(up,Nn);T/=np.linalg.norm(T,axis=1,keepdims=True);Q=np.cross(Nn,T); esc=np.zeros(len(P))
    for d in D: esc+=~ray.intersects_any(P+Nn*.0012,T*d[0]+Q*d[1]+Nn*d[2])
    return esc/K
bpy.ops.wm.read_factory_settings(use_empty=True); at=xatlas.Atlas(); LV={};LF={};LN={}
for n in names:
    V,F,Nn=hi[n]['V'],hi[n]['F'],hi[n]['N']; p=A.fromM(V); x,y,z=p.T; g='arm' if n in ARMS else 'head' if n in HEAD else 'legs' if n in LEGS else 'body' if n in LOOSE else 'tors'
    if VR.VAR: q=np.load('cache/%s_ao.npz'%n); ao,cu,vis,tr=q['ao'],q['cu'],q['vis'],cKDTree(V)
    else:
        ao=occl(R[g],V,Nn); vis=ao>0
        if n=='neck': vis|=y<480
        ao=np.ones(len(V)) if n in('stick','lids') else occl(rays(('stick','knob')),V,Nn) if n=='knob' else .6*ao+.4*np.maximum(occl(R['full'],V,Nn),.3)
        if n=='stick': vis[:]=True                        # the fist may hold it anywhere
        if n=='lids': ex=np.stack([np.abs(x)-42,y-249,z-84],1); vis=(Nn*ex*[np.where(1,1,1),1,1]).sum(1)>-99; vis=np.linalg.norm(ex,axis=1)>28.8; ao[:]=1
        if n=='teeth': vis=(Nn[:,2]>.3)|(Nn[:,1]<-.5); ao[:]=.85
        if n=='skin': vis|=(np.abs(x)<34)&(np.abs(y-H.MLZ(np.abs(x),z))<8)&(z>84)
        if n=='skin':                                     # brows and moustache move: the skin behind them stays and is not black
            fc=(z>25)&(y>182)&(y<366)&(np.abs(H.skin_raw0(x,y,z))<4); vis|=fc; o2=occl(rays(('skin','eye','ear','hair','brim','crown')),V,Nn); ao=np.where(z>20,.45*ao+.55*o2,ao)
        if n=='sleeve': vis&=B.coat_s(x,y,z)>-22
        if n=='coat':                                     # below the belt one single layer, nothing under the pockets (layers would cut through each other in motion)
            s_=B.coat_s(x,y,z); lo_=y>735; vis|=lo_; vis&=~(lo_&(s_<-7)&(B.coat_edge(x,y,z)<-4)); vis&=~(lo_&(B.PKT(B.pk(x,y,z),y)<-13)&(z>-90))
        if n=='pockets': vis&=B.coat_s(x,y,z)>-1
        if n=='shirt': lo_=y>770; vis|=lo_; vis&=~(lo_&(B.shirt_s(x,y,z)<-5)&(y<868)); vis&=~((y>758)&(z<48)); vis&=~((y>742)&(y<793+.13*(z-165)))
        if n=='pants': vis&=y>800
        m=trimesh.Trimesh(V,F,process=False); e=m.edges_unique; cut=(y>742)&(y<793+.13*(z-165)) if n=='shirt' else None
        for _ in range(12 if n=='shirt' else 4):
            v2=vis.copy(); np.logical_or.at(v2,e[:,0],vis[e[:,1]]); np.logical_or.at(v2,e[:,1],vis[e[:,0]]); vis=v2
        if cut is not None: vis&=~cut
        tr=cKDTree(V)
        k=tr.query(V,k=20,workers=2)[1]; h=np.median(np.linalg.norm(V[k[:,-1]]-V,axis=1)); cu=-np.einsum('ij,ij->i',V[k].mean(1)-V,Nn)/h; cu=cu[k].mean(1)
        if n in('hair','skin','ear','neck','hands','brim','crown','sash'): md=np.median(ao[tr.query(V,k=48,workers=2)[1]],1); ao=np.where(ao<md-.12,md,ao)
        np.savez('cache/%s_ao.npz'%n,ao=ao.astype(np.float32),cu=cu.astype(np.float32),vis=vis)
    if VR.VAR=='far' and n=='skin': vis=vis&~((np.abs(x)<34)&(H.skin_raw0(x,y,z)<-3)&(z>60)&(np.abs(y-330)<22))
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
np.savez(VR.LOW,**D); print('tris',sum(len(LF[n])*(2 if n in A.MIRROR else 1) for n in names),round(time.time()-t0,1))
