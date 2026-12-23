"""Orrin, head and hat as distance fields. Units: sheet pixels, x right as seen (his left), y down (row), z front."""
import numpy as np
from sdf import *
W=curve([150,180,250,300,340,365,385,405],[92,101,105,107,106,99,85,54]); F=curve([150,180,200,250,300,335,365,395,412],[118,128,133,126,120,127,129,117,92])
EYE=(42,249,84.); ER=31.
OPEN=Mask([(20,254),(23,246),(31,239.5),(42,237),(54,239.5),(63,246),(68,254),(61,260),(51,263),(38,263),(27,260)],n=12,res=.2,pad=60)
BROW=Mask([(17,192),(22,187),(38,186),(56,190),(70,199),(79,213),(83,229),(74,221),(60,214),(42,211),(22,211),(17,205)],n=8,res=.25,pad=60)
def skull(x,y,z):
    d=ell2(x,z,W(y),np.where(z>0,F(y),112.),2.05); d=smax(d,(y-407)*.8,34); return smax(smax(d,(y-(352+(z+20)*.75))*.8,26),140-y,12)
def nose(x,y,z):
    a=np.abs(x); d=ell(x,y,z,(0,290,141),(32,28.5,37)); b,_=chain(x,y,z,[(0,222,110,12),(0,250,113,14),(0,270,124,20)]); d=smin(d,b,20)
    d=smin(d,ell(a,y,z,(27,295,121),(15.5,14.5,20)),7); return smax(d,-ell(a,y,z,(17,310,130),(8,6,11)),6)
def skin_raw(x,y,z):
    a=np.abs(x); d=skull(x,y,z)
    d=smin(d,ell(a,y,z,(62,293,74),(33,27,36)),24); d=smin(d,ell(a,y,z,(43,206,88),(34,13,30)),20)
    d=smax(d,-ell(a,y,z,(46,248,142),(36,19,29)),20); d=smin(d,np.sqrt((a-EYE[0])**2+(y-EYE[1])**2+(z-EYE[2])**2)-ER-2.6,12)
    d=smin(d,nose(x,y,z),12-5*ss(270,292,y)); d=smin(d,ell(x,y,z,(0,349,121),(25,7.5,15)),6); d=smin(d,ell(x,y,z,(0,322,122),(36,16,22)),10)
    d=smin(d,ell(x,y,z,(0,380,98),(40,24,30)),22)
    ml=339-5*(a/40)**2; g=np.sqrt((y-ml)**2+(z-F(y)*np.sqrt(np.clip(1-(a/W(y))**2,0,1))-1)**2)-1.2; d=np.where(a<38,smax(d,-g,4),d)
    bag=np.exp(-((y-270-.004*(a-42)**2*-1)/1.6)**2)*ss(28,18,np.abs(a-44)); d=d+1.1*bag*(z>40)
    cr=np.abs(y-(301+.55*(a-35)-22*ss(38,62,a)*0)); return d+0*cr
def skin(x,y,z):
    d=skin_raw(x,y,z); a=np.abs(x); X_,f_,h_=hf(x,y,z); d=smax(d,h_-brims(X_,f_)[1]-3,6); near=(z>55)&(np.abs(y-249)<32)&(a<84)&(a>6)
    o=np.where(near,OPEN(a,y),50.); s=np.sqrt((a-EYE[0])**2+(y-EYE[1])**2+(z-EYE[2])**2)-ER+1.4; o=o-.5*np.clip(s-4,0,15)
    return np.where(near,smax(d,-np.maximum(o-.8,-(z-64)),2),d)
def eyeball(x,y,z): a=np.abs(x); return np.sqrt((a-EYE[0])**2+(y-EYE[1])**2+(z-EYE[2])**2)-ER
def neck(x,y,z):
    d=ell2(x-0,z+18-.10*(y-380),68+.10*(y-380),64,2.1); a=np.abs(x)
    from body import torso_s
    c=smax(torso_s(x,y,z)+4,-(z-0),6); c=smax(c,a-86,4); c=smax(c,y-540,4); return smax(smin(d,c,22),360-y,8)
# ear: outline in side view, relative to its centre
EO=Mask([(-10,-152),(40,-145),(82,-110),(100,-50),(98,10),(92,60),(100,110),(88,140),(55,146),(15,128),(-30,90),(-75,35),(-108,-30),(-112,-85),(-80,-130)],n=10,pad=80,res=.5,blur=2)
EB=Mask([(-5,-104),(45,-94),(66,-55),(60,-12),(48,18),(58,45),(50,70),(22,66),(-12,38),(-48,0),(-72,-45),(-58,-88)],n=10,pad=80,res=.5,blur=5)
EC=Mask([(20,-40),(50,-28),(50,10),(45,45),(20,45),(-8,18),(-22,-12),(-8,-34)],n=10,pad=80,res=.5,blur=9)
EA=np.radians(40)
def earloc(x,y,z): px,pv,pz=(np.abs(x)-109)*4/1.05,(y-298)*4/1.08,(z+20)*4/1.38; return pz*np.cos(EA)-px*np.sin(EA),pv,pz*np.sin(EA)+px*np.cos(EA)
def ear(x,y,z):
    b,pv,n=earloc(x,y,z); o,e,c=EO(b,pv),EB(b,pv),EC(b,pv)
    top=26+5*np.exp(-((o+20)/14)**2)-26*(1-ss(-24,8,e))-17*(1-ss(-26,8,c))+17*np.exp(-((np.hypot(b-18,(pv+22)*.8)-50)/10)**2)*ss(30,-5,b)*ss(60,25,pv)
    return smax(smax(n-top,-52-n,40),o,42)*.85/4
# ------------------------------------------------ locks of hair: tapered chains with a frame, so that strands follow them
class Locks:
    def __init__(s,L,n=7,out=(1,0,0)):
        A=[];B=[];I=[];TT=[];S=[]
        for i,l in enumerate(L):
            p=spline(l,n); t=np.gradient(p[:,:3],axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); side=None; q=[]
            u=np.array([.3,.2,1.]) if i%2 else np.array([1.,.1,.2]); v=np.cross(t[0],u)
            for k in t: v=v-k*(v@k); v=v/np.linalg.norm(v); q.append(v)
            q=np.array(q); m=len(p)-1; A.append(p[:-1]);B.append(p[1:]);I.append(np.full(m,i));TT.append(np.arange(m)/m);S.append(q[:-1])
        s.A,s.B,s.I,s.T,s.S=map(np.concatenate,(A,B,I,TT,S)); s.n=len(L); s.m=1/n/np.array([len(l)-1 for l in L])[s.I]
    def __call__(s,x,y,z,k=3.,full=False,gr=1.6):
        P=np.stack([x,y,z],1); best=np.full(len(P),1e9); sm=np.full(len(P),1e9); jj=np.zeros(len(P),int); tt=np.zeros(len(P))
        for i in range(s.n):
            J=np.where(s.I==i)[0]; pts=np.vstack([s.A[J],s.B[J]]); lo=pts[:,:3].min(0)-pts[:,3].max(); hi=pts[:,:3].max(0)+pts[:,3].max(); e=np.maximum(np.maximum(lo-P,P-hi),0); box=np.sqrt((e*e).sum(1)); w=np.where(box<12)[0]; di=np.maximum(box,2.)
            if full: w=np.arange(len(P))
            if not len(w): sm=np.minimum(sm,di); continue
            Pw=P[w]; dw=np.full(len(w),1e9); jw=np.zeros(len(w),int); tw=np.zeros(len(w))
            for j in J:
                a,b=s.A[j],s.B[j]; ab=b[:3]-a[:3]; q=Pw-a[:3]; t=np.clip(q@ab/(ab@ab),0,1); q=q-t[:,None]*ab; d=np.sqrt((q*q).sum(1))-(a[3]+t*(b[3]-a[3])); m=d<dw; dw[m]=d[m]; jw[m]=j; tw[m]=t[m]
            di[w]=dw; m=dw<best[w]; k_=w[m]; best[k_]=dw[m]; jj[k_]=jw[m]; tt[k_]=tw[m]
            sm=smin(sm,di,k)
        a=s.A[jj]; ab=s.B[jj]-a; c=a[:,:3]+tt[:,None]*ab[:,:3]; r=a[:,3]+tt*ab[:,3]; T=s.T[jj]+tt*s.m[jj]; tn=ab[:,:3]/np.linalg.norm(ab[:,:3],axis=1,keepdims=True); q=P-c; sv=s.S[jj]; bv=np.cross(tn,sv)
        psi=np.arctan2((q*bv).sum(1),(q*sv).sum(1)); g=vnoise(np.cos(psi)*2.1+s.I[jj]*7.3+20,np.sin(psi)*2.1+T*.8+20,31)*.6+.4*vnoise(np.cos(psi)*4.5+s.I[jj]*7.3+40,np.sin(psi)*4.5+T*1.2+40,32)
        if full: return psi,T,s.I[jj],r,g
        return sm+gr*np.minimum(1,r/9)*2*(ss(.62,.3,g)-.25)*ss(1.,.84,T)
M=lambda L:[[(x if i==0 else y,)+tuple(r) for (x,*r) in l] for i in(0,) for y in(0,) for l in L]
SIDE=[[(76,132,84,12),(84,170,83,15),(93,200,74,19),(102,222,52,21),(110,241,20,18),(120,250,-6,12),(131,247,-20,7),(137,238,-26,2)],[(96,212,66,14),(102,240,52,17),(107,268,36,15),(106,292,27,10),(100,304,28,3)],[(100,226,40,18),(108,254,14,17),(113,266,-8,13),(116,274,-34,12),(118,288,-52,6)],
 [(102,240,-34,24),(112,282,-60,24),(108,318,-74,20),(119,342,-74,15),(140,344,-72,9.5),(154,333,-73,4.5),(157,320,-74,1.5)],[(102,290,-78,22),(112,328,-94,22),(105,358,-88,19),(112,380,-92,12),(122,384,-98,7),(127,374,-102,2)],[(100,310,-62,14),(108,340,-68,19),(101,366,-68,15),(106,386,-74,9),(114,389,-80,3)]]
def _back():
    """two rows of wavy locks round the back of the head"""
    L=[]; R=np.random.RandomState(4)
    for row,(n,y0,y1,rr,am) in enumerate(((6,300,396,25,8),(5,286,356,22,7))):
        for i,ph in enumerate(np.linspace(-1.08,1.08,n)):
            s=1 if (i+row)%2 else -1; P=[]; yy=y1+R.uniform(-9,7)
            for j,t in enumerate((0,.25,.5,.72,.88,1.,1.02)):
                y=y0+(yy-y0)*min(t,1)-(0,0,0,0,0,3,14)[j]; w=s*am*(0,.6,-.4,-.5,.5,1.6,2.3)[j]; out=(0,8,2,3,9,17,22)[j]+row*9; a=ph+w/125; R0=np.interp(y,[285,330,390],[112,120,112])+out
                P.append((R0*np.sin(a)*.98,y,-20-R0*np.cos(a),rr*(1.,1.12,1.02,.8,.55,.28,.08)[j]))
            L.append(P)
    return L
BACK=_back()+[[(70,320,-126,15),(74,344,-146,14),(76,350,-163,9),(77,340,-175,5),(77,327,-179,1.5)]]
HL=Locks(SIDE+[[(-a,b-2,c+3,r) for a,b,c,r in l] for l in SIDE]+BACK,6)
def hairb(x,y,z):
    d=ell2(x,z+18,np.interp(y,[180,250,330,370],[108,109,108,96]),np.interp(y,[180,250,300,340,370],[88,98,106,104,92]),2.1); d=smax(d,y-372,26); d=smax(d,140-y,8)
    d=smin(d,smax(skull(x,y,z)-7,y-325,10),10); a=np.abs(x); f=z-np.interp(y,[180,215,250,275,300,340],[78,74,58,24,-18,-44]); return smax(d,f,16)
def hair(x,y,z):
    a=np.abs(x); d=smin(HL(x,y,z,6.,gr=1.1),hairb(x,y,z),9); d=smax(d,-ell(a,y,z,(128,298,-20),(32,43,41)),5); X_,f_,h_=hf(x,y,z); return smax(d,h_-brims(X_,f_)[1]+2,4)
MU=[(4,313,141,11),(15,320,141,17),(33,328,135,18.5),(54,332,119,16),(73,327,103,11.5),(86,315,96,8),(88,302,97,5.8),(80,294,101,4.4),(72,297,104,3.2)]
ML=Locks([MU,[(-a,b,c,r) for a,b,c,r in MU]],7)
def moust(x,y,z): return ML(x,y,z,1.5,gr=1.5)
GW=curve([352,360,372,379,390,405,420,430,436],[11,15,31,43,45,36,19,9,3]); GC=curve([352,370,390,410,425,436],[122,122,125,135,148,160]); GD=curve([352,365,380,400,415,428,436],[12,19,27,29,22,11,4])
def gx(x,y): return x-7*ss(400,436,y)
def goats(x,y,z): u=np.arctan2(gx(x,y)/GW(y)*30,(z-GC(y)+GD(y))/1.2+1e-6); return u
def goat(x,y,z):
    X=gx(x,y); up=378-ss(14,46,np.abs(X))*3; d=ell2(X,z-GC(y),GW(y),GD(y),2.0)*.8; d=smax(d,smax(352-y,y-437,3),3); u=goats(x,y,z)
    s=vnoise(u*3.4+20,y*.012+3,41); return d+2.6*(ss(.6,.3,s)-.3)*ss(436,415,y)+1.2*(vnoise(u*8+20,y*.02,42)-.5)
def beard(x,y,z): return np.minimum(moust(x,y,z),goat(x,y,z))
def brow(x,y,z):
    a=np.abs(x); st=vnoise((a*.55+y)*.17,(a-y*.3)*.03,5); d=smax(np.abs(skin_raw(x,y,z))-(8.5-3*ss(45,80,a)),BROW(a,y),6)+1.7*(st-.5); return np.where(z>20,d,50.)
# ------------------------------------------------ hat
HC=np.array([15.,205.,-6.]); TI=np.radians(26); cT,sT=np.cos(TI),np.sin(TI)
HY=np.radians(20); cY,sY=np.cos(HY),np.sin(HY)                     # the hat is highest over his right eye
def hf(x,y,z): X0=x-HC[0]; Z0=z-HC[2]; X=X0*cY+Z0*sY; Z=Z0*cY-X0*sY; U=HC[1]-y; return X,Z*cT+U*sT,U*cT-Z*sT          # right, forward, up in the hat
def hatpt(X,f,h): Z=f*cT-h*sT; return np.array([HC[0]+X*cY-Z*sY,HC[1]-(f*sT+h*cT),HC[2]+X*sY+Z*cY])
def brims(X,f):
    r=np.hypot(X/198.,f/206.); c=f/206./np.maximum(r,1e-3); fr=np.clip(c,0,1)**2; bk=np.clip(-c,0,1)**2; sd=1-fr-bk; q=ss(.55,1.05,r)
    return r,fr*(-20+34*q**1.3)+sd*(-9-17*q)+bk*(-8+6*q)+3.*np.sin(np.arctan2(X,f)*3+.7)*q
def brim(x,y,z):
    X,f,h=hf(x,y,z); r,hb=brims(X,f); R=(r-1)*196+2.5*np.sin(np.arctan2(X,f)*5+1); t=4.6+2.4*np.exp(-((R+7)/5)**2)
    d=smax(np.abs(h-hb)*.86-t,R,7); d=smax(d,-(r-.42)*196,4); return d+.9*np.exp(-((R+15)/1.3)**2)
def crownr(X,f): a=np.arctan2(X,f); return a,np.hypot(X/154.,(f+13)/143.)
def crown(x,y,z):
    X,f,h=hf(x,y,z); X=X+4; a,r=crownr(X,f); a2=np.arctan2(X,f+13)
    pl=.5+.5*np.sin(a2*9+2.2*np.sin(a2*2+.6)+1.5*np.sin(a2*3.)); low=ss(62,16,h)                          # gathers above the band
    top=101+13*np.exp(-((f-70)/60)**2-(X/85)**2)-16*np.exp(-((f-18)/26)**2-((X+15)/70)**2)
    d=ell(X,h,f,(0,50,-13),(155,56,143)); d=smin(d,ell(X,h,f,(-4,60,74),(92,50,62)),40); d=smax(d,(9-h),14)
    d=d+(7*low+2)*(pl-.5)*ss(.35,.8,r)-10*(folds(X*.8+f*.5,f-.3*X,.016,.009,83)-.5)*ss(30,70,h)-4*(folds(a2*110,h,.022,.008,85)-.5)*ss(.5,.9,r); return d
def band(x,y,z): X,f,h=hf(x,y,z); d=ell2(X,f,127+.0*h,124,2.05); return smax(np.abs(d)-7-1.2*np.exp(-((np.abs(h-6)-9)/2)**2),np.abs(h-6)-13,4)
FP=spline([(-108,160,24,0),(-122,124,-24,0),(-158,84,-80,0),(-204,68,-136,0),(-246,80,-186,0),(-274,116,-226,0),(-286,170,-252,0),(-280,238,-264,0)],14)[:,:3]; FT=np.gradient(FP,axis=0); FT/=np.linalg.norm(FT,axis=1,keepdims=True)
FN=np.array([-.74,-.34,.55]); FN=FN-FT*(FT@FN)[:,None]; FN/=np.linalg.norm(FN,axis=1,keepdims=True); FB=np.cross(FT,FN); FLN=np.r_[0,np.cumsum(np.linalg.norm(np.diff(FP,axis=0),axis=1))]; FL=FLN[-1]
from scipy.spatial import cKDTree
FTR=cKDTree(FP)
def floc(x,y,z):
    P=np.stack([x,y,z],1); i=FTR.query(P)[1]; q=P-FP[i]; return np.clip((FLN[i]+(q*FT[i]).sum(1)),-20,FL+20),(q*FB[i]).sum(1),(q*FN[i]).sum(1)
def fw(s,l):
    """width of the vane at s on side sign(l), with splits running along the barbs"""
    u=s/FL; w=60*ss(-.03,.13,u)**.8*(1-ss(.80,1.03,u)**1.5)**.7*np.where(l>0,1.,.92); b=s-np.abs(l)*1.05                         # barbs lean to the tip
    n=0
    for k,(c,sg,dep) in enumerate([(.10,1,.5),(.27,-1,.62),(.22,1,.45),(.47,-1,.5),(.44,1,.5),(.63,1,.4),(.66,-1,.62),(.80,1,.45),(.83,-1,.5)]):
        e=(b-c*FL)/9.; n=np.maximum(n,np.where(l*sg>0,dep*np.where(e>0,np.clip(1-e/2.6,0,1),np.clip(1+e/.35,0,1)),0))
    return w*(1-n)
def feather(x,y,z):
    s,l,n=floc(x,y,z); w=fw(s,l); cur=n-.0042*l*l*1.0+0*s; d=smax(np.abs(cur)*.93-2.7,(np.abs(l)-w)*.62,2.5); d=smax(d,smax(-s,s-FL,2),3)
    q=np.hypot(l,cur+1.5)-(5.2-3.8*np.clip(s/FL,0,1)); q=smax(q,smax(-14-s,s-FL*.97,2),2); return smin(d,q,2)
