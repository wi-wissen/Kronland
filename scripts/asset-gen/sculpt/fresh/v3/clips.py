"""clips.py: the motion itself"""
from rig import *
import library3 as L3, cloth
sn=lambda a:np.sin(2*np.pi*a); cs=lambda a:np.cos(2*np.pi*a)
D0=V3(B.D_[0],0,B.D_[2]); GR=V3(B.G[0],g(B.G[1]),B.G[2]); GL_=V3(327,g(806),-34)
def key(ts,vs): return PchipInterpolator(ts,vs,axis=0)
def two(a0,b0,a1,b1): return frame(a1,b1)@frame(a0,b0).T
def pose_idle(t):
    p=Pose(); b=sn(2*t-.05); w=sn(t); br=.5+.5*b                          # two breaths, one weight shift
    trunk(p,(9*w,-6-1.2*b-1.5*abs(w),0),E(0,1.6*w,-1.1*w),E(1+.5*b,0,.9*w),E(-1.6*b,-1*w,.7*w),E(1.5-1.0*b,13*sn(t-.12)+4*sn(2*t-.1),1.2*w),(2.2*br,0),(2.2*br,0))
    for s,q in(('R',-1),('L',1)): a,R,k=foot(q,129,-46,0); leg(p,s,a,R,k)
    arm_fk(p,'R',4+1.5*sn(t-.1),-15-1*br,24+2*b,32,(0,0,0)); arm_fk(p,'L',3-1.5*sn(t-.1),-13-1*br,20+2*b,-8)
    return finish(p)
W=dict(st=.62,S=345.,x=108,yaw=8,z0=-18,lift=20,sk=.85,vo=.6,vi=.8,phi=key([0,.13,.2,.55,.8,1],[-17,-2,0,0,14,36]),swphi=key([0,.2,.5,.8,1],[36,40,12,-14,-17]))
def pose_walk(t,carry=False):
    p=Pose(); G=dict(W); 
    if carry: G.update(S=250.,x=118,st=.66,lift=14,phi=key([0,.13,.2,.6,.85,1],[-12,-1,0,0,9,25]),swphi=key([0,.2,.5,.8,1],[25,28,8,-9,-12]))
    y=-14 if not carry else -15; am=1 if not carry else .8
    bob=-cs(2*t-.08)*6.5*am; sway=-11*am*sn(t+.02)                         # right foot strikes at t=0, left at .5
    trunk(p,(sway,y+bob,0),E(3 if not carry else -1,-6*am*cs(t),1.8*am*sn(t+.02)),E(2 if not carry else -4.5,3.5*am*cs(t),-1.2*am*sn(t)),E(1.0+.8*cs(2*t) if not carry else -4,6.5*am*cs(t-.02),-1.3*am*sn(t)),(E(1.+2.4*cs(2*t-.12),-4.*cs(t-.06),1.8*sn(t-.06)) if carry else E(2+.8*cs(2*t-.12),1.*cs(t),0)),(1.2*cs(2*t),0),(1.2*cs(2*t),0))
    for s,q,o in(('R',-1,0),('L',1,.5)): leg(p,s,*gait(q,t+o,G))
    if carry: return carry_arms(p,t)
    a=cs(t-.03); arm_fk(p,'R',2-15*a,-14,26-6*cs(t-.1),34); arm_fk(p,'L',3+19*a,-10,24+9*cs(t-.1),-10)      # opposite arm swings forward
    return finish(p)
def carry_arms(p,t):
    c=p.R[ix['chest']]; Rc=E(-3,2.5*cs(t),0); base=p.P[ix['chest']]+c@V3(0,-126,0); pos=V3(base[0]*.6,base[1]+2.0*cs(2*t-.2),0)+V3(0,0,p.P[ix['chest']][2]+240)
    Cg=(Rc,pos)
    for s,q,an,ax in(('R',-1,GR,D0),('L',1,GL_,V3(0,0,1))):
        tgt=pos+Rc@V3(q*137,18,0); Rh=two(ax,V3(0,1,0),Rc@V3(0,0,1),Rc@V3(q*.35,1,-.3)); arm_ik(p,s,Rh,an,tgt,V3(q*.9,-.35,-.8))
    return finish(p,0.,0.,1.,Cg)
RUNV=98.                                                                   # ground speed of the shared run on these legs, px per frame
# hammer: contact at frame HF of HN
HN=42; HF=29
IMP=dict(h=n_(V3(.86,0,.51)),c=V3(-8,g(B.FACE-12)+82,B.AC[2])); UP=dict(h=n_(V3(.12,.80,-.58)),f=V3(-222,1185,18))
FACEDN=V3(0,-1,0); HCv=V3(B.HC[0],g(B.HC[1]),B.HC[2])
RI=two(D0,FACEDN,IMP['h'],FACEDN); RU=two(D0,FACEDN,UP['h'],V3(.12,.5,.85)); FI=IMP['c']-RI@(HCv-GR)
_s=PchipInterpolator([0,3,7,11,16,20],[.88,.76,.47,.17,.02,0])          # lifting
def S_(f):
    f=f%HN
    if f<20: return float(_s(f))
    if f<=HF: return ((f-20)/(HF-20.))**2.1
    return float(PchipInterpolator([HF,HF+1.,HF+3,HF+5,HF+8,HN],[1,1,.965,.985,.96,.88])(f))
def pose_hammer(t):
    f=(t*HN)%HN; s=S_(f); w=S_(f-1.5); p=Pose()                              # w: body leads/lags a little
    hit=np.exp(-((f-HF-1.5)/2.2)**2)
    trunk(p,(-10+14*s,-15-9*s-5*hit,-18+10*s),E(3+3*s,-8+12*s,0),E(1+12*s,-6+10*s,2.5-2.5*s),E(-3+16*s+1.5*hit,-13+19*s,2-2*s),E(20+9*s+1.5*hit,3-3*s,0),(15-15*s,0),(0,8))
    for q,x,z,yw,si in((-1,140,-66,0,'R'),(1,134,-16,4,'L')): a,R,k=foot(q,x,z,0,yw); leg(p,si,a,R,k)
    o=s**1.35 if s>0 else 0; r=Rot.from_matrix(RU.T@RI).as_rotvec(); Rh=RU@Rot.from_rotvec(r*o).as_matrix()
    c=V3(-285,1060,330); Q=(1-s)**2*UP['f']+2*s*(1-s)*c+s*s*FI; arm_ik(p,'R',Rh,GR,Q,n_(V3(-1,.15,.15)*(1-s)+V3(-1,-.55,-.45)*s))
    td=V3(B.TD[0],-B.TD[1],B.TD[2]); Rl=two(V3(0,0,1),V3(0,1,0),td,V3(60,100,-140)); arm_ik(p,'L',Rl,GL_,V3(B.TA[0],g(B.TA[1]),B.TA[2]),V3(1,-.5,-.5))
    return finish(p,1.,1.)
WALKV=12.3; HANG=lambda u:V3(-.30,-.40,.87)                     # ground speed of the shared walk; hammer hanging from the fist
CL=dict(idle=(None,235),walk=(None,125),run=(None,21),carry=(lambda t:pose_walk(t,True),36),cheer=(None,207),hammer=(pose_hammer,HN))
STR=dict(walk=WALKV*125,carry=250.,run=RUNV*21)
# ------------------------------------------------ apron: every column is pushed forward by the legs behind it
def skinned(M,J,w,ps):
    p=M['p']/K; R=np.array(ps.R)*ps.S[:,None,None]; o=np.zeros_like(p)
    for k in range(4): j=J[:,k]; o+=w[:,k:k+1]*(np.einsum('ijk,ik->ij',R[j],p-BP[j])+ps.P[j])
    return o
INFO={}
def poses(n):
    f,N=CL[n]
    if n=='run': ps,INFO[n]=L3.play('run',speed=RUNV,hip_dy=-8.,prefer=lambda u:V3(-.12,.75,.65)); return ps
    if n=='walk': ps,INFO[n]=L3.play('walk',speed=WALKV,thr=.03,loop=0,prefer=HANG,grip=.45,press=22.); return ps
    if n=='idle': ps,INFO[n]=L3.play('idle',loop=1.,amount=.4,prefer=HANG,grip=.45,press=22.); return ps
    if n=='cheer': ps,INFO[n]=L3.play('cheer'); return ps
    ps=[f(i/N) for i in range(N)]; ps.append(ps[0]); return ps
def build(M,J,w,names=None):
    out={}
    for n in CL:
        if names and n not in names: continue
        ps=poses(n); note=cloth.drape(ps,n); out[n]=ps; print(n,'reach miss px %.1f'%max(p.miss for p in ps),note,flush=True)
    return out
def tracks(ps):
    T=len(ps); R=np.zeros((T,NB,4));Tr=np.zeros((T,NB,3));S=np.ones((T,NB,3))
    for t,p in enumerate(ps):
        for b in range(NB):
            a=BA[b]; Rp=p.R[a] if a>=0 else np.eye(3); Pp=p.P[a] if a>=0 else 0; R[t,b]=Rot.from_matrix(Rp.T@p.R[b]).as_quat(); Tr[t,b]=Rp.T@(p.P[b]-Pp)*K; S[t,b]=p.S[b]
            if t and R[t,b]@R[t-1,b]<0: R[t,b]*=-1
    return np.arange(T)/30.,R,Tr,S
def clear(M,J,w,ps,mar=13.,rounds=4):
    """move the apron bones forward until the skinned apron clears the skinned trousers (also between the vertices)"""
    import trimesh
    from scipy.ndimage import maximum_filter1d,gaussian_filter1d
    nm=np.array(asm.NAMES)[M['id']]; f=M['f']; ap=(nm=='apron')|((nm=='pockets')&(M['p'][:,1]/K<g(700))); fa=f[ap[f].all(1)]; lg=np.isin(nm,('pants','tcuff')); fl=f[lg[f].all(1)]; lv=np.where(lg)[0]; W=np.zeros((len(nm),NB)); np.add.at(W,(np.arange(len(nm))[:,None],J),w); ab=np.array([ix['apron_%d%d'%(a,b)] for a in range(1,5) for b in range(5)]); N=len(ps)-1; tot=np.zeros((N,20))
    for it in range(rounds):
        D=np.zeros((N,20))
        for n in range(N):
            Y=skinned(M,J,w,ps[n]); z=ps[n].R[ix['hips']][:,2]; X=np.vstack([Y[lv],Y[fl].mean(1)]); X=X+z*mar; t=trimesh.Trimesh(Y,fa,process=False); loc,ri,ti=t.ray.intersects_location(X,np.tile(-z,(len(X),1)),multiple_hits=False)
            if not len(ri): continue
            e=np.linalg.norm(loc-X[ri],axis=1); k=e<62; loc,ti,e=loc[k],ti[k],e[k]
            if not len(e): continue
            bc=trimesh.triangles.points_to_barycentric(t.triangles[ti],loc); wb=(W[fa[ti]][:,:,ab]*np.nan_to_num(bc)[:,:,None]).sum(1); s2=(wb**2).sum(1); d=np.zeros(20)
            for sw in range(12):
                for j in np.argsort(-e):
                    if s2[j]>.02: m=e[j]-wb[j]@d
                    else: continue
                    if m>0: d+=wb[j]*m/s2[j]*.8
            d=np.minimum(d,45).reshape(4,5); e_=np.pad(d,1); d=np.maximum(d,.6*np.max([e_[1:-1,:-2],e_[1:-1,2:]],0)); e_=np.pad(d,1); d=np.maximum(d,.55*np.maximum(e_[2:,1:-1],e_[:-2,1:-1])); D[n]=d.ravel()
        D=gaussian_filter1d(maximum_filter1d(D,3,axis=0,mode='wrap'),.7,axis=0,mode='wrap') if it<rounds-1 else D; tot+=D
        for n in range(N):
            z=ps[n].R[ix['hips']][:,2]
            for j,b in enumerate(ab): ps[n].P[b]=ps[n].P[b]+z*D[n,j]
    if ps[N] is not ps[0]:
        for b in ab: ps[N].P[b]=ps[0].P[b].copy(); ps[N].R[b]=ps[0].R[b].copy()
    return round(float(tot.max()),1)
def L3_c(name,q,n,N):
    if name not in INFO: return None
    c=INFO[name]['info']['R' if q<0 else 'L'][0]; return bool(c[n] and c[(n+1)%N])
def measure(M,J,w,name,ps):
    nm=np.array(asm.NAMES)[M['id']]; N=len(ps)-1; Y=[skinned(M,J,w,p) for p in ps]; r={}
    so=np.isin(nm,('sole',)); x=M['p'][:,0]
    v=STR.get(name,0)/N; sl=[];mn=1e9
    for q in(-1,1):
        m=so&(x*q>0)&(M['p'][:,1]/K<6)
        for n in range(N):
            st={'carry':.66}.get(name,2); o_=0 if q<0 else .5
            cc=L3_c(name,q,n,N)
            if (n/N+o_)%1+1/N>st+1e-9 or cc is False: mn=min(mn,Y[n][so][:,1].min()); continue
            a,b=Y[n][m],Y[n+1][m]; mn=min(mn,Y[n][so][:,1].min()); c=(a[:,1]<2.5)&(b[:,1]<2.5)
            if c.any(): d=(b-a)[c]; d[:,2]+=v; sl.append(np.linalg.norm(d[:,[0,2]],axis=1).max())
    r['slide px/frame max,mean']=(round(max(sl),2),round(float(np.mean(sl)),2)); r['lowest sole px']=round(mn,1)
    if name=='hammer':
        hm=nm=='hammer';wp=nm=='hot'; r['head-work gap px']=[(n,round(float(Y[n][hm][:,1].min()-Y[n][wp][:,1].max()),1)) for n in range(HF-3,HF+6)]
        hh=Y[HF][hm]; low=hh[hh[:,1]<hh[:,1].min()+3]; r['face x,z range']=(low[:,0].min().round(),low[:,0].max().round(),low[:,2].min().round(),low[:,2].max().round())
    import trimesh
    ap=(nm=='apron')|((nm=='pockets')&(M['p'][:,1]/K<g(700))); f=M['f']; fa=f[ap[f].all(1)]; lg=np.where(np.isin(nm,('pants','tcuff')))[0]; mxp=0;cnt=0
    for n in range(0,N,1):
        h=C_hip=ps[n].R[ix['hips']]; t=trimesh.Trimesh(Y[n],fa,process=False); d=np.tile(-h[:,2],(len(lg),1)); loc,ri,_=t.ray.intersects_location(Y[n][lg],d,multiple_hits=False)
        if len(ri): e=np.linalg.norm(loc-Y[n][lg][ri],axis=1); e=e[e<45]; cnt=max(cnt,len(e)); mxp=max(mxp,e.max(initial=0))
    r['leg verts through apron (max per frame, depth px)']=(cnt,round(float(mxp),1))
    ed=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0); pr=~np.isin(nm[ed[:,0]],('anvil','block','tongs','hot','crate','hammer','handle')); ed=ed[pr]; l0=np.linalg.norm(M['p'][ed[:,0]]-M['p'][ed[:,1]],axis=1)/K; w_=[0,'']
    for n in range(0,N,2):
        l=np.linalg.norm(Y[n][ed[:,0]]-Y[n][ed[:,1]],axis=1); k=(l-l0).argmax()
        if l[k]-l0[k]>w_[0]: w_=[round(float(l[k]-l0[k]),1),str(nm[ed[k,0]]),round(float(l0[k]),1),n]
    r['largest edge growth px (part, rest length, frame)']=w_
    return r,Y
def job(n):
    import pickle,os
    M=asm.assemble(); J,w=weights(M); ps=poses(n); note=cloth.drape(ps,n); note['lift']=clear(M,J,w,ps); r,_=measure(M,J,w,n,ps); os.makedirs('cache',exist_ok=True); tr=tracks(ps); pickle.dump(tr,open('cache/clip_%s.pkl'%n,'wb')); return n,'reach miss px %.1f'%max(p.miss for p in ps),note,r,({'hammer clearance px':round(float(INFO[n]['note']['hammer_clear'].min()),0),'arms out deg':{s:round(float(INFO[n]['note'][s][:,0].max())) for s in 'RL'}} if n in INFO else '')
if __name__=='__main__':
    import pickle; from multiprocessing import Pool
    import os; todo=os.environ.get('CLIPS','').split() or list(CL)
    with Pool(3) as p:
        for r in p.imap_unordered(job,sorted(todo,key=lambda n:-CL[n][1]),1): print(*r,flush=True)
    M=asm.assemble(); J,w=weights(M); C={n:pickle.load(open('cache/clip_%s.pkl'%n,'rb')) for n in CL}
    asm.write('smith_v3.glb',M,dict(names=BN,parent=BA,pos=BP*K,J=J,W=w),C)
