"""Joints, weights, props and clips for the freshly modelled smith: python rig.py <work dir> (after bake.py and extract.mjs)"""
import sys, os; sys.path[0]=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
import numpy as np, trimesh, smith as sm, moves as mv, bake as bk
from sdf import F, V, step
from anim import Skel
from nelia import flat_tangents
from scipy.spatial.transform import Rotation as Ro
wd=sys.argv[1]
B=lambda b,x,y,z:{'Left'+b:V(x,y,z),'Right'+b:V(-x,y,z)}
J={'Hips':V(0,.74,-.03),'Spine02':V(0,.84,-.03),'Spine01':V(0,.95,-.03),'Spine':V(0,1.05,-.04),'neck':V(0,1.17,-.03),'Head':V(0,1.23,-.02),'cx':0.,'heel':-.150,
 **B('Arm',.195,1.090,-.070),**B('ForeArm',.338,.890,-.125),**B('Hand',.398,.735,-.095),**B('UpLeg',.112,.700,-.015),**B('Leg',.148,.415,-.020),**B('Foot',.190,.125,-.065),**B('ToeBase',.195,.030,.070)}
sm.J=J; sm.CX=0.; sm.JOINTS={k:tuple(J[k+b] for b in('Arm','ForeArm','Hand')) for k in('Left','Right')}; sm.GRIP_L=V(.420,.600,-.040); sm.ANV=V(0,0,.47)
m=list(trimesh.load(wd+'/fresh_raw.glb',process=False).geometry.values())[0]; v=np.array(m.vertices,F); f=np.array(m.faces); n=np.array(m.vertex_normals,F); uv=np.array(m.visual.uv,F).copy(); uv[:,1]=1-uv[:,1]
key=np.unique(np.round(v,5),axis=0,return_inverse=True)[1].reshape(-1); cc=trimesh.graph.connected_component_labels(key[f][:,[0,1,1,2]].reshape(-1,2),key.max()+1)
cnt=np.bincount(cc[key[f[:,0]]],minlength=cc.max()+1); f=f[cnt[cc[key[f[:,0]]]]>6]
rig=sm.make_rig(wd+'/Smith.skel.json'); ix=rig.names.index; W=np.zeros((len(v),len(rig.names)),F); lab=cc[key]
for c in np.unique(lab):
    q=lab==c; p=v[q]; lo,hi=p.min(0),p.max(0); mid=(lo+hi)/2; w=np.zeros((len(p),len(rig.names)),F); wide=hi[0]-lo[0]
    if lo[1]>1.22 or (mid[1]>1.28): w[:,ix('Head')]=1                                              # head, chin tuft
    elif hi[1]>1.29: t=step(1.19,1.25,p[:,1]); w[:,ix('Head')]=t; w[:,ix('Spine')]=1-t               # neck
    elif lo[1]>.98 and wide<.36: w[:,ix('Spine')]=1                                                # scarf, straps, buttons
    elif wide>.8:                                                                                   # shirt with sleeves
        x=np.abs(p[:,0]); ax=np.zeros(len(p))
        for s,sg in mv.SIDES:
            sh,el,wr=sm.JOINTS[s]; u=sm.unit(el-sh); r=(p-sh)@u; d=np.linalg.norm(p-sh-np.clip(r,0,.3)[:,None]*u,axis=1); on=(p[:,0]*sg>0)
            a=step(-.055,.055,(p-sh)@sm.unit([sg*.80,-.25,0])+.004)*np.where(p[:,1]<1.02,step(.205,.225,x),1)*on; e=step(-.045,.03,(p-el)@u)*.35; w[:,ix(s+'Arm')]+=a*(1-e); w[:,ix(s+'ForeArm')]+=a*e; ax+=a
        w+=mv.body_weights(rig.names,J,p,1-ax,np.ones(len(p),F),step)
    elif abs(mid[0])>.27 and hi[1]<.95 and lo[1]>.45:                                               # forearm, glove, hammer
        s='Left' if mid[0]>0 else 'Right'
        if lo[1]>.70: el=J[s+'ForeArm']; b=sm.unit(sm.unit(J[s+'Hand']-el)+sm.unit(el-J[s+'Arm'])); e=step(-.03,.03,(p-el)@b); w[:,ix(s+'Arm')]=1-e; w[:,ix(s+'ForeArm')]=e
        elif hi[1]>.80: h=step(-.028,.028,(p-J[s+'Hand'])@sm.unit(J[s+'Hand']-J[s+'ForeArm'])); w[:,ix(s+'Hand')]=h; w[:,ix(s+'ForeArm')]=1-h
        else: w[:,ix(s+'Hand')]=1
    else: w=mv.body_weights(rig.names,J,p,np.ones(len(p),F),np.full(len(p),float(mid[2]>.09 and lo[1]>.3),F),step)
    W[q]=w
for c in np.unique(lab):
    q=lab==c; lo,hi=v[q].min(0),v[q].max(0)
    if .44<lo[1]<.50 and hi[1]<.70 and lo[2]>.12: v[q,2]+=.007; print('pocket',q.sum())
W/=np.maximum(W.sum(1,keepdims=True),1e-6)
shirt=[c for c in np.unique(lab) if np.ptp(v[lab==c][:,0])>.8][0]; ke=key[f]; e=np.r_[ke[:,:2],ke[:,1:],ke[:,::2]]; e=np.r_[e,e[:,::-1]]; e=e[cc[e[:,0]]==shirt]; K=key.max()+1; A=np.zeros((K,W.shape[1])); A[key]=W; deg=np.maximum(np.bincount(e[:,0],minlength=K),1)[:,None]; pk=np.zeros((K,3)); pk[key]=v; soft=(cc==shirt)*step(.36,.26,np.abs(pk[:,0]))*step(.10,.16,np.abs(pk[:,0])); soft=soft[:,None]
for _ in range(14): A=A*(1-.8*soft)+.8*soft*np.stack([np.bincount(e[:,0],A[e[:,1],i],K) for i in range(A.shape[1])],1)/deg
q=lab==shirt; W[q]=A[key][q]
# trousers below the apron would poke through
c=v[f].mean(1); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-12; cand=np.nonzero((c[:,1]>.47)&(c[:,1]<.76)&(c[:,2]>.0)&(fn[:,2]>.35)&(np.abs(c[:,0])<.20))[0]; cov=lambda p:trimesh_ray.intersects_any(p+[0,0,.004],np.tile([0,0,1.],(len(p),1)))
apr=np.nonzero((c[:,2]>.02)&(c[:,1]>.33)&(c[:,1]<1.05))[0]; lb=lab[f[:,0]]; big=[k for k in np.unique(lb) if v[lab==k][:,1].min()>.33 and v[lab==k][:,1].min()<.36 and v[lab==k][:,1].max()>1.0]; print('apron part',big)
trimesh_ray=trimesh.Trimesh(v,f[np.isin(lb,big)],process=False).ray; cand=cand[~np.isin(lb[cand],big)&(c[cand,2]<.15)]; gone=cand[np.all([cov(v[f[cand]].mean(1)*.2+v[f[cand][:,i]]*.8) for i in range(3)],0)]; f=np.delete(f,gone,0); print('covered',len(gone))
from PIL import Image
tex=np.asarray(Image.open(wd+'/fresh_tex.png').convert('RGB'),F)/255; Q=len(tex)
pm,pc,pn=bk.bake(sm.props(rig),1024,'tris',1.); H=Q+1024; T=np.zeros((H,Q,3),F); N=np.zeros((H,Q,3),F); N[:]=(.5,.5,1); T[:Q]=tex; T[Q:,:1024]=pc/255.; N[Q:,:1024]=pn/255.
mesh=dict(pos=np.r_[v,pm['pos']],nor=np.r_[n,pm['nor']],tan=np.r_[flat_tangents(n),pm['tan']],uv=np.r_[uv*[1,Q/H],pm['uv']*[1024/Q,1024/H]+[0,Q/H]],w=np.r_[W,pm['w']],idx=np.r_[f,pm['idx'].astype(int)+len(v)])
b8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8)
G=V(-.422,.6275,-.0445); ham=dict(T=np.array([-.77,0,.638]),D=np.array([0,-1.,0]),grip=G,reach=.173,half=.108,wr=J['RightHand'],floor=mv.floor_of(v,W,rig.names))
sk=Skel(wd+'/Smith.skel.json'); clips={k:sm.clip(sk,k,ham) for k in('idle','walk','run','carry','cheer','die')}; clips['hammer']=sm.forge(sk,ham)
bk.save(wd+'/fresh',mesh,b8(T),b8(N),rig,clips); print('ok',len(mesh['idx']))
