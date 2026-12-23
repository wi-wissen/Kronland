"""clips.py: the motion itself"""
from rig import *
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
    trunk(p,(sway,y+bob,0),E(3 if not carry else -1,-6*am*cs(t),1.8*am*sn(t+.02)),E(2 if not carry else -4.5,3.5*am*cs(t),-1.2*am*sn(t)),E(1.0+.8*cs(2*t) if not carry else -4,6.5*am*cs(t-.02),-1.3*am*sn(t)),E(2+.8*cs(2*t-.12),1.*cs(t),0),(1.2*cs(2*t),0),(1.2*cs(2*t),0))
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
RN=dict(st=.40,S=560.,x=98,yaw=11,z0=-28,lift=62,sk=.8,vo=.35,vi=.55,phi=key([0,.18,.28,.5,.78,1],[-9,-1,0,2,22,46]),swphi=key([0,.25,.55,.85,1],[46,62,34,-6,-9]))
def pose_run(t):
    p=Pose(); bob=-cs(2*t-.21)*13; 
    trunk(p,(-7*sn(t+.05),-17+bob,6),E(9,-9*cs(t),1.8*sn(t+.05)),E(5,6*cs(t),-1*sn(t)),E(2+1.8*cs(2*t-.2),9*cs(t-.02),-1*sn(t)),E(5+1.5*cs(2*t-.3),2*cs(t),0),(2+2*cs(2*t-.25),0),(2+2*cs(2*t-.25),0))
    for s,q,o in(('R',-1,0),('L',1,.5)): leg(p,s,*gait(q,t+o,RN),out=.15)
    a=cs(t-.02); arm_fk(p,'R',4-26*a,-12,66-8*cs(t-.1),30); arm_fk(p,'L',2+34*a,-4,76+10*cs(t-.12),-12)
    return finish(p)
def pose_cheer(t):
    p=Pose(); u=(2*t)%1; k=key([0,.18,.42,.62,.85,1],[0,-.45,1,.72,.12,0])(u); kd=key([0,.18,.42,.62,.85,1],[0,-.45,1,.72,.12,0])((u-.07)%1)    # crouch, thrust, settle
    side=sn(t-.1); trunk(p,(5*side,-15+10*k-3*abs(side),2),E(1-2*k,3*side,-1*side),E(1-3.5*k,2*side,1*side),E(0-4.5*k,3*side,0),E(2-9*kd,7*side,2.5*side),(9+5*k,0),(9+5*k,0))
    for s,q in(('R',-1),('L',1)): a,R,j=foot(q,129,-46,max(0.,9*k) if 0 else 0.); leg(p,s,a,R,j)
    c=p.P[ix['chest']]; h=n_(V3(-.20-.06*side,1,.10-.30*kd)); fr=V3(0,-.12,1)
    Rh=two(D0,V3(0,-1,0),h,V3(-.25,.1,1)); arm_ik(p,'R',Rh,GR,c+V3(-262,318+58*k,30+14*k),V3(-1,-.55,.05))
    Rl=two(V3(0,0,1),V3(0,1,0),V3(-.45,.1,.9),V3(.18,-1,.1)); arm_ik(p,'L',Rl,GL_,c+V3(258,306+64*kd,34+14*kd),V3(1,-.55,.05))
    return finish(p)
# hammer: contact at frame HF of HN
HN=36; HF=24
IMP=dict(h=n_(V3(.86,0,.51)),c=V3(-8,g(B.FACE-12)+82,B.AC[2])); UP=dict(h=n_(V3(-.18,.86,-.46)),f=V3(-246,880,34))
FACEDN=V3(0,-1,0); HCv=V3(B.HC[0],g(B.HC[1]),B.HC[2])
RI=two(D0,FACEDN,IMP['h'],FACEDN); RU=two(D0,FACEDN,UP['h'],V3(.35,.45,.8)); FI=IMP['c']-RI@(HCv-GR)
def swing(t):
    f=(t*HN)%HN
    if f<=HF:
        if f<15: return 1-(.02+.98*ss(0,1,1-f/15.))-0., f       # placeholder, replaced below
    return 0,f
_s=PchipInterpolator([0,2,5,9,13,16],[.90,.80,.52,.18,.02,0])          # lifting
def S_(f):
    f=f%HN
    if f<16: return float(_s(f))
    if f<=HF: return ((f-16)/(HF-16.))**2.3
    return float(PchipInterpolator([HF,HF+1.,HF+3,HF+5,HF+8,HF+12],[1,1,.965,.985,.96,.90])(f))
def pose_hammer(t):
    f=(t*HN)%HN; s=S_(f); w=S_(f-1.5); p=Pose()                              # w: body leads/lags a little
    hit=np.exp(-((f-HF-1.5)/2.2)**2)
    trunk(p,(-10+14*s,-15-9*s-5*hit,-18+10*s),E(3+3*s,-8+12*s,0),E(6+7*s,-6+10*s,1.5-1.5*s),E(5+8*s+1.5*hit,-12+18*s,1-1*s),E(24+5*s+1.5*hit,3-3*s,0),(9-9*s,0),(0,8))
    for q,x,z,yw,si in((-1,140,-66,0,'R'),(1,134,-16,4,'L')): a,R,k=foot(q,x,z,0,yw); leg(p,si,a,R,k)
    o=s**1.35 if s>0 else 0; r=Rot.from_matrix(RU.T@RI).as_rotvec(); Rh=RU@Rot.from_rotvec(r*o).as_matrix()
    c=V3(-262,790,205); Q=(1-s)**2*UP['f']+2*s*(1-s)*c+s*s*FI; arm_ik(p,'R',Rh,GR,Q,V3(-1,-.55,-.45))
    td=V3(B.TD[0],-B.TD[1],B.TD[2]); Rl=two(V3(0,0,1),V3(0,1,0),td,V3(60,100,-140)); arm_ik(p,'L',Rl,GL_,V3(B.TA[0],g(B.TA[1]),B.TA[2]),V3(1,-.5,-.5))
    return finish(p,1.,1.)
CL=dict(idle=(pose_idle,120),walk=(lambda t:pose_walk(t),33),run=(pose_run,21),carry=(lambda t:pose_walk(t,True),36),cheer=(pose_cheer,48),hammer=(pose_hammer,HN))
STR=dict(walk=W['S'],carry=250.,run=RN['S'])
# ------------------------------------------------ apron: every column is pushed forward by the legs behind it
def skinned(M,J,w,ps):
    p=M['p']/K; R=np.array(ps.R)*ps.S[:,None,None]; o=np.zeros_like(p)
    for k in range(4): j=J[:,k]; o+=w[:,k:k+1]*(np.einsum('ijk,ik->ij',R[j],p-BP[j])+ps.P[j])
    return o
def apron(M,J,w,ps):
    nm=np.array(asm.NAMES)[M['id']]; legs=np.isin(nm,('pants','tcuff')); N=len(ps)-1; col=dict(R=(-190,-55),C=(-75,75),L=(55,190)); A1={c:np.zeros(N) for c in col};A2={c:np.zeros(N) for c in col}
    for n in range(N):
        v=skinned({'p':M['p'][legs]},J[legs],w[legs],ps[n]); h=ix['hips']; v=(v-ps[n].P[h])@ps[n].R[h]+BP[h]               # in the hip frame
        for c,(a,b) in col.items():
            m=(v[:,0]>a)&(v[:,0]<b); q=v[m]; xx=q[:,0]; zr=np.array([137*max(1-min(abs(x)/178,.98)**2.35,0)**(1/2.35) for x in xx]); o=BP[ix['apron_%s1'%c]]
            d1=o[1]-q[:,1]; k=(d1>45); need=np.degrees(np.arctan2(q[:,2]+9-zr,d1)); lim=(d1<175)
            A1[c][n]=max(0,need[k&lim].max(initial=0),need[k&~lim].max(initial=0)*.72)
            t=np.radians(A1[c][n]); H2=o+V3(0,-150*np.cos(t),150*np.sin(t)); d2=H2[1]-q[:,1]; k=(d2>25)&(d2<150); A2[c][n]=np.clip(np.degrees(np.arctan2(q[k,2]+9-zr[k]+o[2]-H2[2],d2[k])).max(initial=0),0,80)
    for D in(A1,A2):
        for c in D: D[c]=gaussian_filter1d(maximum_filter1d(D[c],3,mode='wrap'),1.0,mode='wrap')
    for D in(A1,A2): D['C']=np.maximum(D['C'],.55*np.maximum(D['L'],D['R']))
    for n in range(N+1):
        p=ps[n]; h=p.R[ix['hips']]; pit=np.degrees(np.arctan2(h[1,2],h[1,1])) if 0 else -np.degrees(np.arcsin(np.clip(h[1,2],-1,1)))
        for c in col:
            a1=max(A1[c][n%N],pit*.6); a2=A2[c][n%N]; q=dict(R=-1,C=0,L=1)[c]; X=n_(V3(1,0,-.35*q)); p.loc('apron_%s1'%c,axis(X,-a1)); p.set('apron_%s2'%c,h@axis(X,-a2))
    return A1,A2
def build(M,J,w,names=None):
    out={}
    for n,(f,N) in CL.items():
        if names and n not in names: continue
        ps=[f(i/N) for i in range(N)]; ps.append(f(0.)); A1,A2=apron(M,J,w,ps); out[n]=ps
        print(n,'reach miss px %.1f'%max(p.miss for p in ps),'apron max',{c:(round(A1[c].max()),round(A2[c].max())) for c in A1},flush=True)
    return out
def tracks(ps):
    T=len(ps); R=np.zeros((T,NB,4));Tr=np.zeros((T,NB,3));S=np.ones((T,NB,3))
    for t,p in enumerate(ps):
        for b in range(NB):
            a=BA[b]; Rp=p.R[a] if a>=0 else np.eye(3); Pp=p.P[a] if a>=0 else 0; R[t,b]=Rot.from_matrix(Rp.T@p.R[b]).as_quat(); Tr[t,b]=Rp.T@(p.P[b]-Pp)*K; S[t,b]=p.S[b]
            if t and R[t,b]@R[t-1,b]<0: R[t,b]*=-1
    return np.arange(T)/30.,R,Tr,S
def measure(M,J,w,name,ps):
    nm=np.array(asm.NAMES)[M['id']]; N=len(ps)-1; Y=[skinned(M,J,w,p) for p in ps]; r={}
    so=np.isin(nm,('sole',)); x=M['p'][:,0]
    v=STR.get(name,0)/N; sl=[];mn=1e9
    for q in(-1,1):
        m=so&(x*q>0)&(M['p'][:,1]/K<6)
        for n in range(N):
            st={'walk':W['st'],'carry':.66,'run':RN['st']}.get(name,2); o_=0 if q<0 else .5
            if (n/N+o_)%1+1/N>st+1e-9: mn=min(mn,Y[n][so][:,1].min()); continue
            a,b=Y[n][m],Y[n+1][m]; mn=min(mn,Y[n][so][:,1].min()); c=(a[:,1]<2.5)&(b[:,1]<2.5)
            if c.any(): d=(b-a)[c]; d[:,2]+=v; sl.append(np.linalg.norm(d[:,[0,2]],axis=1).max())
    r['slide px/frame max,mean']=(round(max(sl),2),round(float(np.mean(sl)),2)); r['lowest sole px']=round(mn,1)
    if name=='hammer':
        hm=nm=='hammer';wp=nm=='hot'; r['head-work gap px']=[(n,round(float(Y[n][hm][:,1].min()-Y[n][wp][:,1].max()),1)) for n in range(HF-3,HF+6)]
        hh=Y[HF][hm]; low=hh[hh[:,1]<hh[:,1].min()+3]; r['face x,z range']=(low[:,0].min().round(),low[:,0].max().round(),low[:,2].min().round(),low[:,2].max().round())
    import trimesh
    ap=np.isin(nm,('apron',)); f=M['f']; fa=f[ap[f].all(1)]; lg=np.where(np.isin(nm,('pants','tcuff')))[0]; mxp=0;cnt=0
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
if __name__=='__main__':
    M=asm.assemble(); J,w=weights(M); C=build(M,J,w)
    for n,ps in C.items(): print(n,measure(M,J,w,n,ps)[0],flush=True)
    M2=dict(M); asm.write('smith_v2.glb',M2,dict(names=BN,parent=BA,pos=BP*K,J=J,W=w),{n:tracks(p) for n,p in C.items()})
