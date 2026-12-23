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
MIRR=('cheer','attack','die')
def load(name,loop=.3,amount=1.):
    talk=name=='talk'; m=json.load(open('motions.json'))['idle' if talk else name]; r={k:np.array(v) for k,v in m['rest'].items()}; Q={k:Rot.from_quat(v).as_matrix() for k,v in m['turn'].items()}; P={k:np.array(v) for k,v in m['spot'].items()}; n=len(P['Hips']); e=max(2,round(loop*30)); u=ss(0,1,np.linspace(0,1,e)); BL=np.array(m.get('blade',[0,0,1.]))
    if name in MIRR:                                                           # the stick is in the left hand: right and left change places
        sw=lambda b:b.replace('Left','#').replace('Right','Left').replace('#','Right'); D=np.diag([-1.,1,1]); r={sw(b):v*[-1,1,1] for b,v in r.items()}; P={sw(b):v*[-1,1,1] for b,v in P.items()}; Q={sw(b):D@v@D for b,v in Q.items()}; BL=BL*[-1,1,1]
    global BLADE; BLADE=BL
    if amount<1:                                                               # closer to the average pose
        for b in P: a=P[b].mean(0); P[b]=a+(P[b]-a)*amount
        for b in Q: a=Rot.from_matrix(Q[b]).mean().as_matrix(); Q[b]=np.stack([slerp(a,q_,amount) for q_ in Q[b]])
    if talk:                                                                   # calm stand, the head underlines the words, the free hand helps a little
        n=97; tt=np.arange(n)/(n-1.)*2*np.pi; P={b:np.repeat(v.mean(0)[None],n,0) for b,v in P.items()}; Q={b:np.repeat(Rot.from_matrix(v).mean().as_matrix()[None],n,0) for b,v in Q.items()}
        nod=2.2*np.sin(2*tt+.4)+1.6*np.sin(5*tt)+1.; trn=4.*np.sin(tt)+1.5*np.sin(3*tt+1); tl=2.*np.sin(tt+2.); gs=(.5-.5*np.cos(tt))**1.5*(.8+.2*np.sin(4*tt))
        for i in range(n):
            Q['Head'][i]=E(nod[i],trn[i],tl[i])@Q['Head'][i]; Q['Spine'][i]=E(.7*np.sin(tt[i]),1.2*np.sin(tt[i]),0)@Q['Spine'][i]; G=axis((1,0,0),-46*gs[i])@axis((0,1,0),-10*gs[i]); A_,B_,C_=(P['Right'+k][i].copy() for k in('Arm','ForeArm','Hand')); U=axis((1,0,0),-12*gs[i]); P['RightForeArm'][i]=A_+U@(B_-A_); P['RightHand'][i]=P['RightForeArm'][i]+G@(C_-B_); Q['RightHand'][i]=G@Q['RightHand'][i]
        loop=0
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
    u=V3(0,6.5,0); return np.array([w(-72,-22),w(-72,22),w(-28,-46),w(-28,50),w(50,-47),w(50,51)]),np.array([w(89,-52),w(80,58),w(108,-57),w(108,59),w(128,-53),w(128,53),w(156,-37)+u,w(156,37)+u])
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
def lay(o,n):
    """no stand to keep (falling): only nothing below the ground"""
    for s in 'RL':
        A,F,T=o[s]; h=np.array([sole_world(s,A[i],F[i],T[i])[:,1].min() for i in range(n)]); A[:,1]+=gf(np.maximum(-h,0),1.)
    return {s:(np.zeros(n,bool),np.zeros((n,3))) for s in 'RL'}
def trunk3(p,hipP,H,C,Hd):
    p.set('root',np.eye(3)); p.set('hips',H,hipP); p.set('spine',slerp(H,C,.5)); p.set('chest',C); r=Rot.from_matrix(C.T@Hd).as_rotvec(); p.set('neck',C@Rot.from_rotvec(r*.45).as_matrix()); p.set('head',Hd)
# ------------------------------------------------ how deep is a point in the body (own shape in its own resting frames)
SHIELD=0
def body_d(p,X,arms=True):
    f=lambda b:(X-p.P[ix[b]])@p.R[ix[b]]+BP[ix[b]]
    a=f('chest'); y=1250-a[:,1]; yc=np.clip(y,415,690); d=B.loft(a[:,0],a[:,2],B.CW(yc),np.maximum(B.CF(yc),B.SF(yc)),B.CB(yc),2.25)*.92; d=np.where(y!=yc,np.hypot(np.maximum(d,0),y-yc),d)
    b=f('hips'); y2=1250-b[:,1]; yc=np.clip(y2,640,900); e=B.loft(b[:,0],b[:,2],B.CW(yc)+6,np.interp(yc,[640,740,900],[182,192,165]),B.CB(yc),2.3)*.92; e=np.where(y2!=yc,np.hypot(np.maximum(e,0),y2-yc),e); d=np.minimum(d,e)
    e=np.minimum(B.ell(b[:,0],y2,b[:,2],(-172,738,112),(56,64,46)),B.ell(b[:,0],y2,b[:,2],(214,800,42),(56,72,52))); d=np.minimum(d,e)          # pouch, purse
    c=f('head'); v=1250-c[:,1]; hx,hz=c[:,0],c[:,2]; q=np.stack([hx,v,hz],1); X_,f_,h_=HD.hf(hx,v,hz)
    h=np.minimum(B.ell(hx,v,hz,(0,295,0),(116,122,132)),np.minimum(B.ell(X_,h_,f_,(0,6,0),(208,26,214)),B.ell(X_,h_,f_,(0,45,-13),(158,66,150)))); h=np.minimum(h,B.ell(hx,v,hz,(0,335,-72),(142,82,108))); h=np.minimum(h,B.ell(hx,v,hz,(0,335,130),(92,100,60)))
    h=np.minimum(h,np.sqrt(((q[:,None]-HD.FP[::9][None])**2).sum(-1)).min(1)-34); h=np.minimum(h,B.ell(hx,v,hz,(0,285,190),(105,100,260))) if SHIELD else h; return np.minimum(d,h)      # shield: nothing passes in front of the face
def seg(a,b,n): t=np.linspace(0,1,n)[:,None]; return a*(1-t)+b*t
def arm_pts(S,U,F,s):
    a=np.linalg.norm(jt('forearm_',s)-jt('upperarm_',s)); b=np.linalg.norm(jt('hand_',s)-jt('forearm_',s)); E_=S+U*a; W=E_+F*b
    return np.vstack([seg(S+U*a*.62,E_,4),seg(E_,W,6),W+F*np.array([[35.],[75.]])]),np.array([62.,62,60,60, 60,64,76,74,64,46, 44,46])

def seq(cost,states,lam,scale):
    """cheapest closed path through the states: cost[frame,state] + lam*|change|^2"""
    N,K=cost.shape; X=np.asarray(states,float)/scale; T_=lam*((X[:,None]-X[None])**2).sum(-1); C=np.vstack([cost]*3); A=C[0].copy(); B_=[]
    for t in range(1,3*N): M=A[:,None]+T_; b=M.argmin(0); B_.append(b); A=M[b,np.arange(K)]+C[t]
    k=A.argmin(); path=[k]
    for b in B_[::-1]: k=b[k]; path.append(k)
    return np.array(states)[np.array(path[::-1])[N:2*N]]
def limb_d(X,a,b,ra,rb): u=np.clip((X-a)@(b-a)/((b-a)@(b-a)),0,1); return np.linalg.norm(X-a-u[:,None]*(b-a),axis=1)-(ra+(rb-ra)*u)
TS=np.r_[np.linspace(-600,-90,14),np.linspace(70,150,4),188.]; TR=np.r_[np.full(14,17.),np.full(4,22.),40.]                # the stick as a row of balls
LEGL=np.linalg.norm(jt('shin_','R')-jt('thigh_','R'))+np.linalg.norm(jt('foot_','R')-jt('shin_','R'))-.5
def low_return(P,Q,a=21,b=36):
    """after the stroke the source lifts the arm over the head; with this big head and hat it would cover the face, so the arm comes back in front of the chest"""
    A_,B_,C_=(P['Left'+k] for k in('Arm','ForeArm','Hand')); u=lambda i:B_[i]-A_[i]; f=lambda i:C_[i]-B_[i]; U0,U1,F0,F1=u(a),u(b),f(a),f(b); lu,lf=np.linalg.norm(U0),np.linalg.norm(F0); H0,H1=Q['LeftHand'][a].copy(),Q['LeftHand'][b].copy(); H=[Q['LeftHand'][i]@BLADE for i in range(len(A_))]; global BDIR
    for i in range(a+1,b):
        t=ss(0,1,(i-a)/(b-a)); s=np.sin(np.pi*t); U=n_(n_(U0)*(1-t)+n_(U1)*t+s*np.array([.1,-.15,1.3])); F=n_(n_(F0)*(1-t)+n_(F1)*t+s*np.array([.25,-.15,1.7])); H[i]=n_(n_(H[a])*(1-t)+n_(H[b])*t+s*np.array([.7,.7,.9])); B_[i]=A_[i]+U*lu; C_[i]=B_[i]+F*lf; Q['LeftHand'][i]=slerp(H0,H1,t)
    BDIR=H
def play(name,speed=0.,slide=None,fist=1.,bend=35,thr=.02,hip_dy=0.,legs_out=0.,wa=1.,prefer=None,lam=1.,grip=1.,loop=.3,amount=1.,press=4.,hands=None,pw=3.,sm=1.,hipadd=None,headfix=None,shield=0):
    global SHIELD; SHIELD=shield; import rig; slide=rig.SLIDE if slide is None else slide
    cyc=name!='die'; r,P,Q,n=load(name,loop,amount); N=n-1 if cyc else n; low_return(P,Q) if name=='attack' else None; o,k=feet(name,r,P,Q,n,legs_out,speed); info=plant(o,P,r,n,speed,thr) if cyc else lay(o,n); hip_dy+=0 if name=='run' or not cyc else np.mean([info[s][1][info[s][0]][:,1].mean() for s in 'RL']); hip=(P['Hips']-r['Hips'])*k+BP[ix['hips']]+[0,hip_dy,0]; dirs={}
    if hipadd is not None: hip=hip+hipadd
    if headfix is not None: Q['Head']=np.stack([a@b for a,b in zip(headfix,Q['Head'])])
    def base(i,arms=()):
        p=Pose(); trunk3(p,hip[i],Q['Hips'][i],Q['Spine'][i],Q['Head'][i])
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
    if not cyc:                                                                # lying down: the feet come along with the hips
        for i in range(N):
            for s in 'RL': S=base(i).pos('thigh_'+s); A=o[s][0]; v=A[i]-S; hz=np.hypot(v[0],v[2]); mx=np.sqrt(max((LEGL-3)**2-v[1]**2,100.)); A[i]=S+v*[min(1,mx/hz),1,min(1,mx/hz)] if hz>1 else A[i]
        for s in 'RL': o[s][0][:]=gf(o[s][0],1.,axis=0,mode='nearest')
    if name in('attack','cheer','run'):                                       # the long lunge: hips go down instead of stretching the legs
        for it in range(3): e=np.array([max(max(0,np.linalg.norm(o[s][0][i]-base(i).pos('thigh_'+s))-LEGL) for s in 'RL') for i in range(N)]); m_='wrap' if cyc else 'nearest'; hip[:N,1]-=gf(mf(e*1.25,5,mode=m_),2.,mode=m_); hip[-1]=hip[0] if cyc else hip[-1]
    al=np.arange(0,61,5.); be=np.arange(0,61,5.); ST=[(a,b) for a in al for b in be]   # outward turn of upper arm and of forearm
    note={}
    for s,S,q in SD:
        C_=np.zeros((N,len(ST))); UF=[]
        for i in range(N):
            p=base(i); Sh=p.pos('upperarm_'+s); ax=p.R[ix['chest']]@V3(0,0,1); U0,F0=n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]),n_(P[S+'Hand'][i]-P[S+'ForeArm'][i]); XX=[];uf=[]
            for a,b in ST: U=axis(ax,q*a)@U0; F=axis(ax,q*b)@F0; X,R_=arm_pts(Sh,U,F,s); XX.append(X); uf.append((U,F))
            XV=np.vstack(XX); d=(np.minimum(body_d(p,XV),XV[:,1]).reshape(len(ST),-1)-R_).min(1); C_[i]=[(a/18.)**2+(b/18.)**2+((a-b)/40.)**2 for a,b in ST]; C_[i]+=np.maximum(-press-d,0)**2*.12; UF.append(uf)
        pth=seq(C_,ST,lam,(12.,12.)) if cyc else seq(np.vstack([C_,C_[::-1]]),ST,lam,(12.,12.))[:N]; pth=gf(pth,1.,axis=0,mode='wrap' if cyc else 'nearest'); note[s]=pth; L=[]
        for i in range(N):
            p=base(i); ax=p.R[ix['chest']]@V3(0,0,1); a,b=pth[i]; U=axis(ax,q*a)@n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]); F=axis(ax,q*b)@n_(P[S+'Hand'][i]-P[S+'ForeArm'][i]); L.append((U,F))
        dirs[s]=L
    # hands: source turn, corrected for the different resting forearm; the turn of the hand with the stick is searched
    def hand(s,S,i):
        U,F=dirs[s][i]; f0=n_(jt('hand_',s)-jt('forearm_',s)); U0,F0=n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]),n_(P[S+'Hand'][i]-P[S+'ForeArm'][i])
        return swing(F0,F)@Q[S+'Hand'][i]@swing(f0,r[S+'Hand']-r[S+'ForeArm'])
    if hands: return hands(dict(base=base,dirs=dirs,hand=hand,N=N,o=o,info=info,hip=hip,P=P,Q=Q)),dict(note=note,info=info,k=k,hip=hip,o=o)
    HM=GRIP+SDV*(TS+slide)[:,None]; TH=np.arange(-180,180,12.); PH=np.linspace(-bend,bend,5); HS=[(t,f) for t in TH for f in PH]; C_=np.zeros((N,len(HS))); NB_=[]; f0=n_(jt('hand_','L')-jt('forearm_','L')); hd0=n_(SDV-f0*(SDV@f0)); bx=np.cross(f0,hd0); far=np.abs(TS+slide)>95
    if prefer=='blade': prefer=lambda i:BDIR[i]
    HX=[]
    for i in range(N):
        p=base(i); U,F=dirs['L'][i]; arm_dirs(p,'L',U,F,np.eye(3),0.); b0=p.R[ix['forearm_L']]; UL,FL=dirs['R'][i]; arm_dirs(p,'R',UL,FL,hand('R','Right',i)); W=p.P[ix['hand_L']]; H=hand('L','Left',i); rel=b0.T@H; q4=Rot.from_matrix(rel).as_quat(); tw=np.degrees(2*np.arctan2(q4[:3]@f0,q4[3])); NB_.append((b0,tw))
        XX=np.concatenate([W+(HM-jt('hand_','L'))@(b0@axis(f0,t)@axis(bx,f)).T for t,f in HS]); d=body_d(p,XX); g_=lambda nm:p.P[ix[nm]]
        eL=g_('forearm_R');wL=g_('hand_R'); d=np.minimum(d,limb_d(XX,eL,wL+(wL-eL)*.45,74,62)); d=np.minimum(d,limb_d(XX,g_('upperarm_R'),eL,64,62)); d=np.minimum(d,limb_d(XX,g_('upperarm_L'),g_('forearm_L'),64,62)); own=limb_d(XX,g_('forearm_L'),g_('hand_L'),70,66); own=np.where(np.tile(far,len(HS)),own,99.); d=np.minimum(d,own)
        for s in 'RL': d=np.minimum(d,limb_d(XX,g_('thigh_'+s),g_('shin_'+s),104,100)); d=np.minimum(d,limb_d(XX,g_('shin_'+s),g_('foot_'+s),94,72))
        d=np.minimum(d,XX[:,1]); d=(d.reshape(len(HS),-1)-TR).min(1); hx=np.array([b0@axis(f0,t)@axis(bx,f)@SDV for t,f in HS]); HX.append(hx); dw=lambda a:(a+180)%360-180
        C_[i]=np.array([(dw(t)/75.)**2*.5+(f/35.)**2*.5+(0 if prefer else (dw(t-tw)/80.)**2) for t,f in HS])+np.maximum(8-d,0)**2*.05
        if prefer: C_[i]+=pw*(1-hx@n_(prefer(i)))
        NB_[-1]+=(d,)
    X=np.array(HS); dt=np.abs((X[:,None,0]-X[None,:,0]+180)%360-180)/25.; T_=(dt**2+((X[:,None,1]-X[None,:,1])/25.)**2)*lam*sm; C3=np.vstack([C_]*3) if cyc else C_; A=C3[0].copy(); B_=[]
    for t in range(1,len(C3)): M=A[:,None]+T_; b=M.argmin(0); B_.append(b); A=M[b,np.arange(len(HS))]+C3[t]
    kk=A.argmin(); path=[kk]
    for b in B_[::-1]: kk=b[kk]; path.append(kk)
    path=np.array(path[::-1]); path=path[N:2*N] if cyc else path; md='wrap' if cyc else 'nearest'; note['stick_clear']=np.array([NB_[i][2][path[i]] for i in range(N)]); z=np.exp(1j*np.radians(X[path,0])); z=gf(z.real,1.2,mode=md)+1j*gf(z.imag,1.2,mode=md); th=np.degrees(np.angle(z)); ph=gf(X[path,1],1.2,mode=md); note['stick_turn']=np.stack([th,ph],1)
    ps=[]
    for i in range(N):
        p=base(i); U,F=dirs['L'][i]; b0=NB_[i][0]; RH=b0@axis(f0,th[i])@axis(bx,ph[i]); arm_dirs(p,'L',U,F,RH); U,F=dirs['R'][i]; arm_dirs(p,'R',U,F,hand('R','Right',i)); ps.append(finish(p,slide,fist))
    if cyc: ps.append(ps[0])
    return ps,dict(note=note,info=info,k=k,hip=hip,o=o)
