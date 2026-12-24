"""far.py: the small model. Closed hulls (head, body, arms, legs) from the united distance fields instead of thinned out layers;
colour and normals are taken from the finished master, weights too."""
import os; os.environ['VAR']='far'
import sys,time,json,numpy as np,trimesh,xatlas,bpy,cv2
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
from PIL import Image
import variant as VR; VR.LOW='low.npz'
from rig import *
from sdf import mesh,smax,smin,chain
from trimesh.ray.ray_pyembree import RayMeshIntersector
t0=time.time(); TX=1024; H=HD; P={p[0]:p for p in A.P}
def solid_body(x,y,z):
    a=smax(B.shirt_s(x,y,z)+3,smax(400-y,y-760,2),3); op=np.where(z>20,B.OP(y)-np.abs(x)-3,-50.); b=smax(smax(B.coat_s(x,y,z)+4.5,op,2),smax(405-y,y-B.hem(z)+8,2),3); c=smax(B.coat_s(x,y,z)+4.5,smax(smax(700-y,y-B.hem(z)+8,2),z-70,4),3); return np.minimum(np.minimum(a,b),c)
def solid_arm(x,y,z): a=np.abs(x); return chain(a,y,z,[(140,466,-60,54),(178,505,-70,60),(220,562,-82,60),(252,612,-90,66),(290,700,-62,58),(298,718,-56,50)])[0]
def solid_leg(x,y,z): u,w,t=B.tcloc(x,y,z); return smax(B.ell2(u,w,72,76,2.2)*.95,np.abs(t)-34,3)
def un(names,*extra):
    fs=[P[n][1] for n in names]+list(extra)
    def f(x,y,z):
        d=None
        for g_ in fs: v=g_(x,y,z); d=v if d is None else np.minimum(d,v)
        return d
    return f
def closed(f,lo,hi,vx,r):
    """like sdf.mesh, but gaps narrower than 2r and all inner hollows are filled"""
    if not r: return mesh(f,lo,hi,vx)
    from scipy.ndimage import binary_fill_holes,gaussian_filter
    from skimage.measure import marching_cubes
    lo=np.array(lo,float); B_=8; n=np.ceil((np.array(hi)-lo)/vx/B_).astype(int); g_=[lo[i]+(np.arange(n[i])+.5)*B_*vx for i in range(3)]; X,Y,Z=np.meshgrid(*g_,indexing='ij'); d=f(X.ravel(),Y.ravel(),Z.ravel()).reshape(X.shape); vol=np.repeat(np.repeat(np.repeat(d,B_,0),B_,1),B_,2)<0
    idx=np.argwhere(np.abs(d)<2*B_*vx*.87+vx); of=np.stack(np.meshgrid(*[np.arange(B_)]*3,indexing='ij'),-1).reshape(-1,3)
    for s in range(0,len(idx),2000): I_=(idx[s:s+2000,None]*B_+of[None]).reshape(-1,3); Q_=lo+(I_+.5)*vx; vol[I_[:,0],I_[:,1],I_[:,2]]=f(*Q_.T)<0
    pd=int(r/vx)+3; vol=np.pad(vol,pd); e=distance_transform_edt(distance_transform_edt(~vol)*vx<=r)*vx; vol=binary_fill_holes(vol|(e>r)); V,F,_,_=marching_cubes(gaussian_filter(vol.astype(np.float32),.9),.5); return lo+(V-pd+.5)*vx,F
SF=float(os.environ.get('SF',1)); G=dict(
 head=(('skin','eye','ear','hair','beard','brow','brim','crown','band'),(),(-205,50,-225),(240,450,220),2.0,700),
 body=(('coat','collar','shirt','sash','belt','pouch','purse','pockets','tails','neck'),(solid_body,),(-270,350,-225),(290,1055,220),2.2,610),
 arms=(('sleeve','cuffs','linen','hands'),(solid_arm,),(-395,390,-180),(395,910,50),2.0,400),
 legs=(('pants','tcuff','boots','sole'),(solid_leg,),(-275,790,-150),(275,1260,140),2.2,240),
 feather=(('feather',),(),(-350,0,-330),(-60,300,70),1.2,84), stick=(('stick','knob'),(),(-190,760,-435),(485,855,140),1.3,56))
M=asm.assemble(); J,w=weights(M); nm=np.array(asm.NAMES)[M['id']]
# dense samples of the master surface: colour, world normal, weights
rs=np.random.RandomState(1); f=M['f']; tri=M['p'][f]; ar=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1); N=2200000; k=np.sort(rs.choice(len(f),N,p=ar/ar.sum())); r1=np.sqrt(rs.rand(N)); r2=rs.rand(N); bc=np.stack([1-r1,r1*(1-r2),r1*r2],1); I=lambda a:np.einsum('ij,ijk->ik',bc,a[f[k]])
SP,SN,ST=I(M['p']),I(M['n']),I(M['t'][:,:3]); SN/=np.linalg.norm(SN,axis=1,keepdims=True); ST-=SN*(ST*SN).sum(1,keepdims=True); ST/=np.linalg.norm(ST,axis=1,keepdims=True)+1e-9; SB=np.cross(SN,ST)*M['t'][f[k][:,0],3:4]; uv=np.clip((I(M['uv'])*2048).astype(int),0,2047)
C=np.asarray(Image.open('tex_color.png').convert('RGB'),float); CI=cv2.GaussianBlur(C,(0,0),.8); C=CI[uv[:,1],uv[:,0]]; NI=cv2.GaussianBlur(np.asarray(Image.open('tex_normal.png').convert('RGB'),float),(0,0),.8)/127.5-1; Q=NI[uv[:,1],uv[:,0]]; Q[:,:2]*=.8; WN=ST*Q[:,:1]+SB*Q[:,1:2]+SN*Q[:,2:]; WN/=np.linalg.norm(WN,axis=1,keepdims=True); SM=nm[f[k][:,0]]
bpy.ops.wm.read_factory_settings(use_empty=True); at=xatlas.Atlas(); L=[]
D40=(lambda u,a:np.stack([np.sqrt(1-u*u)*np.cos(a),u,np.sqrt(1-u*u)*np.sin(a)],1))(np.linspace(-.95,.95,48),np.arange(48)*2.39996)
for n,(names,ex,lo,hi,vx,bud) in G.items():
    cf='cache/far_%s.npz'%n
    if os.path.exists(cf) and n not in os.environ.get('REDO','').split(): q=np.load(cf); V,F=q['V'],q['F']
    else:
        V,F=closed(un(names,*ex),lo,hi,vx,dict(head=0,body=9,arms=6,legs=6).get(n,0)); V=A.toM(V)                              # closed hulls: only what is not seen at all goes (whole pieces)
        cc=trimesh.graph.connected_component_labels(np.vstack([F[:,[0,1]],F[:,[1,2]]]),node_count=len(V)); m=trimesh.Trimesh(V,F,process=False); ray=RayMeshIntersector(m); NN=m.vertex_normals; keep=np.zeros(cc.max()+1,bool); big=np.bincount(cc)>.004*len(V)
        for c_ in np.where(big)[0]:
            q=np.where(cc==c_)[0]; q=q[::max(1,len(q)//400)]
            keep[c_]=n in('feather','stick') or any((~ray.intersects_any(V[q]+NN[q]*.002,np.tile(d,(len(q),1)))&(NN[q]@d>.05)).mean()>.02 for d in D40)
        F=F[keep[cc[F[:,0]]]]; u,i=np.unique(F,return_inverse=True); V=V[u];F=i.reshape(-1,3); np.savez(cf,V=V,F=F); print(n,'pieces',int(keep.sum()))
    if n=='body':                                                                      # the closing filled the room between coat and legs: take that skin away, the legs show again
        s_=np.isin(SM,names); fl_=(cKDTree(SP[s_]).query(V,workers=2)[0]>.010)&(V[:,1]<.60); F=F[~fl_[F].any(1)]; cc=trimesh.graph.connected_component_labels(np.vstack([F[:,[0,1]],F[:,[1,2]]]),node_count=len(V)); b=np.bincount(cc[F[:,0]]); F=F[b[cc[F[:,0]]]>.02*b.max()]; u,i=np.unique(F,return_inverse=True); V=V[u];F=i.reshape(-1,3)
    me=bpy.data.meshes.new(n); me.from_pydata(V.tolist(),[],F.tolist()); o=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(o); d=o.modifiers.new('d','DECIMATE'); d.ratio=bud/len(F); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    lv=np.array([v.co[:] for v in e.vertices]); lf=np.array([t.vertices[:] for t in e.loop_triangles]); tm=trimesh.Trimesh(lv,lf,process=False); ln=np.array(tm.vertex_normals); L.append((n,names,lv,lf,ln)); at.add_mesh((lv*(1.7 if n=='head' else 1.)).astype(np.float32),lf.astype(np.uint32),ln.astype(np.float32)); print(n,len(F),len(lf),round(time.time()-t0),flush=True)
co=xatlas.ChartOptions();co.max_iterations=3;co.max_cost=9.;co.normal_deviation_weight=.8;po=xatlas.PackOptions();po.resolution=TX;po.padding=3;po.bilinear=True; at.generate(co,po); S=TX/max(at.width,at.height)
col=np.zeros((TX,TX,3));nor=np.zeros((TX,TX,3));cov=np.zeros((TX,TX),bool); O=dict(p=[],n=[],uv=[],t=[],f=[]); JJ=[];WW=[];off=0
for i,(n,names,lv,lf,ln) in enumerate(L):
    vm,fi,uv=at[i]; uv=uv*([at.width*S,at.height*S] if uv.max()<=1.001 else S); p,nn=lv[vm],ln[vm]; s=np.isin(SM,names); sp,sn,sc,sw=SP[s],SN[s],C[s],WN[s]; ki=k[s]; tr=cKDTree(sp)
    def far_off(X): return (tr.query(X,workers=2)[0]>.012)&(n=='body')&(X[:,1]<.62)          # filling between coat and legs
    def near(X,Nx,kk=12): d,j=tr.query(X,k=kk,workers=2); dot=(sn[j]*Nx[:,None]).sum(-1); c=d+np.where(dot>.25,0,.03 if n!='feather' else .008); b=c.argmin(1); return j[np.arange(len(X)),b]
    a,b,c=(p[fi[:,j]] for j in range(3)); ua,ub,uc=(uv[fi[:,j]] for j in range(3)); d1,d2=ub-ua,uc-ua; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-9,1e-9,det); tt=((b-a)*d2[:,1:2]-(c-a)*d1[:,1:2])/det[:,None]; bb=(-(b-a)*d2[:,:1]+(c-a)*d1[:,:1])/det[:,None]; T=np.zeros_like(p);Bt=np.zeros_like(p)
    for j in range(3): np.add.at(T,fi[:,j],tt*np.abs(det)[:,None]); np.add.at(Bt,fi[:,j],bb*np.abs(det)[:,None])
    T-=nn*(T*nn).sum(1,keepdims=True); l=np.linalg.norm(T,axis=1,keepdims=True); al=np.cross(nn,np.where(np.abs(nn[:,:1])<.9,[[1.,0,0]],[[0,1.,0]])); T=np.where(l>1e-9,T/np.maximum(l,1e-9),al); T/=np.linalg.norm(T,axis=1,keepdims=True); wt=np.sign((np.cross(nn,T)*(-Bt)).sum(1)); wt[wt==0]=1
    PX=[];FI=[];W_=[]
    for j,t in enumerate(fi):
        q=uv[t]; x0,y0=np.maximum(np.floor(q.min(0)-1).astype(int),0); x1,y1=np.minimum(np.ceil(q.max(0)+1).astype(int),TX-1); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); X=X.ravel();Y=Y.ravel(); a_,b_,d_=q; den=(b_[0]-a_[0])*(d_[1]-a_[1])-(d_[0]-a_[0])*(b_[1]-a_[1])
        if abs(den)<1e-4: continue
        w1=((X+.5-a_[0])*(d_[1]-a_[1])-(d_[0]-a_[0])*(Y+.5-a_[1]))/den; w2=((b_[0]-a_[0])*(Y+.5-a_[1])-(X+.5-a_[0])*(b_[1]-a_[1]))/den; W3=np.stack([1-w1-w2,w1,w2],1); ok=W3.min(1)>-.12
        if ok.any(): z_=np.clip(W3[ok],0,1); PX.append(np.stack([Y[ok],X[ok]],1)); W_.append(z_/z_.sum(1,keepdims=True)); FI.append(np.full(ok.sum(),j))
    PX,W_,FI=np.vstack(PX),np.vstack(W_),np.concatenate(FI); I3=lambda a:np.einsum('ij,ijk->ik',W_,a[fi[FI]]); XP,XN,XT=I3(p),I3(nn),I3(T); XN/=np.linalg.norm(XN,axis=1,keepdims=True)+1e-9; XT-=XN*(XT*XN).sum(1,keepdims=True); XT/=np.linalg.norm(XT,axis=1,keepdims=True)+1e-9; XB=np.cross(XN,XT)*wt[fi[FI][:,0]][:,None]
    h=dict(head=.026,feather=.008,stick=.006).get(n,.016); gf_=np.where(np.isin(nm[f[:,0]],names))[0]; ry=RayMeshIntersector(trimesh.Trimesh(M['p'],f[gf_],process=False)); HT=np.full(len(XP),-1); loc=np.zeros_like(XP); HP_=XP+XN*h      # from outside onto the master: the first thing hit is what one sees
    lc,ri,ti=ry.intersects_location(HP_,-XN,multiple_hits=False); dh=np.linalg.norm(lc-HP_[ri],axis=1); fn=np.cross(tri[gf_[ti]][:,1]-tri[gf_[ti]][:,0],tri[gf_[ti]][:,2]-tri[gf_[ti]][:,0]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12; g2=(dh<2.2*h)&((fn*XN[ri]).sum(1)>.05)&(dh>1e-5); HT[ri[g2]]=gf_[ti[g2]]; loc[ri[g2]]=lc[g2]
    j=near(XP,XN); cc=sc[j].copy(); q=sw[j].copy(); sj=sn[j].copy(); hh=np.where(HT>=0)[0]; v3=M['p'][f[HT[hh]]]; b3=trimesh.triangles.points_to_barycentric(v3,loc[hh]); b3=np.clip(np.nan_to_num(b3,nan=1/3.),0,1); b3/=b3.sum(1,keepdims=True); I4=lambda a:np.einsum('ij,ijk->ik',b3,a[f[HT[hh]]]); u4=np.clip((I4(M['uv'])*2048).astype(int),0,2047); cc[hh]=CI[u4[:,1],u4[:,0]]; n4=I4(M['n']); n4/=np.linalg.norm(n4,axis=1,keepdims=True); t4=I4(M['t'][:,:3]); t4-=n4*(t4*n4).sum(1,keepdims=True); t4/=np.linalg.norm(t4,axis=1,keepdims=True)+1e-9; q4=NI[u4[:,1],u4[:,0]]; w4=t4*q4[:,:1]+np.cross(n4,t4)*M['t'][f[HT[hh]][:,0],3:4]*q4[:,1:2]+n4*q4[:,2:]; q[hh]=w4/np.linalg.norm(w4,axis=1,keepdims=True); sj[hh]=n4; fo=far_off(XP)&(HT<0); cc[fo]=[52,34,26]; q[fo]=XN[fo]; sj[fo]=XN[fo]; q=np.where(((sj*XN).sum(1)<.1)[:,None],XN if n!='feather' else -q,q); ts=np.stack([(q*XT).sum(1),(q*XB).sum(1),np.maximum((q*XN).sum(1),.25)],1); ts/=np.linalg.norm(ts,axis=1,keepdims=True)
    if n=='feather': ts[:]=[0,0,1]; cc=sc[tr.query(XP,workers=2)[1]]
    col[PX[:,0],PX[:,1]]=cc; nor[PX[:,0],PX[:,1]]=ts; cov[PX[:,0],PX[:,1]]=True
    jv=near(p,nn); fv=f[ki[jv]]; dv=np.linalg.norm(M['p'][fv]-p[:,None],axis=-1); vj=fv[np.arange(len(p)),dv.argmin(1)]; Jv,wv=J[vj].copy(),w[vj].copy(); fo=far_off(p); Jv[fo]=[ix['hips'],0,0,0]; wv[fo]=[1,0,0,0]; JJ.append(Jv); WW.append(wv)
    O['p'].append(p);O['n'].append(nn);O['uv'].append(uv/TX);O['t'].append(np.c_[T,wt]);O['f'].append(fi+off); off+=len(p); print('baked',n,round(time.time()-t0),flush=True)
ii=distance_transform_edt(~cov,return_distances=False,return_indices=True); col=col[ii[0],ii[1]];nor=nor[ii[0],ii[1]]; Image.fromarray(np.clip(col+.5,0,255).astype(np.uint8)).save('tex_far_color.png'); Image.fromarray(np.clip(nor*127.5+127.5,0,255).astype(np.uint8)).save('tex_far_normal.png')
O={a:np.concatenate(b) for a,b in O.items()}
# seams share position and weights
import clips; clips.write_variant('raw_far.glb',O,np.concatenate(JJ),np.concatenate(WW))
os.environ['FULLSKEL']='1'; clips.write_variant('raw_far_full.glb',O,np.concatenate(JJ),np.concatenate(WW))
