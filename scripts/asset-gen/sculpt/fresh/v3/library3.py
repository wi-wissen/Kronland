"""library3.py: the shared clips (motions.json) on this figure. Working frame of rig.py (sheet px, his left = +X)."""
import json
from rig import *
from scipy.ndimage import gaussian_filter1d as gf,maximum_filter1d as mf
def swing(a,b):
    a,b=n_(a),n_(b); v=np.cross(a,b); n=np.linalg.norm(v); return np.eye(3) if n<1e-7 else Rot.from_rotvec(v/n*np.arctan2(n,a@b)).as_matrix()
def slerp(A_,B_,t): return A_@Rot.from_rotvec(Rot.from_matrix(A_.T@B_).as_rotvec()*t).as_matrix()
SD=(('R','Right',-1),('L','Left',1)); jt=lambda n,s:BP[ix[n+s]]
def smooth_run(P,Q,n):
    """the last fifth of the source run stalls (feet, hips and arms stand almost still before the loop closes). The run is the same step
    left and right, so every moment is taken from the half that runs clean: the other side's step, mirrored, half a cycle later."""
    N=n-1; h=N/2.; f=np.arange(N,dtype=float); from scipy.spatial.transform import Slerp
    sw=lambda b:b.replace('Left','#').replace('Right','Left').replace('#','Right'); x=np.arange(n,dtype=float)
    d=(f-8.5+N/2)%N-N/2; w=1-ss(2.6,7.9,np.abs(d)); wm=lambda:1
    # w(f)+w(f+h)=1 : symmetric ramps
    d2=(f+h-8.5+N/2)%N-N/2; w2=1-ss(2.6,7.9,np.abs(d2)); w=w/(w+w2); PP={};QQ={}
    for b in P: a=PchipInterpolator(x,P[b])(f); m=PchipInterpolator(x,P[sw(b)])((f+h)%N)*[-1,1,1]; y=a*w[:,None]+m*(1-w[:,None]); PP[b]=np.vstack([y,y[:1]])
    for b in Q:
        a=Slerp(x,Rot.from_matrix(Q[b]))(f).as_matrix(); m=Slerp(x,Rot.from_matrix(Q[sw(b)]))((f+h)%N).as_matrix(); D=np.diag([-1.,1,1]); m=D@m@D; y=np.stack([slerp(m[i],a[i],w[i]) for i in range(N)]); QQ[b]=np.concatenate([y,y[:1]])
    return PP,QQ
def load(name,loop=.3,amount=1.):
    m=json.load(open('motions.json'))[name]; r={k:np.array(v) for k,v in m['rest'].items()}; Q={k:Rot.from_quat(v).as_matrix() for k,v in m['turn'].items()}; P={k:np.array(v) for k,v in m['spot'].items()}; n=len(P['Hips']); e=max(2,round(loop*30)); u=ss(0,1,np.linspace(0,1,e))
    if amount<1:                                                               # closer to the average pose
        for b in P: a=P[b].mean(0); P[b]=a+(P[b]-a)*amount
        for b in Q: a=Rot.from_matrix(Q[b]).mean().as_matrix(); Q[b]=np.stack([slerp(a,q_,amount) for q_ in Q[b]])
    if name=='walk':                                                           # even pace: the ground runs back at one speed, moments move by a few hundredths of a second
        from scipy.spatial.transform import Slerp
        N=n-1; w=[];sp=[]
        for S in('Left','Right'):
            for j in('Foot','ToeBase'): d=lambda x:np.gradient(np.r_[x[N-3:N],x[:N],x[:3]])[3:-3]; h=P[S+j][:N,1]; vz=-d(P[S+j][:N,2]); w.append(np.exp(-np.maximum(h-np.percentile(h,12),0)/.004)*(vz>.006)); sp.append(vz)
        w=np.array(w); W_=w.sum(0); sp=gf((w*sp).sum(0),2.,mode='wrap')/np.maximum(gf(W_,2.,mode='wrap'),1e-6); dt=sp/sp.mean(); T_=np.r_[0,np.cumsum((dt+np.roll(dt,-1))/2)]; T_*=N/T_[-1]; T_[-1]=N; x=np.interp(np.arange(n),T_,np.arange(n)).clip(0,N); x0=np.arange(n)
        for b in P: P[b]=PchipInterpolator(x0,P[b])(x)
        for b in Q: Q[b]=Slerp(x0,Rot.from_matrix(Q[b]))(x).as_matrix()
        r['pace']=np.array([sp.min(),sp.max(),sp.mean()])
    if name=='run':
        for a in r:                                                        # symmetric resting pose for the symmetric step
            if a.startswith('Left'): b=a.replace('Left','Right'); v=(r[a]+r[b]*[-1,1,1])/2; r[a]=v; r[b]=v*[-1,1,1]
        P,Q=smooth_run(P,Q,n)
    elif loop:
        for b in P: P[b][-e:]=P[b][-e:]*(1-u[:,None])+P[b][0]*u[:,None]
        for b in Q: Q[b][-e:]=np.stack([slerp(Q[b][n-e+i],Q[b][0],u[i]) for i in range(e)])
    return r,P,Q,n
# sole of the modelled boot: heel, inner/outer ball, tip (local to the resting ankle)
def sole_pts(s):
    q=-1 if s=='R' else 1; A0=jt('foot_',s); f=FWD(q); l=LAT(q); w=lambda a,b:V3(0,-A0[1],0)+f*a+l*b
    return np.array([w(-70,-28),w(-70,28),w(64,-50),w(64,50)]),np.array([w(100,-52),w(100,52),w(158,-28),w(158,28)])
def sole_world(s,A,F,T):
    a,b=sole_pts(s); J=jt('toe_',s)-jt('foot_',s); return np.vstack([A+a@F.T,A+F@J+(b-J)@T.T])
def feet(name,r,P,Q,n,legs_out,speed):
    """ankle path, foot and toe turns; planted soles are put on the ground and stay there (speed px per frame of the ground)"""
    N=n-1; leg=lambda q:np.mean([np.linalg.norm(q(a,s)-q(b,s)) for s in('R','L') for a,b in(('t','s'),('s','f'))])*2
    my=lambda k,s:jt(dict(t='thigh_',s='shin_',f='foot_')[k],s); sr=lambda k,s:r[dict(R='Right',L='Left')[s]+dict(t='UpLeg',s='Leg',f='Foot')[k]]; k=leg(my)/leg(sr); o={}
    for s,S,q in SD:
        flat=lambda v:v*[1,0,1]; fix=swing(flat(jt('toe_',s)-jt('foot_',s)),flat(r[S+'ToeBase']-r[S+'Foot'])); A=P[S+'Foot']*k+jt('foot_',s)-r[S+'Foot']*k+[q*legs_out,0,0]; F=Q[S+'Foot']@fix; T=Q[S+'ToeBase']@fix
        o[s]=[A.copy(),F.copy(),T.copy()]
    return o,k
def plant(o,P,r,n,v,thr):
    """v: how far the ground runs back per frame. Contact is read from the source (ankle or toe joint as low as at rest)."""
    N=n-1; info={}
    for s,S,q in SD:
        A,F,T=o[s]; h=np.minimum(P[S+'Foot'][:N,1]-r[S+'Foot'][1],P[S+'ToeBase'][:N,1]-r[S+'ToeBase'][1]+(0 if v==0 else .0)); c=h<h.min()+thr
        if 0<v<40:                                                                        # walk: weight is on the foot only while it runs back with the ground
            Z=[gf(X_[:N,2],.8,mode='wrap') for X_ in(A,A+np.einsum('nij,j->ni',F,jt('toe_',s)-jt('foot_',s)))]; e_=np.min([np.abs((np.roll(z,-1)-np.roll(z,1))/2+v) for z in Z],0); c&=e_<.45*v
            for g_ in range(1,6):
                for i in range(N):
                    if c[i-1] and not c[i] and c[(i+g_)%N]: c[[(i+j)%N for j in range(g_)]]=True
        if v==0:                                                                          # a sole that travels while low is a step, not a stand
            sp=np.linalg.norm(np.diff(gf(A[:,[0,2]],1.,axis=0),axis=0),axis=1); c&=sp<3.0
            for i in range(N):
                if all(c[(i+j)%N]==False for j in(-1,1)): c[i]=False
        for i in range(N):                                                                # no contact of a single frame, no gap of one
            if c[i-1] and c[(i+1)%N]: c[i]=True
        for i in range(N):
            if c[i] and not c[i-1] and not c[(i+1)%N]: c[i]=False
        w=np.array([1. if c[i] else 0. for i in range(N)]); w=np.convolve(np.r_[w[-2:],w,w[:2]],[.12,.22,.32,.22,.12],'valid'); up=lambda M:M@V3(0,1,0)
        for i in range(N):
            for M,isT in((F,0),(T,1)):
                dn=-(M[i]@FWD(q))[1]; k=0.
                if isT: k=1. if c[i] else w[i]*.6
                elif dn<0: k=(1. if c[i-1] else .5) if c[i] else w[i]*.5
                elif dn<.2: k=w[i]*(1-dn/.2)
                if k>0: M[i]=slerp(M[i],swing(M[i][:,1],V3(0,1,0))@M[i],k)
        h=np.array([sole_world(s,A[i],F[i],T[i]) for i in range(N)]); D=np.zeros((N,3)); D[:,1]=np.where(c,-h[:,:,1].min(1),0.); runs=[]; idx=np.where(c)[0]
        if len(idx)==N: runs=[list(range(N))]
        else:
            for a in [i for i in idx if not c[i-1]]:
                l=[a]
                while c[(l[-1]+1)%N]: l.append((l[-1]+1)%N)
                runs.append(l)
        for l in runs:
            off=np.zeros((len(l),3))
            for j in range(1,len(l)):
                a,b=l[j-1],l[j]; ya=h[a][:,1]-h[a][:,1].min(); yb=h[b][:,1]-h[b][:,1].min(); wt=np.exp(-(ya+yb)/3.); wt/=wt.sum(); mv=((h[b]-h[a])*wt[:,None]).sum(0); off[j]=off[j-1]-mv-[0,0,v]
            off-=off.mean(0)
            for j,i in enumerate(l): D[i,[0,2]]=off[j,[0,2]]
        cc=np.where(c)[0]
        if 0<len(cc)<N: f=PchipInterpolator(np.concatenate([cc-N,cc,cc+N]),np.concatenate([D[cc]]*3)); air=np.where(~c)[0]; D[air]=f(air)
        A[:N]+=D; hh=np.array([sole_world(s,A[i],F[i],T[i])[:,1].min() for i in range(N)]); lf=np.zeros(N)
        for a in [i for i in range(N) if not c[i] and c[i-1]]:                             # every step clears the ground
            l=[a]
            while not c[(l[-1]+1)%N]: l.append((l[-1]+1)%N)
            lf[l]=min(16.,2.5*len(l))*np.sin(np.pi*(np.arange(len(l))+1)/(len(l)+1))
        A[:N,1]+=np.where(c,0,np.maximum(lf-hh,0)); F[N]=F[0];T[N]=T[0];A[N]=A[0]; info[s]=(c,D)
    return info
def trunk3(p,hipP,H,C,Hd):
    p.set('root',np.eye(3)); p.set('hips',H,hipP); p.set('spine',slerp(H,C,.5)); p.set('chest',C); r=Rot.from_matrix(C.T@Hd).as_rotvec(); p.set('neck',C@Rot.from_rotvec(r*.45).as_matrix()); p.set('head',Hd)
# ------------------------------------------------ how deep is a point in the body (own shape in its own resting frames)
def body_d(p,X,arms=True):
    f=lambda b:(X-p.P[ix[b]])@p.R[ix[b]]+BP[ix[b]]
    a=f('chest'); y=1250-a[:,1]; d=B.torso_s(a[:,0],np.clip(y,372,585),a[:,2]); d=np.where(y<372,np.hypot(np.maximum(d,0),372-y)+np.minimum(d,0)*0+np.where(d<0,0,0),d); d=np.where((y>585),np.hypot(np.maximum(d,0),y-585),d); d=d-np.where(a[:,2]>0,9,0)
    b=f('hips'); y2=1250-b[:,1]; e=B.loft(b[:,0],b[:,2],B.KW(np.clip(y2,660,760)),144,130,2.3); e=np.where((y2<560)|(y2>800),np.hypot(np.maximum(e,0),np.maximum(560-y2,y2-800)),e); d=np.minimum(d,e)
    c=f('head'); v=(1250-c[:,1]-50)*4; hx,hz=c[:,0]*4,c[:,2]*4; h=np.minimum(B.ell(hx,v,hz,(0,700,20),(395,560,455)),np.minimum(B.ell(np.abs(hx),v,hz,(440,733,-128),(75,160,110)),B.ell(hx,v,hz,(0,1050,190),(330,160,290))))/4
    n=f('chest'); s=B.ell(n[:,0],1250-n[:,1],n[:,2],(0,352,-10),(126,44,128)); return np.minimum(d,np.minimum(h,s))
def seg(a,b,n): t=np.linspace(0,1,n)[:,None]; return a*(1-t)+b*t
def arm_pts(S,U,F,s):
    a=np.linalg.norm(jt('forearm_',s)-jt('upperarm_',s)); b=np.linalg.norm(jt('hand_',s)-jt('forearm_',s)); E_=S+U*a; W=E_+F*b
    return np.vstack([seg(S+U*a*.62,E_,4),seg(E_,W,6),W+F*np.array([[35.],[75.]])]),np.array([60.,68,72,72, 66,64,66,72,64,48, 46,50])

def seq(cost,states,lam,scale):
    """cheapest closed path through the states: cost[frame,state] + lam*|change|^2"""
    N,K=cost.shape; X=np.asarray(states,float)/scale; T_=lam*((X[:,None]-X[None])**2).sum(-1); C=np.vstack([cost]*3); A=C[0].copy(); B_=[]
    for t in range(1,3*N): M=A[:,None]+T_; b=M.argmin(0); B_.append(b); A=M[b,np.arange(K)]+C[t]
    k=A.argmin(); path=[k]
    for b in B_[::-1]: k=b[k]; path.append(k)
    return np.array(states)[np.array(path[::-1])[N:2*N]]
def limb_d(X,a,b,ra,rb): u=np.clip((X-a)@(b-a)/((b-a)@(b-a)),0,1); return np.linalg.norm(X-a-u[:,None]*(b-a),axis=1)-(ra+(rb-ra)*u)
HM=np.array([HC_+V for HC_ in [V3(B.HC[0],g(B.HC[1]),B.HC[2])] for V in [a*50*V3(-.77,0,.638)+b*50*V3(.638,0,.77)+c*80*V3(0,1,0) for a in(-1,0,1) for b in(-1,0,1) for c in(-1,-.5,0,.5,1)]]+[V3(B.G[0],g(B.G[1]),B.G[2])+V3(-.77,0,.638)*t for t in(-125,-100,-70,60,85)]); HMR=np.array([3.]*45+[20.]*5)
LEGL=np.linalg.norm(jt('shin_','R')-jt('thigh_','R'))+np.linalg.norm(jt('foot_','R')-jt('shin_','R'))-.5
def play(name,speed=0.,thr=.02,hip_dy=0.,legs_out=0.,wa=1.,prefer=None,lam=1.,grip=1.,loop=.3,amount=1.,press=4.):
    r,P,Q,n=load(name,loop,amount); N=n-1; o,k=feet(name,r,P,Q,n,legs_out,speed); info=plant(o,P,r,n,speed,thr); hip_dy+=0 if name=='run' else np.mean([info[s][1][info[s][0]][:,1].mean() for s in 'RL']); hip=(P['Hips']-r['Hips'])*k+BP[ix['hips']]+[0,hip_dy,0]; dirs={}
    def base(i,arms=()):
        p=Pose(); p.grip=grip; trunk3(p,hip[i],Q['Hips'][i],Q['Spine'][i],Q['Head'][i])
        for s,S,q in SD: clav(p,s,15*ss(-.35,.95,n_(P[S+'ForeArm'][i]-P[S+'Arm'][i])[1]))
        for s,S,q in SD: A,F,T=o[s]; pole=n_(P[S+'Leg'][i]-(P[S+'UpLeg'][i]+P[S+'Foot'][i])/2)+F[i][:,2]*.25; leg_pole(p,s,A[i],F[i],pole); p.set('toe_'+s,T[i])
        return p
    if name=='walk':                                                           # short thick legs: hips a little lower, heel of the back foot rises instead of stretching the leg
        rs=lambda: np.array([[max(0,np.linalg.norm(o[s][0][i]-base(i).pos('thigh_'+s))-LEGL) for s in 'RL'] for i in range(N)])
        hip[:,1]-=15.; hz=lambda s:np.array([base(i).pos('thigh_'+s)[2] for i in range(N)]); e0=np.zeros((N,2))
        for it in range(5):
            e=rs()
            for a_,s in enumerate('RL'):
                A,F,T=o[s]; q=-1 if s=='R' else 1; J=jt('toe_',s)-jt('foot_',s); ax=V3(np.cos(FA_),0,-q*np.sin(FA_)); ph=np.where((A[:N,2]<hz(s)-25),np.clip(e[:,a_]/1.1,0,12),0.); ph=gf(ph,1.2,mode='wrap')
                for i in range(N): ball=A[i]+F[i]@J; F[i]=F[i]@axis(ax,ph[i]); A[i]=ball-F[i]@J
                A[N]=A[0];F[N]=F[0]
        e=rs().max(1); d=gf(mf(np.maximum(e-2,0),5,mode='wrap'),2.5,mode='wrap'); hip[:N,1]-=d; hip[N]=hip[0]; note0=dict(hip_drop=(round(float(d.min())),round(float(d.max()))))
        print('walk hip drop',note0,flush=True)
    al=np.arange(0,61,5.); be=np.arange(0,61,5.); ST=[(a,b) for a in al for b in be]   # outward turn of upper arm and of forearm
    note={}
    for s,S,q in SD:
        C_=np.zeros((N,len(ST))); UF=[]
        for i in range(N):
            p=base(i); Sh=p.pos('upperarm_'+s); ax=p.R[ix['chest']]@V3(0,0,1); U0,F0=n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]),n_(P[S+'Hand'][i]-P[S+'ForeArm'][i]); XX=[];uf=[]
            for a,b in ST: U=axis(ax,q*a)@U0; F=axis(ax,q*b)@F0; X,R_=arm_pts(Sh,U,F,s); XX.append(X); uf.append((U,F))
            d=(body_d(p,np.vstack(XX)).reshape(len(ST),-1)-R_).min(1); C_[i]=[(a/18.)**2+(b/18.)**2+((a-b)/40.)**2 for a,b in ST]; C_[i]+=np.maximum(-press-d,0)**2*.12; UF.append(uf)
        pth=seq(C_,ST,lam,(12.,12.)); pth=gf(pth,1.,axis=0,mode='wrap'); note[s]=pth; L=[]
        for i in range(N):
            p=base(i); ax=p.R[ix['chest']]@V3(0,0,1); a,b=pth[i]; U=axis(ax,q*a)@n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]); F=axis(ax,q*b)@n_(P[S+'Hand'][i]-P[S+'ForeArm'][i]); L.append((U,F))
        dirs[s]=L
    # hands: source turn, corrected for the different resting forearm; the hammer hand is searched
    def hand(s,S,i):
        U,F=dirs[s][i]; f0=n_(jt('hand_',s)-jt('forearm_',s)); U0,F0=n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]),n_(P[S+'Hand'][i]-P[S+'ForeArm'][i])
        return swing(F0,F)@Q[S+'Hand'][i]@swing(f0,r[S+'Hand']-r[S+'ForeArm'])
    TH=np.arange(-180,180,15.); PH=np.arange(-35,36,17.5); HS=[(t,f) for t in TH for f in PH]; C_=np.zeros((N,len(HS))); NB_=[]; f0=n_(jt('hand_','R')-jt('forearm_','R')); hd0=n_(V3(-.77,0,.638)-f0*(V3(-.77,0,.638)@f0)); bx=np.cross(f0,hd0)
    for i in range(N):
        p=base(i); U,F=dirs['R'][i]; arm_dirs(p,'R',U,F,np.eye(3),0.); b0=p.R[ix['forearm_R']]; UL,FL=dirs['L'][i]; arm_dirs(p,'L',UL,FL,hand('L','Left',i)); W=p.P[ix['hand_R']]; H=hand('R','Right',i); rel=b0.T@H; q4=Rot.from_matrix(rel).as_quat(); tw=np.degrees(2*np.arctan2(q4[:3]@f0,q4[3])); NB_.append((b0,tw))
        XX=np.concatenate([W+(HM-jt('hand_','R'))@(b0@axis(f0,t)@axis(bx,f)).T for t,f in HS]); d=body_d(p,XX); g_=lambda nm:p.P[ix[nm]]
        eL=g_('forearm_L');wL=g_('hand_L'); d=np.minimum(d,limb_d(XX,eL,wL+(wL-eL)*.45,70,62)); d=np.minimum(d,limb_d(XX,g_('upperarm_L'),eL,70,70)); d=np.minimum(d,limb_d(XX,g_('upperarm_R'),g_('forearm_R'),70,68))
        for s in 'RL': d=np.minimum(d,limb_d(XX,g_('thigh_'+s),g_('shin_'+s),98,92)); d=np.minimum(d,limb_d(XX,g_('shin_'+s),g_('foot_'+s),88,72))
        d=np.minimum(d,XX[:,1]); d=(d.reshape(len(HS),-1)-HMR).min(1); hx=np.array([b0@axis(f0,t)@axis(bx,f)@V3(-.77,0,.638) for t,f in HS]); dw=lambda a:(a+180)%360-180
        C_[i]=np.array([(dw(t)/75.)**2*.7+(f/30.)**2*.6+(0 if prefer else (dw(t-tw)/80.)**2) for t,f in HS])+np.maximum(10-d,0)**2*.05
        if prefer: C_[i]+=3*(1-hx@n_(prefer(i/N)))
        NB_[-1]+=(d,)
    # closed path on the circle of twists
    N_=N; X=np.array(HS); dt=np.abs((X[:,None,0]-X[None,:,0]+180)%360-180)/25.; T_=(dt**2+((X[:,None,1]-X[None,:,1])/25.)**2)*lam; C3=np.vstack([C_]*3); A=C3[0].copy(); B_=[]
    for t in range(1,3*N): M=A[:,None]+T_; b=M.argmin(0); B_.append(b); A=M[b,np.arange(len(HS))]+C3[t]
    kk=A.argmin(); path=[kk]
    for b in B_[::-1]: kk=b[kk]; path.append(kk)
    path=np.array(path[::-1])[N:2*N]; note['hammer_clear']=np.array([NB_[i][2][path[i]] for i in range(N)]); z=np.exp(1j*np.radians(X[path,0])); z=gf(z.real,1.3,mode='wrap')+1j*gf(z.imag,1.3,mode='wrap'); th=np.degrees(np.angle(z)); ph=gf(X[path,1],1.3,mode='wrap'); note['hammer_turn']=np.stack([th,ph],1)
    ps=[]
    for i in range(N):
        p=base(i); U,F=dirs['R'][i]; b0=NB_[i][0]; RH=b0@axis(f0,th[i])@axis(bx,ph[i]); arm_dirs(p,'R',U,F,RH); U,F=dirs['L'][i]; HL=hand('L','Left',i); arm_dirs(p,'L',U,F,HL); ps.append(finish(p))
    ps.append(ps[0]); return ps,dict(note=note,info=info,k=k,hip=hip,o=o)
