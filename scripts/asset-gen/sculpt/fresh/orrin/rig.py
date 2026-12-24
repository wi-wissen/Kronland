"""rig.py: skeleton and analytic skin weights. Working frame: sheet px, X right as viewed (his left), Y up from the ground, Z front."""
import sys,numpy as np
from scipy.spatial.transform import Rotation as Rot
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
import parts as A, body as B, head as HD, asm, variant as VR
from sdf import ss
K=4*A.U; g=lambda row:1250.-row; V3=lambda *a:np.array(a,float)
FA_=np.radians(19.2)                                 # toe-out of the modelled boots
SDV=V3(B.SD[0],0,B.SD[2]); GRIP=V3(B.SG[0],g(B.SG[1]),B.SG[2])          # stick direction (to the knob) and the point in the fist
# ------------------------------------------------ cloth sheets below the belt: coat right, coat left, shirt tail with sash ends
NR,NC=15,13; RN=(5,10,14); CNK=(0,4,8,12); CNF=(0,6,12); FT=768.; VT=740.
def _edge(row):
    lo,hi=.2,2.2
    for _ in range(26):
        m=(lo+hi)/2; p,_n=B.surfpt(B.coat_s,m,row); lo,hi=(m,hi) if p[0]<B.OP(float(min(row,1050))) else (lo,m)
    return lo
_rw=np.arange(735,1061,25.); _ph=np.array([_edge(r) for r in _rw]); PH0=lambda r:np.interp(r,_rw,_ph)
def _coat():
    G=np.zeros((NR,NC,3))
    for j,u in enumerate(np.linspace(0,1,NC)):
        for i,v in enumerate(np.linspace(0,1,NR)):
            hm=1020.
            for _ in range(5): row=VT+v*(hm-VT); ph=PH0(row)+(np.pi-PH0(row))*u; p,_n=B.surfpt(B.coat_s,ph,row); hm=float(B.hem(p[2]))
            G[i,j]=[p[0],g(row),p[2]]
    return G
def _front():
    G=np.zeros((NR,NC,3))
    for j,x in enumerate(np.linspace(-110,150,NC)):
        for i,row in enumerate(np.linspace(FT,972,NR)): G[i,j]=[x,g(row),max(B.onsurf(B.shirt_s,min(x,118.),min(row,885.),0)-3,142.)]
    return G
_c=_coat(); PANEL=dict(R=_c*[-1,1,1],L=_c,F=_front()); CN=dict(R=CNK,L=CNK,F=CNF)
BN=[];BP=[];BA=[]
def bone(n,p,pos): BN.append(n);BA.append(BN.index(p) if p else -1);BP.append(np.array(pos,float))
bone('root',None,(0,0,0));bone('hips','root',(0,g(712),-10));bone('spine','hips',(0,g(655),-6));bone('chest','spine',(0,g(550),-6));bone('neck','chest',(0,g(398),-28));bone('head','neck',(0,g(352),-22))
fp=lambda i:(HD.FP[i][0],g(HD.FP[i][1]),HD.FP[i][2]); _m=len(HD.FP)//2; bone('feather1','head',fp(0));bone('feather2','feather1',fp(_m))
for s,q in(('R',-1),('L',1)):
    bone('clavicle_'+s,'chest',(q*42,g(418),-48));bone('upperarm_'+s,'clavicle_'+s,(q*146,g(466),-61));bone('forearm_'+s,'upperarm_'+s,(q*B.E_[0],g(B.E_[1]),B.E_[2]));bone('hand_'+s,'forearm_'+s,(q*B.H_[0],g(B.H_[1]),B.H_[2]))
    bone('thigh_'+s,'hips',(q*90,g(785),-14));bone('shin_'+s,'thigh_'+s,(q*112,g(952),-26));bone('foot_'+s,'shin_'+s,(q*127.5,g(1150),-42));bone('toe_'+s,'foot_'+s,(q*(127.5+66*np.sin(FA_)),20,-42+66*np.cos(FA_)))
bone('Jaw','head',(0,g(312),-12)); bone('Lids','head',(0,g(HD.EYE[1]),HD.EYE[2])); bone('Brows','head',(0,g(208),96))
for s,q in(('R',-1),('L',1)): bone('Brow_'+s,'Brows',(q*48,g(204),94))
for s,q in(('R',-1),('L',1)): bone('Mouth_'+s,'head',(q*4,g(327),136))
_q=B.FJ; _h=lambda p:(lambda v:(v[0],g(v[1]),v[2]))(B.hand2w(p)); HB_=[_h((*_q[0]-[4,0],-36)),_h((*_q[1]-[4,0],-34)),_h((*_q[2]-[4,0],-33))]; TB_=[_h(B.THUMB[0][:3]),_h(B.THUMB[1][:3]),_h(B.THUMB[2][:3])]
bone('fingers_R','hand_R',HB_[0]);bone('fingers2_R','fingers_R',HB_[1]);bone('fingers3_R','fingers2_R',HB_[2]);bone('thumb_R','hand_R',TB_[1]);bone('thumb2_R','thumb_R',TB_[2])
bone('stick','hand_L',GRIP); bone('pouch','hips',(-163,g(698),88)); bone('purse','hips',(205,g(712),40))
SHEET=[]                                                                            # (bone, panel, r, c)
for k_ in 'RLF':
    for a_,r_ in enumerate(RN):
        for b_,c_ in enumerate(CN[k_]):
            if k_=='F' and a_==1: continue                                              # the light front cloth: two rows are calmer than three
            n_0='cloth%s_%d%d'%(k_,a_+1,b_); bone(n_0,'hips',PANEL[k_][r_,c_]); SHEET.append((n_0,k_,r_,c_))
BP=np.array(BP);NB=len(BN);ix={n:i for i,n in enumerate(BN)}; OFF=np.array([BP[i]-(BP[BA[i]] if BA[i]>=0 else 0) for i in range(NB)])
# ------------------------------------------------ weights
def grid(W,m,k,rv,cu,s):
    """bilinear between the bones of one sheet; rv 0 (belt, hips) .. 3, cu 0 .. columns-1, s share of the sheet; the smaller models use fewer of the bones"""
    def cell(v,L): L=np.array(L,float); v=np.clip(v,L[0],L[-1]); i=np.clip(np.searchsorted(L,v,side='right')-1,0,len(L)-2); return i,(v-L[i])/(L[i+1]-L[i])
    LR,LC=(0,3) if VR.VAR=='far' else (0,1,3) if k=='F' else VR.ROWS,VR.COLS[k]; r0,fr=cell(rv,LR); c0,fc=cell(cu,LC)
    for i in np.where(m)[0]:
        for dr in(0,1):
            for dc in(0,1):
                w=s[i]*(fr[i] if dr else 1-fr[i])*(fc[i] if dc else 1-fc[i]); rr=LR[r0[i]+dr]; W[i,ix['hips'] if rr==0 else ix['cloth%s_%d%d'%(k,rr,LC[c0[i]+dc])]]+=w
def body_w(W,m,x,row,z):
    hp=ss(615,680,row); ch=1-ss(480,615,row); sp=1-hp-ch; cl=.35*ss(98,160,np.abs(x))*ss(520,425,row)
    W[m,ix['hips']]+=hp[m]; W[m,ix['spine']]+=sp[m]; W[m,ix['chest']]+=(ch*(1-cl))[m]
    for s,q in(('R',-1),('L',1)): o=m&(x*q>0); W[o,ix['clavicle_'+s]]+=(ch*cl)[o]
def skirt_w(W,m,x,row,z):
    sk=ss(738,760,row)*m; W[m,ix['hips']]+=(1-sk)[m]; ph=np.arctan2(np.abs(x),z); u=(ph-PH0(row))/(np.pi-PH0(row)); v=(row-VT)/(B.hem(z)-VT); rv=np.interp(v,[0]+[r/(NR-1.) for r in RN],np.arange(4.))
    for k,q in(('R',-1),('L',1)): grid(W,m&(x*q>0)&(sk>0),k,rv,u*3,sk)
def front_w(W,m,x,row,z): v=(row-FT)/(972-FT); grid(W,m&(row>FT),'F',np.interp(v,[0]+[r/(NR-1.) for r in RN],np.arange(4.)),(x+110)/260*2,np.ones(len(x))); W[m&(row<=FT),ix['hips']]+=1
def fingers_w(W,m,x,row,z):
    """fingers and thumb of the right hand: nearest chain, weights run along it"""
    a=-x; P=np.stack([a,row,z],1); P=B.HP+(P-B.HP)/B.HSC-B.SH; P=P[m]; X,Y,Z=P.T; h=ix['hand_R']; ws=W[m]; bs=[ix[n] for n in('fingers_R','fingers2_R','fingers3_R','thumb_R','thumb2_R')]
    d=np.stack([np.min([limbd(P,L[i][:3],L[i+1][:3],L[i][3],L[i+1][3]) for i in range(len(L)-1)],0) for L in (np.asarray(l) for l in B.FING)]).min(0); T_=np.asarray(B.THUMB,float); e=np.min([limbd(P,T_[i][:3],T_[i+1][:3],T_[i][3],T_[i+1][3]) for i in (1,2)],0); th=(e<d)
    J_=B.FJ-[4,0]; t=np.zeros(len(P)); best=np.full(len(P),1e9)                                                     # length along the finger in joints
    for i in range(3):
        v=J_[i+1]-J_[i]; q=P[:,:2]-J_[i]; u=(q@v)/(v@v); u=np.clip(u,-1 if i==0 else 0,1 if i<2 else 2); dd=np.linalg.norm(q-u[:,None]*v,axis=1); k=dd<best; best[k]=dd[k]; t[k]=i+u[k]
    c=[ss(-.3,.32,t),ss(.68,1.32,t),ss(1.68,2.32,t)]; F_=[c[0]*(1-c[1]),c[1]*(1-c[2]),c[2]]; f0=1-c[0]
    v=T_[2,:3]-T_[1,:3]; u=(P-T_[1,:3])@v/(v@v); g0=ss(-.5,.35,u); g1=ss(.7,1.3,u); out=np.zeros_like(ws); keep=ws[:,h]; out+=ws; out[:,h]=0
    for b,w in zip(bs[:3],F_): out[:,b]=keep*np.where(th,0,w)
    out[:,bs[3]]=keep*np.where(th,g0*(1-g1),0); out[:,bs[4]]=keep*np.where(th,g0*g1,0); out[:,h]=keep*np.where(th,1-g0,f0); W[m]=out
def limbd(X,a,b,ra,rb): a,b=np.asarray(a,float),np.asarray(b,float); u=np.clip((X-a)@(b-a)/((b-a)@(b-a)),0,1); return np.linalg.norm(X-a-u[:,None]*(b-a),axis=1)-(ra+(rb-ra)*u)
FIST=[(0,0,1,-50.),(0,0,1,-68.),(0,0,1,-48.)]                         # turns of the three finger joints for a closed fist
_T=np.array([[-1,1,1.]])
def _tdir(a,b): a,b=(np.asarray(v,float)*[-1,-1,1] for v in(a,b)); a,b=a/np.linalg.norm(a),b/np.linalg.norm(b); v=np.cross(a,b); return Rot.from_rotvec(v/np.linalg.norm(v)*np.arccos(np.clip(a@b,-1,1)))
_d1=np.array(B.THUMB[2][:3])-B.THUMB[1][:3]; _d2=np.array(B.THUMB[3][:3])-B.THUMB[2][:3]; TH1=_tdir(_d1,(-22,21,-6)); TH2=_tdir(_d2,TH1.inv().apply(np.array([4,9,-20.])*[-1,-1,1])*[-1,-1,1])
def curl(p,k):
    """k 0 hanging relaxed .. 1 fist"""
    for n,(a,b,c,w) in zip(('fingers_R','fingers2_R','fingers3_R'),FIST): p.loc(n,axis((a,b,c),-w*k) if k else np.eye(3))
    p.loc('thumb_R',Rot.from_rotvec(TH1.as_rotvec()*k).as_matrix()); p.loc('thumb2_R',Rot.from_rotvec((TH2).as_rotvec()*k).as_matrix())
def weights(M):
    p=M['p']/K; W=np.zeros((len(p),NB)); nm=np.array(asm.NAMES)[M['id']]; x,y,z=p.T; row=1250-y
    def put(m,n,w): W[m,ix[n]]+=np.broadcast_to(w,len(p))[m]
    def isin(*a): return np.isin(nm,a)
    for m,b in((isin('eye','teeth','ear','hair','brim','crown','band'),'head'),(isin('belt'),'hips'),(isin('sash')&~((z>60)&(row>FT)),'hips'),(isin('lids'),'Lids'),(isin('stick','knob'),'stick'),(isin('pouch'),'pouch'),(isin('purse'),'purse')): put(m,b,1.)
    # jaw: a clean cut along the slot of the mouth, a soft run out to the cheeks; the moustache stays with the head
    m=isin('skin'); a=np.abs(x); sf=.4+26*ss(24,52,a); jw=ss(-1,1,(row-HD.MLZ(np.minimum(a,60.),z)-10*ss(24,50,a))/sf)*ss(-55,45,z); mo=np.maximum(.8*np.exp(-((a-36)/15)**2-((row-335)/13)**2),.4*np.exp(-((a-66)/24)**2-((row-303)/22)**2))*(z>30)*ss(8,24,a)
    put(m,'Jaw',jw*(1-mo)); put(m,'head',(1-jw)*(1-mo)); hl=ss(-7,7,x)                                               # corners of the mouth carry their half of the moustache and a little of the cheek
    for s,q in(('R',-1),('L',1)): put(m&(x*q>0),'Mouth_'+s,mo); put(isin('brow')&(x*q>0),'Brow_'+s,1.)
    m=isin('beard'); gt=HD.goat(x,row,z)<HD.moust(x,row,z); put(m&gt,'Jaw',1.); put(m&~gt,'Mouth_L',hl); put(m&~gt,'Mouth_R',1-hl)
    m=isin('feather'); s_,_,_=HD.floc(x,row,z); f=s_/HD.FL; a=ss(.02,.28,f); b=ss(.38,.70,f); put(m,'head',1-a); put(m,'feather1',a*(1-b)); put(m,'feather2',a*b)
    m=isin('neck'); h=ss(402,352,row); c_=ss(420,378,row); put(m,'chest',1-c_); put(m,'head',h*c_); put(m,'neck',(1-h)*c_)
    m=isin('coat','collar','shirt','laces','pockets'); body_w(W,m&(row<=738),x,row,z); skirt_w(W,isin('coat','pockets')&(row>738),x,row,z); front_w(W,isin('shirt','laces')&(row>738),x,row,z); front_w(W,isin('sash')&(z>60)&(row>FT),x,row,z); front_w(W,isin('tails'),np.where(x<74+.06*(row-760),62.,104.),row,z)
    m=np.where(isin('brass'))[0]; P=np.stack([x,row,z],1); BR=[(c,'b%d'%i) for i,(c,_,_,_) in enumerate(B.BR)]+[(c*[q,1,1],'arm'+s) for c,_,_,_ in B.studs() for s,q in(('R',-1),('L',1))]      # every metal part follows one place, so it stays rigid
    D=np.stack([np.linalg.norm(P[m]-c,axis=1) for c,_ in BR]); j=D.argmin(0); d=D.min(0); buck=(np.abs(x[m])<60)&(np.abs(row[m]-725)<60)&(z[m]>150)
    for i,(c,t) in enumerate(BR):
        q=m[(j==i)&~buck]; 
        if not len(q): continue
        if t[0]=='a': W[q,ix['forearm_'+t[-1]]]=1; continue
        k=int(t[1:]); 
        if k==7: W[q,ix['pouch']]=1; continue
        if k==8: W[q,ix['purse']]=1; continue
        w1=np.zeros((1,NB)); a=[np.array([v]) for v in c]; (body_w if c[1]<738 else skirt_w)(w1,np.array([True]),*a); W[q]=w1
    W[m[buck],ix['hips']]=1
    f,_=B.bl(np.sign(x)*(118+(np.abs(x)-118)/.86),2+(z-2)/.95)
    for s,q in(('R',-1),('L',1)):
        o=x*q>0
        m=isin('sleeve')&o; t,u,w=B.armloc(x,row,z); e=ss(-34,30,t); put(m,'upperarm_'+s,1-e); put(m,'forearm_'+s,e)
        put(isin('cuffs','linen')&o,'forearm_'+s,1.)
        m=isin('hands')&o; ax=(BP[ix['hand_'+s]]-BP[ix['forearm_'+s]]);ax/=np.linalg.norm(ax); d=(p-BP[ix['hand_'+s]])@ax; e=ss(-20,14,d); put(m,'forearm_'+s,1-e); put(m,'hand_'+s,e)
        if s=='R': fingers_w(W,m,x,row,z)
        m=isin('pants'); sd=ss(-24,24,x*q); fr_=ss(10,70,z); th=ss(745+35*fr_,872+50*fr_,row-.18*np.clip(np.abs(x)-90,-60,80)+.22*np.clip(z+12,-90,90)*(1-fr_)); kn=ss(905,1000,row); put(m,'thigh_'+s,sd*th*(1-kn)); put(m,'shin_'+s,sd*th*kn); put(m,'hips',.5*(1-th))
        put(isin('tcuff')&o,'shin_'+s,1.)
        m=isin('boots','bstrap','sole')&o; an=ss(1106,1170,row+.1*f); to=ss(48,92,f)*ss(1120,1180,row); put(m,'shin_'+s,1-an); put(m,'foot_'+s,an*(1-to)); put(m,'toe_'+s,an*to)
    for a_,b_ in VR.MERGE.items(): W[:,ix[b_]]+=W[:,ix[a_]]; W[:,ix[a_]]=0
    s_=W.sum(1); assert (s_>.3).all(),np.unique(nm[s_<=.3]); W/=s_[:,None]; J=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,J,1); w[w<.004]=0; w/=w.sum(1,keepdims=True); J[w==0]=0; return J,w
# ------------------------------------------------ kinematics
def E(x=0,y=0,z=0): return Rot.from_euler('YXZ',[y,x,z],degrees=True).as_matrix()
def axis(a,deg): a=np.asarray(a,float); return Rot.from_rotvec(a/np.linalg.norm(a)*np.radians(deg)).as_matrix()
n_=lambda v:v/np.linalg.norm(v)
def frame(d,n): d=n_(d); n=n_(n-d*(n@d)); return np.stack([d,n,np.cross(d,n)],1)
def face(p,jaw=0.,lid=0.,brow=(0.,0.),smile=0.,tilt=0.):
    """jaw rad open, lid 0..1 closed, brow (px up, degrees: + angry, inner ends down), smile rad: corners of the mouth and tips of the moustache up, tilt px: one brow higher"""
    def put(n,R,d=(0,0,0)): i=ix[n]; a=BA[i]; p.R[i]=p.R[a]@R; p.P[i]=p.P[a]+p.R[a]@(OFF[i]+np.asarray(d,float))
    put('Jaw',axis((1,0,0),np.degrees(jaw))); put('Lids',axis((1,0,0),np.degrees(.9*lid))); put('Brows',np.eye(3))
    for s,q in(('R',-1),('L',1)): put('Brow_'+s,axis((0,0,1),q*brow[1]),(0,brow[0]+q*tilt,-.12*abs(brow[0]))); put('Mouth_'+s,axis((0,0,1),q*np.degrees(smile)),(0,18*smile,0))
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
import os
SLIDE=float(os.environ.get('SLIDE',40.))                                                                 # one grip for all clips
def finish(p,slide=None,fist=0.):
    """slide: how far the fist holds the stick below its usual place"""
    slide=SLIDE if slide is None else slide; curl(p,fist); i=ix['stick']; h=ix['hand_L']; p.R[i]=p.R[h].copy(); p.P[i]=p.P[h]+p.R[h]@(OFF[i]+SDV*slide)
    for n in BN[i+1:]: p.loc(n,np.eye(3))
    for n in('feather1','feather2','Jaw','Lids','Brows','Brow_R','Brow_L','Mouth_R','Mouth_L'): p.loc(n,np.eye(3))
    return p
# ------------------------------------------------ gait
LAT=lambda q:V3(np.cos(FA_),0,-q*np.sin(FA_)); FWD=lambda q:V3(q*np.sin(FA_),0,np.cos(FA_))
def clav(p,s,rise,fwd=0): q=-1 if s=='R' else 1; p.loc('clavicle_'+s,E(0,fwd*q,rise*q))
def arm_dirs(p,s,U,F,Rh,tw=.85):
    """upper arm along U, forearm along F (world), hand turn Rh"""
    u,f,h=(BP[ix[n+s]] for n in('upperarm_','forearm_','hand_')); S=p.pos('upperarm_'+s); a,b=np.linalg.norm(f-u),np.linalg.norm(h-f); arm_ik(p,s,Rh,h,S+U*a+F*b,U*a-(U*a+F*b)*.5,tw)
def leg_pole(p,s,ank,Rf,pole,toe=0.):
    q=-1 if s=='R' else 1; S=p.pos('thigh_'+s); i,j,k=(BP[ix[n+s]] for n in('thigh_','shin_','foot_')); a,b,m=twobone(S,ank,pole,i,j,k,n_(np.cross(V3(q*.3,0,1),k-i)),1); p.miss=max(p.miss,m)
    p.set('thigh_'+s,a); p.set('shin_'+s,b); p.set('foot_'+s,Rf); p.set('toe_'+s,Rf@axis(V3(np.cos(FA_),0,-q*np.sin(FA_)),toe))
