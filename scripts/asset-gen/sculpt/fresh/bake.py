"""Turns the smith's sculpted parts into one low mesh with a painted texture: python bake.py <work dir> [voxel factor]"""
import sys,time,numpy as np,trimesh,xatlas,cv2
from scipy.spatial import cKDTree
from trimesh.ray.ray_pyembree import RayMeshIntersector
import parts as A, bodycol
from sdf import mesh
import bpy
t0=time.time(); OUT=sys.argv[1]; q=float(sys.argv[2]) if len(sys.argv)>2 else 1.05; TX=2048
BUD=dict(skin=3900,neck=260,eye=420,ear=1300,beard=3700,brow=640,hair=600,cuff=1750,dome=1150,shirt=2100,forearm=240,gloves=3200,handle=220,hammer=260,apron=900,pockets=800,belt=360,straps=420,buttons=160,scarf=1900,pants=1900,tcuff=800,boots=1600,bstrap=500,sole=440)
UVW=dict(skin=2.3,eye=2.6,brow=1.8,beard=1.7,ear=1.2,hair=1.1,cuff=1.1,dome=.7,neck=.8,pants=.75,shirt=.8,forearm=.7,sole=.7,pockets=1.1,apron=1.0,hammer=.9)
hi={}
for n,f,c,lo,h,vx,r,sp,s_,s in A.P:
    V,F=mesh(f,lo,h,vx*q); hi[n]=[A.toM(V,s),F]
print('hi',sum(len(m[1]) for m in hi.values()),round(time.time()-t0,1),flush=True)
# occlusion on the high meshes (decimated scene for speed is not needed: embree)
off=0;VV=[];FF=[]
for n in hi: VV.append(hi[n][0]);FF.append(hi[n][1]+off);off+=len(hi[n][0])
g=trimesh.Trimesh(np.vstack(VV),np.vstack(FF),process=False); ray=RayMeshIntersector(g)
rs=np.random.RandomState(1); K=40
def occl(P,Nn,maxd=.5):
    """cosine weighted sky visibility with a distance falloff"""
    u=(np.arange(K)+.5)/K; a=np.arange(K)*2.39996; r=np.sqrt(u); D=np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-u)],1)
    up=np.where(np.abs(Nn[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); T=np.cross(up,Nn);T/=np.linalg.norm(T,axis=1,keepdims=True);B=np.cross(Nn,T)
    acc=np.zeros(len(P)); esc=np.zeros(len(P))
    for d in D:
        w=T*d[0]+B*d[1]+Nn*d[2]; h=ray.intersects_any(P+Nn*.0012,w); esc+=~h
    return esc/K
lowP=[];lowF=[];lowN=[];pid=[];AO={};names=list(hi)
bpy.ops.wm.read_factory_settings(use_empty=True)
for n in names:
    V,F=hi[n]; m=trimesh.Trimesh(V,F,process=False); Nn=np.array(m.vertex_normals)
    ao=occl(V,Nn); AO[n]=ao
    # drop surface that is buried inside other parts (three rings of margin)
    vis=ao>0
    e=m.edges_unique
    for _ in range(4):
        v2=vis.copy(); np.logical_or.at(v2,e[:,0],vis[e[:,1]]); np.logical_or.at(v2,e[:,1],vis[e[:,0]]); vis=v2
    F2=F[vis[F].any(1)]; u,inv=np.unique(F2,return_inverse=True); V2=V[u];F2=inv.reshape(-1,3)
    me=bpy.data.meshes.new(n); me.from_pydata(V2.tolist(),[],F2.tolist()); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o; md=o.modifiers.new('d','DECIMATE'); md.ratio=min(1,BUD[n]/len(F2)); md.use_symmetry=False
    dg=bpy.context.evaluated_depsgraph_get(); e2=o.evaluated_get(dg).to_mesh(); e2.calc_loop_triangles()
    LV=np.array([v.co[:] for v in e2.vertices]); LF=np.array([t.vertices[:] for t in e2.loop_triangles])
    tr=cKDTree(V); k=tr.query(LV,k=4)[1]; NN=Nn[k].sum(1); NN/=np.linalg.norm(NN,axis=1,keepdims=True)+1e-9
    lowF.append(LF+sum(len(p) for p in lowP)); lowP.append(LV); lowN.append(NN); pid.append(np.full(len(LF),names.index(n)))
    if n in('skin','ear','neck','forearm','cuff','dome','scarf'):      # remove isolated occlusion spikes
        md_=np.median(ao[tr.query(V,k=48)[1]],1); AO[n]=np.where(ao<md_-.12,md_,ao)
    hi[n]+= [Nn,tr]; bpy.data.objects.remove(o)
    print(n,len(F2),len(LF),round(time.time()-t0,1),flush=True)
P=np.vstack(lowP);F=np.vstack(lowF);N=np.vstack(lowN);pid=np.concatenate(pid); print('tris',len(F),flush=True)
at=xatlas.Atlas()
for i,n in enumerate(names):
    at.add_mesh((lowP[i]*UVW.get(n,1.)).astype(np.float32),(F[pid==i]-F[pid==i].min()).astype(np.uint32) if 0 else (lowF[i]-sum(len(p) for p in lowP[:i])).astype(np.uint32),lowN[i].astype(np.float32))
co=xatlas.ChartOptions();co.max_iterations=2;co.normal_deviation_weight=1.2; po=xatlas.PackOptions();po.resolution=TX;po.padding=6;po.bilinear=True
at.generate(co,po); print('atlas',at.width,at.height,at.utilization,round(time.time()-t0,1),flush=True)
tex=np.zeros((TX,TX,3),np.float32);cov=np.zeros((TX,TX),bool); OP=[];ON=[];OU=[];OF=[];base=0
S=TX/max(at.width,at.height)
for i,(n,f,c,lo,h,vx,r,sp,s_,s) in enumerate(A.P):
    vm,fi,uv=at[i]; sc=1.0; uv=uv.copy()
    if uv.max()<=1.001: uvp=uv*np.array([at.width,at.height])*S
    else: uvp=uv*S
    pp=lowP[i][vm]; nn=lowN[i][vm]
    OP.append(pp);ON.append(nn);OU.append(uvp/TX);OF.append(fi+base);base+=len(vm)
    PX=[];PP=[];PN=[];IN=[]
    for t in fi:
        a,b,d=uvp[t]; x0,y0=np.floor(np.minimum(np.minimum(a,b),d)-1).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),d)+1).astype(int)
        x0=max(x0,0);y0=max(y0,0);x1=min(x1,TX-1);y1=min(y1,TX-1); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); X=X.ravel();Y=Y.ravel()
        den=(b[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(b[1]-a[1])
        if abs(den)<1e-4: continue
        w1=((X+.5-a[0])*(d[1]-a[1])-(d[0]-a[0])*(Y+.5-a[1]))/den; w2=((b[0]-a[0])*(Y+.5-a[1])-(X+.5-a[0])*(b[1]-a[1]))/den; w0=1-w1-w2
        e=lambda p,q:np.hypot(*(p-q))/abs(den)
        k=(w0>-1.0*e(b,d))&(w1>-1.0*e(a,d))&(w2>-1.0*e(a,b))
        if not k.any(): continue
        W=np.clip(np.stack([w0,w1,w2],1)[k],0,1); W/=W.sum(1,keepdims=True); PX.append(np.stack([Y[k],X[k]],1)); PP.append(W@pp[t]); PN.append(W@nn[t]); IN.append((np.minimum(np.minimum(w0,w1),w2)>=-1e-4)[k])
    PX=np.vstack(PX);PP=np.vstack(PP);PN=np.vstack(PN); od=np.argsort(np.concatenate(IN),kind='stable'); PX,PP,PN=PX[od],PP[od],PN[od]; PN/=np.linalg.norm(PN,axis=1,keepdims=True)+1e-9
    dd,k=hi[n][3].query(PP,k=4); w=1/(dd+1e-6); w/=w.sum(1,keepdims=True)
    HP=(hi[n][0][k]*w[...,None]).sum(1); ao=(AO[n][k]*w).sum(1)
    HP=PP+PN*np.einsum('ij,ij->i',HP-PP,PN)[:,None]       # move to the detailed surface along the normal
    col=np.clip(c(A.fromM(HP,s)),0,255)
    mag=n in('cuff','dome','scarf'); st=.35 if mag else (.45 if n in('skin','ear','eye','neck','forearm') else .62)
    o=np.clip(ao*1.12,0,1)**.8; tint=np.array([.74,.38,.29]) if n in('skin','ear','neck','forearm') else (np.array([.6,.0,.6]) if mag else np.array([.36,.30,.30]))
    if n=='shirt': tint=np.array([.60,.42,.34]); st=.5
    if n=='eye': tint=np.array([.75,.62,.58]);st=.25
    m=1-(1-o)[:,None]*(1-tint)*st*1.5; tex[PX[:,0],PX[:,1]]=col*np.clip(m,0,1); cov[PX[:,0],PX[:,1]]=True
print('baked',round(time.time()-t0,1),flush=True)
from scipy.ndimage import distance_transform_edt
ix=distance_transform_edt(~cov,return_distances=False,return_indices=True); tex=tex[ix[0],ix[1]]
from PIL import Image
im=Image.fromarray(np.clip(tex+.5,0,255).astype(np.uint8)); im.save(OUT+'/fresh_tex.png')
# --- write glb by hand: one mesh, one material
import json,struct,io
OP=np.vstack(OP).astype(np.float32);ON=np.vstack(ON).astype(np.float32);OU=np.vstack(OU).astype(np.float32);OF=np.vstack(OF).astype(np.uint32)
OP[:,1]-=OP[:,1].min(); b=io.BytesIO(); im.save(b,'PNG',optimize=True)
bl=[OP.tobytes(),ON.tobytes(),OU.tobytes(),OF.ravel().tobytes(),b.getvalue()]; bv=[];buf=b''
for k,x in enumerate(bl):
    bv.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(x),**({'target':34962 if k<3 else 34963} if k<4 else {}))); buf+=x+b'\0'*(-len(x)%4)
acc=[dict(bufferView=0,componentType=5126,count=len(OP),type='VEC3',min=OP.min(0).tolist(),max=OP.max(0).tolist()),dict(bufferView=1,componentType=5126,count=len(OP),type='VEC3'),dict(bufferView=2,componentType=5126,count=len(OP),type='VEC2'),dict(bufferView=3,componentType=5125,count=OF.size,type='SCALAR')]
J=dict(asset=dict(version='2.0',generator='smith bake.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='smith')],meshes=[dict(name='smith',primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),indices=3,material=0)])],materials=[dict(name='smith',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.7))],textures=[dict(source=0,sampler=0)],samplers=[dict(magFilter=9729,minFilter=9987)],images=[dict(bufferView=4,mimeType='image/png')],accessors=acc,bufferViews=bv,buffers=[dict(byteLength=len(buf))])
j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
open(OUT+'/fresh_raw.glb','wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+buf)
print('glb',len(OF),'tris',len(OP),'verts',OP.min(0),OP.max(0),round(time.time()-t0,1))
