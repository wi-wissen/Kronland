"""skeleton, weights, poses. World here: figure px, x right as seen (his left), y UP from the ground, z front."""
import numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.spatial import cKDTree
from .sdf import ss
from .figure import UNIT,GROUND
K=UNIT
up=lambda p:np.array([p[0],GROUND-p[1],p[2]],float)
upd=lambda d:np.array([d[0],-d[1],d[2]],float)
V3=lambda *a:np.array(a,float)
n_=lambda v:v/np.linalg.norm(v)
def E(x=0,y=0,z=0): return Rot.from_euler('YXZ',[y,x,z],degrees=True).as_matrix()
def axis(a,deg): return Rot.from_rotvec(n_(np.asarray(a,float))*np.radians(deg)).as_matrix()
def swing(a,b): a,b=n_(a),n_(b); v=np.cross(a,b); n=np.linalg.norm(v); return np.eye(3) if n<1e-7 else Rot.from_rotvec(v/n*np.arctan2(n,a@b)).as_matrix()
def slerp(A_,B_,t): return A_@Rot.from_rotvec(Rot.from_matrix(A_.T@B_).as_rotvec()*t).as_matrix()
def frame(d,n): d=n_(d); n=n_(n-d*(n@d)); return np.stack([d,n,np.cross(d,n)],1)
def two(a0,b0,a1,b1): """turn that brings a0 to a1 and b0 as near as possible to b1"""; return frame(a1,b1)@frame(a0,b0).T
def twobone(S,T,pole,r0,r1,r2,n0,sgn):
    a,b=np.linalg.norm(r1-r0),np.linalg.norm(r2-r1); d=T-S; L=np.linalg.norm(d); Lc=min(L,(a+b)*.9985); d=d/L; ca=np.clip((a*a+Lc*Lc-b*b)/(2*a*Lc),-1,1); pp=n_(pole-d*(pole@d)); M=S+d*a*ca+pp*a*np.sqrt(1-ca*ca); Te=S+d*Lc; n1=n_(np.cross(pp,d))*sgn; return frame(M-S,n1)@frame(r1-r0,n0).T, frame(Te-M,n1)@frame(r2-r1,n0).T, L-Lc
SIDES=(('R',-1),('L',1))
class Rig:
    def __init__(s,F,M=None):
        s.F=F; s.BN=[];s.BP=[];s.BA=[]; J=F.J; j=lambda n,S:(np.array(J[n+'_'+S],float) if n+'_'+S in J else np.array(J[n],float)*[1 if S=='L' else -1,1,1])
        def bone(n,p,pos,isup=False): s.BN.append(n); s.BA.append(s.BN.index(p) if p else -1); s.BP.append(np.array(pos,float) if isup else up(pos))
        bone('root',None,(0,GROUND,0)); bone('hips','root',J['hips']); bone('spine','hips',J['spine']); bone('chest','spine',J['chest']); bone('neck','chest',J['neck']); bone('head','neck',J['head']); s.fa={}
        for S,q in SIDES:
            bone('clavicle_'+S,'chest',j('clavicle',S)); bone('upperarm_'+S,'clavicle_'+S,j('shoulder',S)); bone('forearm_'+S,'upperarm_'+S,j('elbow',S)); bone('hand_'+S,'forearm_'+S,j('wrist',S)); bone('thigh_'+S,'hips',j('thigh',S)); bone('shin_'+S,'thigh_'+S,j('knee',S)); bone('foot_'+S,'shin_'+S,j('ankle',S)); bone('toe_'+S,'foot_'+S,j('toe',S)); d=j('toe',S)-j('ankle',S); s.fa[S]=np.arctan2(abs(d[0]),d[2])
        # ---- fingers: four together in two joints, thumb in two
        s.hand={}
        for S,q in SIDES:
            h=F.hands.get(S) if F.hands else None
            if not h: continue
            mir=np.array([1. if q>0 else -1.,1,1]) if h.get('side','L')=='L' else np.ones(3); c=[np.array(f)*mir for f in h['fingers']]; t=np.array(h['thumb'])*mir; kn=np.mean([f[0] for f in c],0); ta=h.get('tipat',2 if len(c[0])==4 else 2.85); tp=np.mean([[np.interp(ta-1,np.arange(len(f)),f[:,k]) for k in range(3)] for f in c],0)
            w=j('wrist',S); ea=n_(upd(kn-w)); ec=upd(np.array(h['palm'],float)*mir) if 'palm' in h else upd(np.mean([f[-1]-f[0] for f in c],0)); ec=n_(ec-ea*(ec@ea)); c=[np.vstack([f[0]+(w-f[0])*.3,f]) for f in c]
            bone('fingers_'+S,'hand_'+S,kn); bone('fingertips_'+S,'fingers_'+S,tp); bone('thumb_'+S,'hand_'+S,t[min(1,len(t)-1)]*.7+t[0]*.3); bone('thumbtip_'+S,'thumb_'+S,t[2]); s.hand[S]=dict(c=[np.array([up(p) for p in f]) for f in c],t=np.array([up(p) for p in t]),ea=ea,ec=ec,ax=n_(np.cross(ea,ec)),fist=h.get('fist',(66,98)),tipat=ta,thumb=h.get('close',(22,45)))
        for n,t in F.tools.items(): bone('tool_'+n,'hand_'+t['hand'],t['grip'])
        for n,t in F.props.items(): bone('prop_'+n,'root',t['pos'])
        for c in F.cloth: c.bones(s,bone)
        s.BP=np.array(s.BP); s.BA=np.array(s.BA); s.NB=len(s.BN); s.ix={n:i for i,n in enumerate(s.BN)}; s.OFF=np.array([s.BP[i]-(s.BP[s.BA[i]] if s.BA[i]>=0 else 0) for i in range(s.NB)]); s.sole=None
        if M is not None: s.fit(M)
    def jt(s,n,S=None): return s.BP[s.ix[n+'_'+S if S else n]]
    def fwd(s,S): q=-1 if S=='R' else 1; return V3(q*np.sin(s.fa[S]),0,np.cos(s.fa[S]))
    def lat(s,S): q=-1 if S=='R' else 1; return V3(np.cos(s.fa[S]),0,-q*np.sin(s.fa[S]))
    # ------------------------------------------------ weights
    def rule(s,bind,P):
        """weights [n,NB] of the points P (world, y up) by the bind rule of a part"""
        ix=s.ix; n=len(P); W=np.zeros((n,s.NB)); x,y,z=P.T; F=s.F; par=None
        if callable(bind):
            for b,w in bind(np.stack([x,GROUND-y,z],1)).items(): W[:,ix[b]]+=w
            return W
        if isinstance(bind,tuple): bind,par=bind[0],bind[1]
        if '+' in bind:
            a,b=bind.split('+'); c=next(c for c in F.cloth if c.name==b); w,sh=c.weights(s,P); return s.rule(a,P)*(1-sh[:,None])+w*sh[:,None]
        if bind.split(':')[0]=='cloth': c=next(c for c in F.cloth if c.name==bind.split(':')[1]); return c.weights(s,P)[0]
        if bind.split(':')[0] in('tool','prop'): W[:,ix[bind.replace(':','_')]]=1; return W
        if bind in ix: W[:,ix[bind]]=1; return W
        row=GROUND-y; R=lambda b:GROUND-s.jt(b)[1]; side=[(S,q,(x*q>0).astype(float)) for S,q in SIDES]
        if bind=='neck':
            a,b=R('neck'),R('head'); h=ss(a+7,b,row); c=ss(a+9,a-21,row); W[:,ix['chest']]=1-c; W[:,ix['head']]=h*c; W[:,ix['neck']]=(1-h)*c
        elif bind=='trunk':
            a,b=R('spine'),R('chest'); k=(a-b)/107.; hp=ss(a-50*k,a+8*k,row); ch=1-ss(b-75*k,b+57*k,row); ch=np.minimum(ch,1-hp); sh=s.jt('upperarm','L'); cl=.35*ss(.70*sh[0],1.06*sh[0],np.abs(x))*ss(GROUND-sh[1]+56,GROUND-sh[1]-24,row); W[:,ix['hips']]=hp; W[:,ix['spine']]=1-hp-ch; W[:,ix['chest']]=ch*(1-cl)
            for S,q,o in side: W[:,ix['clavicle_'+S]]=ch*cl*o
        elif bind=='drape':                                                     # cape on the shoulders: the outside goes with the upper arm like the sleeve below it
            sh,el=s.jt('upperarm','L'),s.jt('forearm','L'); ax=np.abs(x); X_=np.stack([ax,GROUND-row,z],1); t=np.clip((X_-sh)@(el-sh)/((el-sh)@(el-sh)),0,1); da=np.linalg.norm(X_-sh-t[:,None]*(el-sh),axis=1)-50; dt=ax-.95*sh[0]
            u=.95/(1+np.exp((da-dt)/12.))*ss(.8*sh[0],1.1*sh[0],ax)*ss(-125,-60,z); cl=.6*ss(.4*sh[0],1.1*sh[0],ax)*(1-u/.95)*ss(GROUND-sh[1]+140,GROUND-sh[1]+20,row); W[:,ix['chest']]=1-u-cl*.5
            for S,q,o in side: W[:,ix['upperarm_'+S]]+=o*u; W[:,ix['clavicle_'+S]]+=o*cl*.5
            W[:,ix['chest']]+=1-W.sum(1)
        elif bind=='arm':                                                       # sleeve: par=(t0,t1,max share of the forearm)
            t0,t1,mx=par or(-34,34,1.)
            for S,q,o in side:
                e=s.jt('forearm',S); ax=n_(s.jt('hand',S)-e); d=(P-e)@ax; w=mx*ss(t0,t1,d); sh=s.jt('upperarm',S); cl=.0; W[:,ix['upperarm_'+S]]+=o*(1-w)*(1-cl); W[:,ix['forearm_'+S]]+=o*w
        elif bind in('forearm','shin','thigh','upperarm','foot'):
            for S,q,o in side: W[:,ix[bind+'_'+S]]=o
        elif bind=='hand':
            for S,q,o in side:
                h=s.jt('hand',S); ax=n_(h-s.jt('forearm',S)); e=ss(-22,16,(P-h)@ax); W[:,ix['forearm_'+S]]+=o*(1-e)
                if S in s.hand:
                    f=s.fingers(S,P); W[:,ix['hand_'+S]]+=o*e*(1-f.sum(0)); [W.__setitem__((slice(None),ix[b+S]),W[:,ix[b+S]]+o*e*v) for b,v in zip(('fingers_','fingertips_','thumb_','thumbtip_'),f)]
                else: W[:,ix['hand_'+S]]+=o*e
        elif bind=='legs':
            T,Kn=R('thigh_L'),R('shin_L'); tx=s.jt('thigh','L')[0]; th=ss(T-45,T+90,row-.18*np.clip(np.abs(x)-tx,-60,80)+.22*np.clip(z+12,-90,90)); kn=ss(Kn-50,Kn+48,row); W[:,ix['hips']]=1-th
            for S,q in SIDES: sd=ss(-26,26,x*q); W[:,ix['thigh_'+S]]=sd*th*(1-kn); W[:,ix['shin_'+S]]=sd*th*kn
        elif bind=='boot':
            for S,q,o in side:
                a=s.jt('foot',S); f=(P-a)@s.fwd(S); f1=(s.jt('toe',S)-a)@s.fwd(S); r=GROUND-a[1]; an=ss(r-52,r+18,row+.1*f); to=ss(f1-22,f1+22,f)*ss(r-30,r+30,row); W[:,ix['shin_'+S]]+=o*(1-an); W[:,ix['foot_'+S]]+=o*an*(1-to); W[:,ix['toe_'+S]]+=o*an*to
        else: raise ValueError('unknown bind rule '+str(bind))
        return W
    def fingers(s,S,P):
        h=s.hand[S]
        def near(c):
            best=np.full(len(P),1e9);t=np.zeros(len(P))
            for i in range(len(c)-1): a,b=c[i],c[i+1]; u=np.clip((P-a)@(b-a)/((b-a)@(b-a)),0,1); d=np.linalg.norm(P-a-u[:,None]*(b-a),axis=1); k=d<best; best[k]=d[k]; t[k]=i+u[k]
            return best,t
        r=[near(c) for c in h['c']]; D=np.stack([q[0] for q in r]); k=D.argmin(0); i=np.arange(len(P)); d=D[k,i]; t=np.stack([q[1] for q in r])[k,i]; dt,tt=near(h['t']); th=ss(-4,4,(d-1)-dt); ta=h['tipat']; a=ss(.7,1.4,t)*(1-th); b=ss(ta-.45,ta+.4,t); c=ss(.6,1.4,tt)*th; e=ss(1.6,2.4,tt); return np.stack([a*(1-b),a*b,c*(1-e),c*e])
    def weights(s,M,F=None):
        P=M['p']/K; W=np.zeros((len(P),s.NB))
        for i,p in enumerate(s.F.parts):
            m=M['id']==i
            if m.any(): W[m]=s.rule(p.bind,P[m])
        W/=W.sum(1,keepdims=True); J=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,J,1); w[w<.004]=0; w/=w.sum(1,keepdims=True); J[w==0]=0; return J,w
    # ------------------------------------------------ what the figure measures itself: soles, arm thickness, tool points
    def fit(s,M):
        s.M=M; s.J,s.w=s.weights(M); P=M['p']/K; pt=s.F.parts; s.sole={}; bt=np.isin(M['id'],[i for i,p in enumerate(pt) if p.bind=='boot']); s.W=np.zeros((len(P),s.NB)); np.add.at(s.W,(np.arange(len(P))[:,None],s.J),s.w)
        for S,q in SIDES:
            a=s.jt('foot',S); m=bt&(P[:,0]*q>0)&(P[:,1]<7); L=P[m]-a; f,l=L@s.fwd(S),L@s.lat(S); f1=(s.jt('toe',S)-a)@s.fwd(S); w=lambda u,v:V3(0,-a[1],0)+s.fwd(S)*u+s.lat(S)*v
            def ex(c,h=22):
                k=np.abs(f-c)<h; k=k if k.any() else np.abs(f-c)<60; return [w(c,l[k].min()),w(c,l[k].max())]
            s.sole[S]=(np.array(ex(f.min()+6)+ex(f1-6)),np.array(ex(f1+(f.max()-f1)*.35)+ex(f.max()-10))) if m.any() else (np.array([w(-60,-25),w(-60,25),w(60,-30),w(60,30)]),np.array([w(100,-30),w(100,30),w(140,-15),w(140,15)]))
        s.arm={}
        for S,q in SIDES:
            u,e,h=(s.jt(n,S) for n in('upperarm','forearm','hand')); own=s.W[:,[s.ix[n+'_'+S] for n in('upperarm','forearm')]].sum(1)>.5; hd=s.W[:,[s.ix['hand_'+S]]+([s.ix[b+S] for b in('fingers_','fingertips_','thumb_','thumbtip_')] if S in s.hand else [])].sum(1)>.6
            def rad(a,b,t,sel,df,k_=.8):
                c=a+(b-a)*t; ax=n_(b-a); L=P[sel]-c; d=L@ax; k=np.abs(d)<22; r=np.linalg.norm(L-d[:,None]*ax,axis=1)[k]; return float(np.percentile(r,55))*k_ if k.sum()>6 else df*k_
            ts=[.62,.75,.88,1.]; tf=[0,.2,.4,.6,.8,1.]; reach=np.percentile((P[hd]-h)@n_(h-e),92) if hd.any() else 80.; s.arm[S]=dict(tu=ts,tf=tf,ru=[rad(u,e,t,own,55) for t in ts],rf=[rad(e,h,t,own,45) for t in tf],rh=[rad(h,h+n_(h-e)*100,t*reach/100,hd,38,.68) for t in(.4,.85)],th=[.4*reach,.85*reach])
        s.toolpts={}
        for n,t in s.F.tools.items():
            m=np.isin(M['id'],[i for i,p in enumerate(pt) if p.bind=='tool:'+n]); Q=P[m]; g=up(t['grip']); Q=Q[np.linalg.norm(Q-g,axis=1)>58]
            if len(Q)>70:                                                        # farthest points
                k=[int(np.argmax(np.linalg.norm(Q-g,axis=1)))]; d=np.linalg.norm(Q-Q[k[0]],axis=1)
                for _ in range(69): k.append(int(d.argmax())); d=np.minimum(d,np.linalg.norm(Q-Q[k[-1]],axis=1))
                Q=Q[k]
            s.toolpts[n]=Q
    def skin(s,ps,sel=None):
        M=s.M; i=slice(None) if sel is None else sel; p=M['p'][i]/K; J,w=s.J[i],s.w[i]; R=np.array(ps.R)*ps.S[:,None,None]; o=np.zeros_like(p)
        for k in range(4): j=J[:,k]; o+=w[:,k:k+1]*(np.einsum('ijk,ik->ij',R[j],p-s.BP[j])+ps.P[j])
        return o
class Pose:
    """global turns and places of all bones, built from the top down"""
    def __init__(s,rig): s.r=rig; s.R=[np.eye(3) for _ in range(rig.NB)]; s.P=rig.BP.copy(); s.S=np.ones(rig.NB); s.miss=0.
    def set(s,n,Rg,pos=None): r=s.r; i=r.ix[n]; p=r.BA[i]; s.R[i]=Rg; s.P[i]=(s.P[p]+s.R[p]@r.OFF[i] if p>=0 else r.BP[i]) if pos is None else pos
    def loc(s,n,Rl): s.set(n,s.R[s.r.BA[s.r.ix[n]]]@Rl)
    def pos(s,n): r=s.r; i=r.ix[n]; return s.P[r.BA[i]]+s.R[r.BA[i]]@r.OFF[i]
    def at(s,n): i=s.r.ix[n]; return s.P[i],s.R[i]
    def trunk(s,hip,hipR,chestR,headR,spineR=None):
        s.set('root',np.eye(3)); s.set('hips',hipR,hip); s.set('spine',slerp(hipR,chestR,.5) if spineR is None else spineR); s.set('chest',chestR); r=Rot.from_matrix(chestR.T@headR).as_rotvec(); s.set('neck',chestR@Rot.from_rotvec(r*.45).as_matrix()); s.set('head',headR)
    def clav(s,S,rise,fwd=0): q=-1 if S=='R' else 1; s.loc('clavicle_'+S,E(0,fwd*q,rise*q))
    def leg(s,S,ank,Rf,pole=None,toe=None,toeR=None,out=.3):
        r=s.r; q=-1 if S=='R' else 1; i,j,k=(r.jt(n,S) for n in('thigh','shin','foot')); pole=s.R[r.ix['hips']]@V3(q*out,0,1) if pole is None else pole; a,b,m=twobone(s.pos('thigh_'+S),ank,pole,i,j,k,n_(np.cross(V3(q*.3,0,1),k-i)),1); s.miss=max(s.miss,m); s.set('thigh_'+S,a); s.set('shin_'+S,b); s.set('foot_'+S,Rf); s.set('toe_'+S,toeR if toeR is not None else Rf@axis(r.lat(S),toe or 0.))
    def arm_ik(s,S,Rh,anchor,target,pole,tw=.85):
        """hand turn Rh; the resting point `anchor` that is rigid in the hand arrives at `target`; the elbow points to `pole`"""
        r=s.r; u,f,h=(r.jt(n,S) for n in('upperarm','forearm','hand')); T=target-Rh@(anchor-h); n0=n_(np.cross(f-u,h-f)+1e-6); a,b,m=twobone(s.pos('upperarm_'+S),T,np.asarray(pole,float),u,f,h,n0,1); s.miss=max(s.miss,m); ax=n_(h-f); q=Rot.from_matrix(b.T@Rh).as_quat(); t=2*np.arctan2(q[:3]@ax,q[3]); t=(t+np.pi)%(2*np.pi)-np.pi; b=b@Rot.from_rotvec(ax*t*tw).as_matrix(); s.set('upperarm_'+S,a); s.set('forearm_'+S,b); s.set('hand_'+S,Rh); s.tw=np.degrees(t)
    def arm_dirs(s,S,U,F,Rh,tw=.85):
        """upper arm along U, forearm along F (world), hand turn Rh"""
        r=s.r; u,f,h=(r.jt(n,S) for n in('upperarm','forearm','hand')); a,b=np.linalg.norm(f-u),np.linalg.norm(h-f); s.arm_ik(S,Rh,h,s.pos('upperarm_'+S)+U*a+F*b,U*a-(U*a+F*b)*.5,tw)
    def fist(s,S,k):
        """close an open hand, k 0..1"""
        h=s.r.hand.get(S)
        if not h: return
        a,b=h['fist']; s.loc('fingers_'+S,axis(h['ax'],a*k)); s.loc('fingertips_'+S,axis(h['ax'],b*k)); t=h['t']; d=n_(t[-1]-t[1]); c,e=h['thumb']; s.loc('thumb_'+S,axis(np.cross(d,h['ec']*.6-h['ea']*.1+n_(h['c'][1][1]-h['t'][2])*.4),c*k)); s.loc('thumbtip_'+S,axis(np.cross(d,h['ec']*.5+n_(h['c'][1][1]-h['t'][2])*.9),e*k))
    def finish(s,clip='',grip=(0.,0.)):
        r=s.r; F=r.F
        for S,g in zip('RL',grip): s.fist(S,g)
        for n,t in F.tools.items(): s.loc('tool_'+n,np.eye(3)); s.S[r.ix['tool_'+n]]=.001 if (clip in t['hide'] or ('only' in t and clip not in t['only'])) else 1.
        for n,t in F.props.items():
            if ('prop_'+n) not in getattr(s,'placed',()): s.set('prop_'+n,np.eye(3))
            s.S[r.ix['prop_'+n]]=1. if clip in t['clips'] else .001
        for c in F.cloth: c.follow(s)
        return s
