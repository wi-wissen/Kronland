"""rig.py: skeleton, analytic skin weights, clips -> smith_v2.glb. Working frame: sheet px, X right as viewed, Y up from the ground, Z front."""
import sys,numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
import parts as A, body as B, asm
from sdf import ss
K=4*A.U; g=lambda row:1250.-row; V3=lambda *a:np.array(a,float)
FA_=np.radians(21)                                   # toe-out of the modelled boots
BN=[];BP=[];BA=[]
def bone(n,p,pos): BN.append(n);BA.append(BN.index(p) if p else -1);BP.append(np.array(pos,float))
bone('root',None,(0,0,0));bone('hips','root',(0,g(690),-10));bone('spine','hips',(0,g(652),-6));bone('chest','spine',(0,g(545),-6));bone('neck','chest',(0,g(385),-32));bone('head','neck',(0,g(338),-24))
for s,q in(('R',-1),('L',1)):
    bone('clavicle_'+s,'chest',(q*42,g(405),-50));bone('upperarm_'+s,'clavicle_'+s,(q*134,g(424),-68));bone('forearm_'+s,'upperarm_'+s,(q*262,g(581),-100));bone('hand_'+s,'forearm_'+s,(q*330,g(706),-60))
    bone('thigh_'+s,'hips',(q*88,g(760),-12));bone('shin_'+s,'thigh_'+s,(q*110,g(938),-22));bone('foot_'+s,'shin_'+s,(q*129,g(1150),-46));bone('toe_'+s,'foot_'+s,(q*(129+70*np.sin(FA_)),20,-46+70*np.cos(FA_)))
AROW=[700.,775.,848.,917.,985.]; AHW=PchipInterpolator([690,705,760,850,945,985],[144,143,150,164,176,177])      # apron: rows of bones below the belt, half width
def asurf(x,row): r=np.clip(np.abs(x)/B.KW(np.clip(row,660,960)),0,.985); return B.KF(np.clip(row,660,960))*(1-r**2.35)**(1/2.35)
for r_ in range(1,5):
    for c_ in range(5): x_=(c_/2.-1)*float(AHW(AROW[r_])); bone('apron_%d%d'%(r_,c_),'hips',(x_,g(AROW[r_]),float(asurf(x_,AROW[r_]))))
bone('fingers_L','hand_L',(351,g(772),-38));bone('fingertips_L','fingers_L',(361,g(826),-34));bone('thumb_L','hand_L',(322,g(740),-4));bone('thumbtip_L','thumb_L',(292,g(766),12))
bone('hammer','hand_R',(B.G[0],g(B.G[1]),B.G[2]))
bone('anvil','root',(B.AC[0],0,B.AC[2]));bone('block','root',(B.AC[0],0,B.AC[2]));bone('tongs','root',(B.TA[0],g(B.TA[1]),B.TA[2]));bone('workpiece','root',(4,g(B.FACE-6),B.AC[2]));bone('crate','chest',(B.KC[0],g(B.KC[1]),B.KC[2]))
BP=np.array(BP);NB=len(BN);ix={n:i for i,n in enumerate(BN)}; OFF=np.array([BP[i]-(BP[BA[i]] if BA[i]>=0 else 0) for i in range(NB)])
# ------------------------------------------------ weights
def fingers(x,row,z):
    """shares of the four finger bones of the left hand (fingers as one group in two joints, thumb in two)"""
    P=np.stack([x,row,z],1); F=[]
    for i,o in enumerate((34,12,-10,-31)): c=-36+o; dx=-3*i; F.append([(347,745,c),(353,770,c),(366+dx,800,c+2),(358+dx,829-2*i,c+4),(336+dx,846-3*i,c+5),(318+dx,850-3*i,c+6)])
    T=[(334,722,-24),(328,734,-14),(303,752,6),(286,772,14),(278,790,14)]
    def near(c):
        c=np.array(c,float); best=np.full(len(P),1e9);t=np.zeros(len(P))
        for i in range(len(c)-1): a,b=c[i],c[i+1]; u=np.clip((P-a)@(b-a)/((b-a)@(b-a)),0,1); d=np.linalg.norm(P-a-u[:,None]*(b-a),axis=1); k=d<best; best[k]=d[k]; t[k]=i+u[k]
        return best,t
    r=[near(c) for c in F]; D=np.stack([q[0] for q in r]); k=D.argmin(0); d=D[k,np.arange(len(P))]; t=np.stack([q[1] for q in r])[k,np.arange(len(P))]; dt,tt=near(T); th=ss(-5,5,(d-17)-(dt-18))
    a=ss(.75,1.75,t)*(1-th); b=ss(2.45,3.15,t); c=ss(1.05,2.,tt)*th; e=ss(2.2,2.9,tt); return np.stack([a*(1-b),a*b,c*(1-e),c*e])
def weights(M):
    p=M['p']/K; W=np.zeros((len(p),NB)); nm=np.array(asm.NAMES)[M['id']]; x,y,z=p.T; row=1250-y
    def put(m,n,w): W[m,ix[n]]+=np.broadcast_to(w,len(p))[m]
    def isin(*a): return np.isin(nm,a)
    for m,b in((isin('skin','eye','ear','beard','brow','hair','cuff','dome'),'head'),(isin('scarf'),'chest'),(isin('belt'),'hips'),(isin('handle','hammer'),'hammer'),(isin('anvil'),'anvil'),(isin('block'),'block'),(isin('tongs'),'tongs'),(isin('hot'),'workpiece'),(isin('crate'),'crate')): put(m,b,1.)
    m=isin('neck'); h=ss(392,338,row); c_=ss(394,364,row); put(m,'chest',1-c_); put(m,'head',h*c_); put(m,'neck',(1-h)*c_)
    m=isin('torso','straps','buttons','apron','pockets'); ap=isin('apron','pockets')
    hp=ss(602,660,row); ch=1-ss(470,602,row); sp=1-hp-ch; sk=np.where(ap,ss(672,712,row),0.); cl=.35*ss(94,142,np.abs(x))*ss(480,400,row)
    put(m,'hips',hp*(1-sk)); put(m,'spine',sp); put(m,'chest',ch*(1-cl))
    for s,q in(('R',-1),('L',1)): put(m&(x*q>0),'clavicle_'+s,ch*cl)
    cu=np.clip((x/AHW(np.clip(row,690,985))+1)*2,0,3.9999); ru=np.interp(row,AROW,np.arange(5.)); ru=np.clip(ru,0,3.9999); c0=cu.astype(int);r0=ru.astype(int);fc=cu-c0;fr=ru-r0; ma=np.where(ap&(sk>0))[0]
    for dr in(0,1):
        for dc in(0,1):
            w_=sk*(fr if dr else 1-fr)*(fc if dc else 1-fc)
            for k in ma: rr=r0[k]+dr; W[k,ix['hips'] if rr==0 else ix['apron_%d%d'%(rr,c0[k]+dc)]]+=w_[k]
    f,_=B.bl(x,z)
    for s,q in(('R',-1),('L',1)):
        o=x*q>0
        m=isin('sleeve')&o; t,u,w=B.armloc(x,row,z); e=.10*ss(-22,18,t); put(m,'upperarm_'+s,1-e); put(m,'forearm_'+s,e)
        put(isin('forearm')&o,'forearm_'+s,1.)
        m=isin('gloves')&o; ax=(BP[ix['hand_'+s]]-BP[ix['forearm_'+s]]);ax/=np.linalg.norm(ax); d=(p-BP[ix['hand_'+s]])@ax; e=ss(-22,16,d); put(m,'forearm_'+s,1-e)
        if s=='R': put(m,'hand_R',e)
        else: put(m,'hand_L',e*(1-fingers(x,row,z).sum(0))); [put(m,n,e*v) for n,v in zip(('fingers_L','fingertips_L','thumb_L','thumbtip_L'),fingers(x,row,z))]
        m=isin('pants'); sd=ss(-26,26,x*q) ; th=ss(715,850,row-.18*np.clip(np.abs(x)-90,-60,80)+.22*np.clip(z+12,-90,90)); kn=ss(888,986,row); 
        put(m,'thigh_'+s,sd*th*(1-kn)); put(m,'shin_'+s,sd*th*kn); put(m,'hips',.5*(1-th)) if q<0 else put(m,'hips',.5*(1-th))
        put(isin('tcuff')&o,'shin_'+s,1.)
        m=isin('boots','bstrap','sole')&o; an=ss(1098,1168,row+.1*f); to=ss(48,92,f)*ss(1120,1180,row); put(m,'shin_'+s,1-an); put(m,'foot_'+s,an*(1-to)); put(m,'toe_'+s,an*to)
    W/=W.sum(1,keepdims=True); J=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,J,1); w[w<.004]=0; w/=w.sum(1,keepdims=True); J[w==0]=0; return J,w
# ------------------------------------------------ kinematics
def E(x=0,y=0,z=0): return Rot.from_euler('YXZ',[y,x,z],degrees=True).as_matrix()
def axis(a,deg): a=np.asarray(a,float); return Rot.from_rotvec(a/np.linalg.norm(a)*np.radians(deg)).as_matrix()
n_=lambda v:v/np.linalg.norm(v)
def frame(d,n): d=n_(d); n=n_(n-d*(n@d)); return np.stack([d,n,np.cross(d,n)],1)
def twobone(S,T,pole,r0,r1,r2,n0,sgn):
    """S root position, T target of end joint, rest joints r0..r2, rest hinge normal n0; pole = direction the middle joint points to"""
    a,b=np.linalg.norm(r1-r0),np.linalg.norm(r2-r1); d=T-S; L=np.linalg.norm(d); Lc=min(L,(a+b)*.9985); d=d/L; ca=np.clip((a*a+Lc*Lc-b*b)/(2*a*Lc),-1,1); pp=n_(pole-d*(pole@d))
    M=S+d*a*ca+pp*a*np.sqrt(1-ca*ca); Te=S+d*Lc; n1=n_(np.cross(pp,d))*sgn
    return frame(M-S,n1)@frame(r1-r0,n0).T, frame(Te-M,n1)@frame(r2-r1,n0).T, L-Lc
class Pose:
    """global rotations/positions built from controls"""
    def __init__(s): s.R=[np.eye(3) for _ in range(NB)]; s.P=BP.copy(); s.S=np.ones(NB); s.off={}; s.miss=0.; s.done=set()
    def set(s,n,Rg,pos=None):
        i=ix[n]; p=BA[i]; s.R[i]=Rg; s.P[i]=(s.P[p]+s.R[p]@(OFF[i]) if p>=0 else BP[i]) if pos is None else pos
    def loc(s,n,Rl): s.set(n,s.R[BA[ix[n]]]@Rl)
    def pos(s,n): i=ix[n]; return s.P[BA[i]]+s.R[BA[i]]@OFF[i]
def trunk(p,hip,hipR,spine,chest,headR,clavR=(0,0),clavL=(0,0)):
    p.set('root',np.eye(3)); p.set('hips',hipR,BP[1]+np.asarray(hip,float)); p.loc('spine',spine); p.loc('chest',chest)
    c=p.R[ix['chest']]; r=Rot.from_matrix(c.T@headR).as_rotvec(); p.set('neck',c@Rot.from_rotvec(r*.45).as_matrix()); p.set('head',headR)
    for s,q,c in(('R',-1,clavR),('L',1,clavL)): p.loc('clavicle_'+s,E(0,c[1]*q,c[0]*q))        # raise, forward
def leg(p,s,ank,Rf,toe=0.,out=.3):
    q=-1 if s=='R' else 1; S=p.pos('thigh_'+s); i,j,k=(BP[ix[n+s]] for n in('thigh_','shin_','foot_')); hf=p.R[ix['hips']]@V3(q*out,0,1)
    a,b,m=twobone(S,ank,hf,i,j,k,n_(np.cross(V3(q*.3,0,1),k-i)),1); p.miss=max(p.miss,m); p.set('thigh_'+s,a); p.set('shin_'+s,b); p.set('foot_'+s,Rf); lat=V3(np.cos(FA_),0,-q*np.sin(FA_)); p.set('toe_'+s,Rf@axis(lat,toe))
def arm_ik(p,s,Rh,anchor,target,pole,tw=.85):
    """hand rotation Rh, a rest point 'anchor' that is rigid in the hand must arrive at 'target'"""
    S=p.pos('upperarm_'+s); u,f,h=(BP[ix[n+s]] for n in('upperarm_','forearm_','hand_')); T=target-Rh@(anchor-h); n0=n_(np.cross(f-u,h-f)); 
    a,b,m=twobone(S,T,np.asarray(pole,float),u,f,h,n0,1); 
    # rest hinge normal must agree with the chosen bend side
    p.miss=max(p.miss,m); ax=n_(h-f); r=Rot.from_matrix(b.T@Rh).as_quat(); t=2*np.arctan2(r[:3]@ax,r[3]); t=(t+np.pi)%(2*np.pi)-np.pi; b=b@Rot.from_rotvec(ax*t*tw).as_matrix()
    p.set('upperarm_'+s,a); p.set('forearm_'+s,b); p.set('hand_'+s,Rh); p.tw=np.degrees(t)
def arm_fk(p,s,swing,abd,flex,twist=0,wrist=(0,0,0),yaw=0):
    """swing + = forward, abd degrees from the modelled A-pose (+ outwards), flex + = bend, twist + = turns the front inwards"""
    q=-1 if s=='R' else 1; p.set('upperarm_'+s,p.R[ix['chest']]@axis(V3(1,0,0),-swing)@axis(V3(0,1,0),-q*yaw)@axis(V3(0,0,1),q*abd)); 
    ax=n_(BP[ix['hand_'+s]]-BP[ix['forearm_'+s]]); p.loc('forearm_'+s,axis(n_(np.cross(ax,V3(0,.25,1))),flex)@axis(ax,q*twist)); p.loc('hand_'+s,E(*wrist))
def finish(p,hammer=1.,props=0.,crate=0.,crpos=None):
    p.set('hammer',p.R[ix['hand_R']]); p.S[ix['hammer']]=max(hammer,.001)
    for n in('anvil','block','tongs','workpiece'): p.set(n,np.eye(3)); p.S[ix[n]]=max(props,.001)
    p.set('crate',p.R[ix['chest']] if crpos is None else crpos[0],None if crpos is None else crpos[1]); p.S[ix['crate']]=max(crate,.001)
    for r_ in range(1,5):
        for c_ in range(5): p.loc('apron_%d%d'%(r_,c_),np.eye(3))
    fist(p,p.grip if hasattr(p,'grip') else 0.)
    return p
# ------------------------------------------------ gait
LAT=lambda q:V3(np.cos(FA_),0,-q*np.sin(FA_)); FWD=lambda q:V3(q*np.sin(FA_),0,np.cos(FA_))
def foot(q,x,z,phi,yawin=0.,lift=0.):
    """foot whose ankle would stand at (x,z) when flat; phi>0 heel up about the toe joint, phi<0 toe up about the heel. returns ankle, rotation, toe bend"""
    s='R' if q<0 else 'L'; Y=axis(V3(0,1,0),-q*yawin); A0=BP[ix['foot_'+s]]; J=BP[ix['toe_'+s]]-A0; H=-71*FWD(q)-V3(0,A0[1],0); c=V3(q*x,A0[1],z); R=Y@axis(LAT(q),phi)
    if phi>=0: a=c+Y@J-R@J; t=-phi
    else: a=c+Y@H-R@H; t=0.
    return a+V3(0,lift,0),R,t
def gait(q,u,G):
    """u phase 0..1 (0 = heel strike of this foot); G: st stance share, S stride travelled in one cycle, x width, z0 offset, keys of phi, lift"""
    st,S=G['st'],G['S']; v=S; u=u%1.; zs=G['z0']+S*st/2
    if u<st: ph=float(G['phi'](u/st)); return foot(q,G['x'],zs-v*u,ph,G['yaw'])
    w=(u-st)/(1-st); T=1-st; z1,z0=zs,zs-v*st; h=lambda w:(2*w**3-3*w*w+1)*z0+(w**3-2*w*w+w)*(-v*T)*G['vo']+(-2*w**3+3*w*w)*z1+(w**3-w*w)*(-v*T)*G['vi']
    ph=float(G['swphi'](w)); a0,R,_=foot(q,G['x'],h(w),ph,G['yaw']); lift=G['lift']*np.sin(np.pi*w**G['sk'])**1.4
    tb=-max(ph,0)*(1-ss(0,.45,w)); s='R' if q<0 else 'L'; A0=BP[ix['foot_'+s]]; J=BP[ix['toe_'+s]]-A0; T=R@axis(LAT(q),tb); fl=V3(0,-A0[1],0)
    low=min((a0+R@(-70*FWD(q)+fl))[1],(a0+R@(66*FWD(q)+fl))[1],(a0+R@J+T@(98*FWD(q)-V3(0,20,0)))[1]); return a0+V3(0,lift-low,0),R,tb

def fist(p,k):
    """close the open left grip: k 0..1"""
    p.loc('fingers_L',axis((0,0,1),-34*k)); p.loc('fingertips_L',axis((0,0,1),-92*k)); p.loc('thumb_L',axis((.35,.2,1),8*k)); p.loc('thumbtip_L',axis((.1,1,.1),48*k))
def clav(p,s,rise,fwd=0): q=-1 if s=='R' else 1; p.loc('clavicle_'+s,E(0,fwd*q,rise*q))
def arm_dirs(p,s,U,F,Rh,tw=.85):
    """upper arm along U, forearm along F (world), hand turn Rh"""
    u,f,h=(BP[ix[n+s]] for n in('upperarm_','forearm_','hand_')); S=p.pos('upperarm_'+s); a,b=np.linalg.norm(f-u),np.linalg.norm(h-f); arm_ik(p,s,Rh,h,S+U*a+F*b,U*a-(U*a+F*b)*.5,tw)
def leg_pole(p,s,ank,Rf,pole,toe=0.):
    q=-1 if s=='R' else 1; S=p.pos('thigh_'+s); i,j,k=(BP[ix[n+s]] for n in('thigh_','shin_','foot_')); a,b,m=twobone(S,ank,pole,i,j,k,n_(np.cross(V3(q*.3,0,1),k-i)),1); p.miss=max(p.miss,m)
    p.set('thigh_'+s,a); p.set('shin_'+s,b); p.set('foot_'+s,Rf); p.set('toe_'+s,Rf@axis(V3(np.cos(FA_),0,-q*np.sin(FA_)),toe))
