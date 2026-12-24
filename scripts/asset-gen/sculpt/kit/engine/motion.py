"""the shared movements (data/motions.json) on any figure, and tools to build own ones. World px, y up, left = +x."""
import json,os
from .rig import *
from .figure import HERE
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d as gf,maximum_filter1d as mf
SD=(('R','Right',-1),('L','Left',1))
WALK_SPEED,RUN_SPEED=.01717,.13682                                               # metres of ground per frame in the source clips (times leg factor k)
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
_C={}
def load(name,loop=.3,amount=1.,mirror=False):
    if 'm' not in _C: _C['m']=json.load(open(os.path.join(HERE,'data','motions.json')))
    m=_C['m'][name]; r={k:np.array(v) for k,v in m['rest'].items()}; Q={k:Rot.from_quat(v).as_matrix() for k,v in m['turn'].items()}; P={k:np.array(v) for k,v in m['spot'].items()}; n=len(P['Hips']); bl=np.array(m.get('blade',[0,0,1.]))
    if mirror: ot=lambda b:b.replace('Left','#').replace('Right','Left').replace('#','Right'); D=np.diag([-1.,1,1]); r,P=[{ot(b):v*[-1,1,1] for b,v in d.items()} for d in(r,P)]; Q={ot(b):D@v@D for b,v in Q.items()}; bl=bl*[-1,1,1]
    if amount<1:                                                               # closer to the average pose
        for b in P: a=P[b].mean(0); P[b]=a+(P[b]-a)*amount
        for b in Q: a=Rot.from_matrix(Q[b]).mean().as_matrix(); Q[b]=np.stack([slerp(a,q_,amount) for q_ in Q[b]])
    if name=='walk':                                                           # even pace: the ground runs back at one speed
        from scipy.spatial.transform import Slerp
        N=n-1; w=[];sp=[]
        for S in('Left','Right'):
            for j in('Foot','ToeBase'): d=lambda x:np.gradient(np.r_[x[N-3:N],x[:N],x[:3]])[3:-3]; h=P[S+j][:N,1]; vz=-d(P[S+j][:N,2]); w.append(np.exp(-np.maximum(h-np.percentile(h,12),0)/.004)*(vz>.006)); sp.append(vz)
        w=np.array(w); W_=w.sum(0); sp=gf((w*sp).sum(0),2.,mode='wrap')/np.maximum(gf(W_,2.,mode='wrap'),1e-6); dt=sp/sp.mean(); T_=np.r_[0,np.cumsum((dt+np.roll(dt,-1))/2)]; T_*=N/T_[-1]; T_[-1]=N; x=np.interp(np.arange(n),T_,np.arange(n)).clip(0,N); x0=np.arange(n)
        for b in P: P[b]=PchipInterpolator(x0,P[b])(x)
        for b in Q: Q[b]=Slerp(x0,Rot.from_matrix(Q[b]))(x).as_matrix()
    if name=='run':
        for a in r:                                                            # symmetric resting pose for the symmetric step
            if a.startswith('Left'): b=a.replace('Left','Right'); v=(r[a]+r[b]*[-1,1,1])/2; r[a]=v; r[b]=v*[-1,1,1]
        P,Q=smooth_run(P,Q,n)
    elif loop:
        e=max(2,round(loop*30)); u=ss(0,1,np.linspace(0,1,e))
        for b in P: P[b][-e:]=P[b][-e:]*(1-u[:,None])+P[b][0]*u[:,None]
        for b in Q: Q[b][-e:]=np.stack([slerp(Q[b][n-e+i],Q[b][0],u[i]) for i in range(e)])
    return r,P,Q,n,bl
def sole_world(rg,s,A,F,T): a,b=rg.sole[s]; J=rg.jt('toe',s)-rg.jt('foot',s); return np.vstack([A+a@F.T,A+F@J+(b-J)@T.T])
def feet(rg,r,P,Q,legs_out):
    leg=lambda q:np.mean([np.linalg.norm(q(a,s)-q(b,s)) for s in('R','L') for a,b in(('thigh','shin'),('shin','foot'))])*2
    sr=lambda k,s:r[dict(R='Right',L='Left')[s]+dict(thigh='UpLeg',shin='Leg',foot='Foot')[k]]; k=leg(rg.jt)/leg(sr); o={}
    for s,S,q in SD: flat=lambda v:v*[1,0,1]; fix=swing(flat(rg.jt('toe',s)-rg.jt('foot',s)),flat(r[S+'ToeBase']-r[S+'Foot'])); o[s]=[P[S+'Foot']*k+rg.jt('foot',s)-r[S+'Foot']*k+[q*legs_out,0,0],Q[S+'Foot']@fix,Q[S+'ToeBase']@fix]
    return o,k
def plant(rg,o,P,r,n,v,thr):
    """v: how far the ground runs back per frame. Contact is read from the source (ankle or toe joint as low as at rest)."""
    N=n-1; info={}
    for s,S,q in SD:
        A,F,T=o[s]; h=np.minimum(P[S+'Foot'][:N,1]-r[S+'Foot'][1],P[S+'ToeBase'][:N,1]-r[S+'ToeBase'][1]+(0 if v==0 else .0)); c=h<h.min()+thr
        if 0<v<40:                                                                        # walk: weight is on the foot only while it runs back with the ground
            Z=[gf(X_[:N,2],.8,mode='wrap') for X_ in(A,A+np.einsum('nij,j->ni',F,rg.jt('toe',s)-rg.jt('foot',s)))]; e_=np.min([np.abs((np.roll(z,-1)-np.roll(z,1))/2+v) for z in Z],0); c&=e_<.45*v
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
                dn=-(M[i]@rg.fwd(s))[1]; k=0.
                if isT: k=1. if c[i] else w[i]*.6
                elif dn<0: k=(1. if c[i-1] else .5) if c[i] else w[i]*.5
                elif dn<.2: k=w[i]*(1-dn/.2)
                if k>0: M[i]=slerp(M[i],swing(M[i][:,1],V3(0,1,0))@M[i],k)
        h=np.array([sole_world(rg,s,A[i],F[i],T[i]) for i in range(N)]); D=np.zeros((N,3)); D[:,1]=np.where(c,-h[:,:,1].min(1),0.); runs=[]; idx=np.where(c)[0]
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
        A[:N]+=D; hh=np.array([sole_world(rg,s,A[i],F[i],T[i])[:,1].min() for i in range(N)]); lf=np.zeros(N)
        for a in [i for i in range(N) if not c[i] and c[i-1]]:                             # every step clears the ground
            l=[a]
            while not c[(l[-1]+1)%N]: l.append((l[-1]+1)%N)
            lf[l]=min(16.,2.5*len(l))*np.sin(np.pi*(np.arange(len(l))+1)/(len(l)+1))
        A[:N,1]+=np.where(c,0,np.maximum(lf-hh,0)); F[N]=F[0];T[N]=T[0];A[N]=A[0]; info[s]=(c,D)
    return info

def seq(cost,D2,lam,closed=True):
    """cheapest path through the states: cost[frame,state] + lam*D2[state,state]; closed = the end meets the beginning"""
    N,K_=cost.shape; C=np.vstack([cost]*3) if closed else cost; A=C[0].copy(); B_=[]
    for t in range(1,len(C)): M=A[:,None]+lam*D2; b=M.argmin(0); B_.append(b); A=M[b,np.arange(K_)]+C[t]
    k=A.argmin(); path=[k]
    for b in B_[::-1]: k=b[k]; path.append(k)
    p=np.array(path[::-1]); return p[N:2*N] if closed else p
def settle(rg,ps,ii):
    """a lying body rests on two places on both sides of its middle: tips every frame of a fall so that head and feet both come down"""
    from scipy.spatial import ConvexHull
    A=np.zeros((len(ps),3)); C=[]
    for i,p in enumerate(ps):
        X=rg.skin(p,ii); C.append(X.mean(0)); up=p.at('head')[0]-(p.at('foot_R')[0]+p.at('foot_L')[0])/2; w=ss(.75,.35,abs(up[1])/np.linalg.norm(up))
        if w<=0: continue
        d=n_(up*[1,0,1]); Q=np.c_[(X-C[-1])@d,X[:,1]]; h=Q[ConvexHull(Q).vertices]; h=np.vstack([h,h[:1]]); g=0.
        for a,b in zip(h[:-1],h[1:]):                                            # counter-clockwise: the lower side runs to the right
            if a[0]<=0<b[0]: g=np.arctan2(b[1]-a[1],b[0]-a[0])
        A[i]=np.cross(d,[0,1,0])*(-g*w)                                          # turn that brings this side level with the ground
    A=gf(A,2.,axis=0,mode='nearest')
    for p,a,c in zip(ps,A,C):
        if np.abs(a).max()>1e-4: T=Rot.from_rotvec(a).as_matrix(); p.P=c+(p.P-c)@T.T; p.R=[T@r for r in p.R]
def limb_d(X,a,b,ra,rb): u=np.clip((X-a)@(b-a)/((b-a)@(b-a)),0,1); return np.linalg.norm(X-a-u[:,None]*(b-a),axis=1)-(ra+(rb-ra)*u)
TORSO=('head','neck','chest','spine','hips'); LEGS=('thigh_R','thigh_L','shin_R','shin_L')
def play(rg,body,name,speed=0.,thr=.02,hip_dy=0.,legs_out=0.,lam=1.,grip=(1.,1.),loop=.3,amount=1.,press=4.,hang=None,mirror=False,lie=False,calm=1.,arms=None,hand='R',tool_lam=1.,arm_in=0.,loops=True,clip=None,plantfeet=True,lean=0.,arm_back=None):
    """clip `name` on this figure. speed: ground px per frame. hang: tool -> direction (or function of u 0..1) in which its axis should point; 'blade': as the weapon of the source.
    press: how far cloth may be squeezed by the arms. arms(p,u,i): replaces the arms (carrying). arm_in: degrees the arms are brought closer to the body. arm_back: degrees an upper arm may swing behind the chest (with a cape: 10-15). lie: the body touches the ground (falling)."""
    r,P,Q,n,blade=load(name,loop,amount,mirror); N=n-1; F_=rg.F; o,k=feet(rg,r,P,Q,legs_out); info=None; smooth=dict(mode='wrap' if loops else 'nearest')
    if plantfeet: info=plant(rg,o,P,r,n,speed,thr); hip_dy+=0 if name=='run' else np.mean([info[s][1][info[s][0]][:,1].mean() for s in 'RL' if info[s][0].any()])
    hip=(P['Hips']-r['Hips'])*k+rg.jt('hips')+[0,hip_dy,0]; L_=E(lean,0,0)
    def base(i):
        p=Pose(rg); C=L_@Q['Spine'][i]; p.trunk(hip[i],Q['Hips'][i],C,slerp(C,Q['Head'][i],calm))
        for s,S,q in SD: p.clav(s,15*ss(-.35,.95,n_(P[S+'ForeArm'][i]-P[S+'Arm'][i])[1]))
        for s,S,q in SD: A,F,T=o[s]; p.leg(s,A[i],F[i],n_(P[S+'Leg'][i]-(P[S+'UpLeg'][i]+P[S+'Foot'][i])/2)+F[i][:,2]*.25,toeR=T[i])
        return p
    LEGL={s:np.linalg.norm(rg.jt('shin',s)-rg.jt('thigh',s))+np.linalg.norm(rg.jt('foot',s)-rg.jt('shin',s))-.5 for s in 'RL'}
    if name=='walk':                                                           # heel of the back foot rises instead of stretching the leg
        rs=lambda: np.array([[max(0,np.linalg.norm(o[s][0][i]-base(i).pos('thigh_'+s))-LEGL[s]) for s in 'RL'] for i in range(N)])
        hip[:,1]-=15.; hz={s:np.array([base(i).pos('thigh_'+s)[2] for i in range(N)]) for s in 'RL'}
        for it in range(5):
            e=rs()
            for a_,s in enumerate('RL'):
                A,F,T=o[s]; J=rg.jt('toe',s)-rg.jt('foot',s); ph=np.where((A[:N,2]<hz[s]-25),np.clip(e[:,a_]/1.1,0,12),0.); ph=gf(ph,1.2,mode='wrap')
                for i in range(N): ball=A[i]+F[i]@J; F[i]=F[i]@axis(rg.lat(s),ph[i]); A[i]=ball-F[i]@J
                A[N]=A[0];F[N]=F[0]
    if plantfeet:
        e=np.array([max(max(0,np.linalg.norm(o[s][0][i]-base(i).pos('thigh_'+s))-LEGL[s]) for s in 'RL') for i in range(N)]); d=gf(mf(np.maximum(e-2,0),5,**smooth),2.5,**smooth); hip[:N,1]-=d; hip[N]=hip[0] if loops else hip[N]-[0,d[-1],0]
    BD=[base(i) for i in range(N if loops else n)]; NF=len(BD); dirs={}; note={}; jl=lambda a,b,s:np.linalg.norm(rg.jt(a,s)-rg.jt(b,s))
    def UF(S,i):
        U,F=n_(P[S+'ForeArm'][i]-P[S+'Arm'][i]),n_(P[S+'Hand'][i]-P[S+'ForeArm'][i])
        if arm_back is not None: z=(L_@Q['Spine'][i])[:,2]; m=np.sin(np.radians(arm_back)); w=lambda v,m:n_(v+z*max(0,-(v@z)-m)); U,F=w(U,m),w(F,m+.15)
        return U,F
    if arms is None:
        al=np.arange(-arm_in,61,5.); ST=np.array([(a,b) for a in al for b in al]); D2=((ST[:,None]-ST[None])**2).sum(-1)/144.
        for s,S,q in SD:                                                        # both arm bones turn outwards just as far as the body asks
            C_=np.zeros((NF,len(ST))); m=rg.arm[s]; a_,b_=jl('upperarm','forearm',s),jl('forearm','hand',s); R_=np.array(m['ru']+m['rf']+m['rh']); sel=(slice(None),)
            for i in range(NF):
                p=BD[i]; Sh=p.pos('upperarm_'+s); ax=p.R[rg.ix['chest']]@V3(0,0,1); U0,F0=UF(S,i); Us=np.stack([axis(ax,q*a)@U0 if a else U0 for a in al]); Fs=np.stack([axis(ax,q*b)@F0 if b else F0 for b in al]); ia=np.repeat(np.arange(len(al)),len(al)); ib=np.tile(np.arange(len(al)),len(al)); U=Us[ia];F=Fs[ib]; El=Sh+U*a_; Wr=El+F*b_
                X=np.concatenate([Sh+U[:,None]*a_*np.array(m['tu'])[None,:,None],El[:,None]+F[:,None]*b_*np.array(m['tf'])[None,:,None],Wr[:,None]+F[:,None]*np.array(m['th'])[None,:,None]],1); d=(body.dist(p,X.reshape(-1,3),TORSO+(LEGS if lie else ())).reshape(len(ST),-1)-R_).min(1)
                C_[i]=((ST+arm_in)[:,0]/18.)**2*(1 if not arm_in else .5)+((ST+arm_in)[:,1]/18.)**2*(1 if not arm_in else .5)+((ST[:,0]-ST[:,1])/40.)**2+np.maximum(-press-d,0)**2*.12
            pth=ST[seq(C_,D2,lam,loops)]; pth=gf(pth,1.,axis=0,**smooth); note['arm_out_'+s]=(round(float(pth.min())),round(float(pth.max()))); L=[]
            for i in range(NF): ax=BD[i].R[rg.ix['chest']]@V3(0,0,1); U0,F0=UF(S,i); L.append((axis(ax,q*pth[i,0]+1e-9)@U0,axis(ax,q*pth[i,1]+1e-9)@F0))
            dirs[s]=L
        def follow(s,S,i): U,F=dirs[s][i]; f0=n_(rg.jt('hand',s)-rg.jt('forearm',s)); return swing(UF(S,i)[1],F)@Q[S+'Hand'][i]@swing(f0,r[S+'Hand']-r[S+'ForeArm'])
        hands={s:[follow(s,S,i) for i in range(NF)] for s,S,q in SD}
        for tn,t in F_.tools.items():                                           # hands with a tool: search the turn that keeps it off body, legs and ground
            if clip in t['hide'] or ('only' in t and clip not in t['only']): continue
            s=t['hand']; S='Right' if s=='R' else 'Left'; HX=upd(t['axis']); fc=upd(t['face']); HM=rg.toolpts[tn]; hj=rg.jt('hand',s); f0=n_(hj-rg.jt('forearm',s)); want=(hang or {}).get(tn) if isinstance(hang,dict) else hang; oth='L' if s=='R' else 'R'; C_=[];CR=[]
            if want is None and tn in getattr(F_,'hang',{}): want=F_.hang[tn].get(clip)
            if isinstance(want,str):                                             # weapon of the source clip: axis and edge given, only small tilts allowed
                HS=np.array([(a,b,0.) for a in np.arange(-60,61,12.) for b in np.arange(-60,61,12.)]); D2=((HS[:,None]-HS[None])**2).sum(-1)/20.**2
            else: HS=np.array([(a,b,0.) for a in np.arange(-180,180,15.) for b in np.arange(-35,36,17.5)]); D2=(np.abs((HS[:,None,0]-HS[None,:,0]+180)%360-180)/25.)**2+((HS[:,None,1]-HS[None,:,1])/25.)**2
            hd0=n_(HX-f0*(HX@f0)); bx=np.cross(f0,hd0)
            def mk(i,j,b0):
                if isinstance(want,str): H=two(HX,fc,Q[S+'Hand'][i]@blade,Q[S+'Hand'][i]@n_(r[S+'Hand']-r[S+'ForeArm'])); ex=H@fc; sx=np.cross(H@HX,ex); return axis(ex,j[0]+1e-9)@axis(sx,j[1]+1e-9)@H
                return b0@axis(f0,j[0]+1e-9)@axis(bx,j[1]+1e-9)
            B0=[]
            for i in range(NF):
                p=BD[i]; U,F=dirs[s][i]; p.arm_dirs(s,U,F,np.eye(3),0.); b0=p.R[rg.ix['forearm_'+s]].copy(); p.arm_dirs(oth,*dirs[oth][i],hands[oth][i]); W=p.P[rg.ix['hand_'+s]].copy(); B0.append(b0); RR=np.stack([mk(i,j,b0) for j in HS]); X=(np.einsum('kij,nj->kni',RR,HM-hj)+W).reshape(-1,3); d=body.dist(p,X,TORSO+LEGS+('foot_R','foot_L')); g=lambda nm:p.P[rg.ix[nm]]; mo=rg.arm[oth]
                eo,wo=g('forearm_'+oth),g('hand_'+oth); d=np.minimum(d,limb_d(X,eo,wo+(wo-eo)*.45,mo['rf'][0],mo['rh'][0])); d=np.minimum(d,limb_d(X,g('upperarm_'+oth),eo,mo['ru'][1],mo['ru'][-1])); d=np.minimum(d,limb_d(X,g('upperarm_'+s),g('forearm_'+s),rg.arm[s]['ru'][1],rg.arm[s]['ru'][-1])); d=np.minimum(d,X[:,1]); d=d.reshape(len(HS),-1).min(1); CR.append(d); hx=RR@HX; dw=lambda a:(a+180)%360-180
                if isinstance(want,str): c=(HS[:,0]/40.)**2+(HS[:,1]/40.)**2
                else:
                    rel=Rot.from_matrix(b0.T@hands[s][i]).as_quat(); tw=np.degrees(2*np.arctan2(rel[:3]@f0,rel[3])); c=(dw(HS[:,0])/75.)**2*.7+(HS[:,1]/30.)**2*.6
                    if want is None: c+=(dw(HS[:,0]-tw)/80.)**2
                    else: c+=3*(1-hx@n_(np.asarray(want(i/N) if callable(want) else want,float)))
                C_.append(c+np.maximum(10-d,0)**2*.05)
            path=seq(np.array(C_),D2,tool_lam,loops); note['tool_clear_'+tn]=round(float(min(CR[i][path[i]] for i in range(NF)))); X=HS[path]; sg=1.3 if not isinstance(want,str) else .9; z=np.exp(1j*np.radians(X[:,0])); z=gf(z.real,sg,**smooth)+1j*gf(z.imag,sg,**smooth); th=np.degrees(np.angle(z)); ph=gf(X[:,1],sg,**smooth); hands[s]=[mk(i,(th[i],ph[i]),B0[i]) for i in range(NF)]
    ps=[]
    for i in range(NF):
        p=base(i)
        if arms is None:
            for s in 'RL': p.arm_dirs(s,*dirs[s][i],hands[s][i])
        else: arms(p,i/N,i)
        p.finish(clip or name,grip); ps.append(p)
    if lie:                                                                     # falling: the lowest point of the body lies on the ground, never under it
        keep=np.isin(rg.M['id'],[i for i,q in enumerate(F_.parts) if q.group not in('prop',) and not q.loose]); ii=np.where(keep)[0][::2]
        settle(rg,ps,ii); lo=np.array([rg.skin(p,ii)[:,1].min() for p in ps]); lo=np.where(lo>0,gf(lo,1.5,mode='nearest'),lo)
        for p,y in zip(ps,lo): p.P=p.P+np.array([0,-y,0]); 
    if loops: ps.append(ps[0])
    ps[0].loops=loops; ps[0].speed=speed; return ps,dict(note=note,info=info,k=k)
# ------------------------------------------------ building own clips
def keys(ts,vs): return PchipInterpolator(ts,vs,axis=0)
sn=lambda a:np.sin(2*np.pi*a); cs=lambda a:np.cos(2*np.pi*a)
def stand(rg,S,x=None,z=None,phi=0.,yaw=0.,lift=0.):
    """standing foot: x outwards, z forward (default as built); phi>0 heel up, <0 toe up; returns ankle, turn, toe bend for Pose.leg"""
    q=-1 if S=='R' else 1; A0=rg.jt('foot',S); x=abs(A0[0]) if x is None else x; z=A0[2] if z is None else z; Y=axis(V3(0,1,0),-q*yaw+1e-9); J=rg.jt('toe',S)-A0; H=rg.sole[S][0][:2].mean(0); c=V3(q*x,A0[1],z); R=Y@axis(rg.lat(S),phi+1e-9)
    if phi>=0: a=c+Y@J-R@J; t=-phi
    else: a=c+Y@H-R@H; t=0.
    return a+V3(0,lift,0),R,t
def own(rg,f,frames,loops=True,clip='',grip=(1.,1.)):
    """clip from a function f(p,t) that fills a Pose for t 0..1"""
    ps=[]
    for i in range(frames+(0 if loops else 1)): p=Pose(rg); f(p,i/frames); ps.append(p.finish(clip,getattr(p,'grip',grip)))
    if loops: ps.append(ps[0])
    ps[0].loops=loops; ps[0].speed=0.; return ps,dict(note={},info=None,k=1.)
