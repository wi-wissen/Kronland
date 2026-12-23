"""Orrin, body and clothes as distance fields. Units: sheet pixels. x right as seen (his left), y row, z front."""
import numpy as np
from sdf import *
from smithbody import loft,N,bl,BO,an,bupper,boots,toe,bstrap,sole,SO,box,rhand as fist0
# ------------------------------------------------ coat body
CW=curve([372,392,404,412,424,438,450,470,500,560,620,660,700,745,800,850,900,1000,1050],[60,92,122,146,170,186,186,177,168,165,171,173,165,169,183,197,212,243,254])
CF=curve([372,400,420,440,470,500,560,620,650,700,760,850,950,1050],[14,30,52,76,101,122,152,175,179,171,167,167,167,170])
CB=curve([372,390,404,420,440,500,560,640,700,745,800,880,1000,1050],[66,84,98,112,122,137,142,141,130,132,146,167,199,210])
OP=curve([380,440,460,500,560,650,740,800,900,1050],[50,54,57,65,74,90,94,97,111,139])
def coat_s(x,y,z):
    d=loft(x,z,CW(y),CF(y),CB(y),2.25)*.92; g=np.arctan2(x,z+1e-6)*170; a=np.abs(x)
    d=d-9*(wr(lambda g:folds(g,y,.017,.0022,3),x,z,170)-.5)*ss(748,800,y)*ss(1090,900,y)*ss(150,20,z)          # skirt falls in broad folds
    d=d-6*(folds(g+.3*y,y,.035,.012,5)-.5)*ss(600,650,y)*ss(690,672,y)-3.5*(folds(g*.6+y,y-.6*g,.016,.024,7)-.5)*ss(520,580,y)*ss(690,650,y)
    return d
def hem(z): return 1000+45*ss(40,150,z)
def slit(x,y): return np.where(y>815,np.abs(x)-(1.2+.085*np.clip(y-822,0,300)),50.)
def coat_edge(x,y,z):
    """negative inside the cloth: opening in front, hem, slit in the back"""
    e=np.where(z>-20,OP(y)-np.abs(x),-60.); e=np.maximum(e,y-hem(z)); return np.maximum(e,np.where(z<0,-slit(x,y),-60.))
def coat(x,y,z):
    s=coat_s(x,y,z); e=coat_edge(x,y,z); d=smax(np.abs(s+4.6)-4.6-1.3*np.exp(-((e+5)/3.4)**2),e,5); d=smax(d,390-y,5)
    sl=sleeve_s(x,y,z); w=np.sqrt(sl**2+(s-1)**2)-6.2; w=np.where(y<620,w,20.); d=smin(d,w,4)                                                # welt around the armhole
    return d-0*x
COL=Mask([(70,350),(100,350),(130,384),(150,408),(157,438),(160,487),(155,494),(148,489),(108,459),(72,494),(64,494),(61,470),(63,440),(67,400)],smooth=False,pad=60,res=.5,blur=2.5)
KW=curve([366,376,390,402,412,426,440,500],[80,86,108,134,154,180,195,178]); KF=curve([366,376,400,420,440,470,500],[34,38,46,62,86,111,132]); KB=curve([366,376,390,402,412,430],[70,75,92,110,122,130])
def collar(x,y,z):
    a=np.abs(x); s=loft(x,z,KW(y),KF(y),KB(y),2.25)*.9; w=ss(-46,-14,z); m=COL(a,y)*w+np.maximum(y-409+.05*z,-60)*(1-w); m=np.maximum(m,368+.09*(z+60)-y)
    return smax(np.abs(s)-5.2-1.6*np.exp(-((m+5)/3.5)**2)*1.0,m,6)
# ------------------------------------------------ pockets on the skirt, buttons
def arc(x,z): return np.arctan2(np.abs(x),z)
PF=np.radians(64)
PKT=Mask([(-58,800),(58,800),(63,940),(52,950),(-56,944),(-63,934)],smooth=False,pad=50,res=.5,blur=3); FLP=Mask([(-66,790),(66,796),(66,842),(10,868),(-64,846)],smooth=False,pad=50,res=.5,blur=3)
def pk(x,y,z): return (arc(x,z)-PF)*205
def pockets(x,y,z):
    s=coat_s(x,y,z); u=pk(x,y,z); m=PKT(u,y); d=smax(np.abs(s-2)-4-1.2*np.exp(-((m+4)/3)**2),m,4); f=FLP(u,y); d2=smax(np.abs(s-9)-4-1.4*np.exp(-((f+4)/3)**2),f,4); return np.where(z>-90,smin(d,d2,1.5),20.)
BTN=[(-1,522),(-1,588),(-1,655),(-1,812),(-1,886)]
def onsurf(sf,x0,y0,z0,sgn=1):
    """z (front) of the surface sf above (x0,y0)"""
    a,b=0.,260.
    for _ in range(30):
        m=(a+b)/2; a,b=(m,b) if sf(np.array([x0]),np.array([y0]),np.array([m]))[0]<0 else (a,m)
    return a
def surfpt(sf,phi,y,x0=0.,z0=0.):
    a,b=20.,400.; f=lambda r:sf(np.array([x0+r*np.sin(phi)]),np.array([float(y)]),np.array([z0+r*np.cos(phi)]))[0]
    for _ in range(34):
        m=(a+b)/2; a,b=(m,b) if f(m)<0 else (a,m)
    p=np.array([x0+a*np.sin(phi),y,z0+a*np.cos(phi)]); e=1.5; g=np.array([sf(*[np.array([v]) for v in p+e*k])[0]-sf(*[np.array([v]) for v in p-e*k])[0] for k in np.eye(3)]); return p,N(g)
def disc(x,y,z,p,n,r,h=5.,rim=1.):
    q=np.stack([x-p[0],y-p[1],z-p[2]],-1); t=q@n; l=np.sqrt(np.maximum((q*q).sum(-1)-t*t,0)); return smax(np.sqrt(l**2+(np.maximum(t,-2)*r/h*.95)**2)-r,-t-3,1.5)*.75
def bset():
    L=[]
    for sg,y in BTN: x0=-(OP(float(y))+22); z0=onsurf(coat_s,x0,float(y),0); p=np.array([x0,y,z0]); e=2.; g=np.array([coat_s(*[np.array([v]) for v in p+e*k])[0]-coat_s(*[np.array([v]) for v in p-e*k])[0] for k in np.eye(3)]); L.append((p,N(g),12.5,8.))
    return L
# ------------------------------------------------ arms
S_,E_,H_=np.array([158,468,-62.]),np.array([250,605,-90.]),np.array([305,742,-50.]); AX=N(H_-E_); EX=N(np.cross([0,0,1.],AX)); EZ=np.cross(AX,EX)
ARM=spline([(140,466,-60,58),(178,505,-70,65),(220,562,-82,64),(252,612,-90,60),(276,664,-76,55)],6)
def armloc(x,y,z): p=np.stack([np.abs(x)-E_[0],y-E_[1],z-E_[2]],-1); return p@AX,p@EX,p@EZ
def sleeve_s(x,y,z): return chain(np.abs(x),y,z,ARM)[0]
def sleeve(x,y,z):
    a=np.abs(x); d=sleeve_s(x,y,z); t,u,w=armloc(x,y,z); k=np.sign(x)*40+60
    d=d-9*(wr(lambda g:folds(t+.5*g+k,g-.3*t,.026,.010,11),w,u,66)-.5)*ss(-95,-35,t)*ss(70,45,t)-4*(wr(lambda g:folds(t+.8*g+k,g,.02,.012,13),w,u,66)-.5)*ss(-40,-100,t)
    d=smax(d,t-66,6); d=smax(d,-smax(chain(a,y,z,ARM)[0]+9,34-t,4),5); return smax(d,-(coat_s(x,y,z)+16),4)
def cuffloc(x,y,z): t,u,w=armloc(x,y,z); return t,np.hypot(u,w),np.arctan2(w,u)
def cr(t): return 73-13*ss(48,134,t)
def cuffs(x,y,z):
    t,r,g=cuffloc(x,y,z); c=r-cr(t)-1.2*np.sin(g*3+1); m=smax(43-t,t-134,2); d=smax(np.abs(c)-5-3.6*np.exp(-((t-49)/6)**2)-1.5*np.exp(-((t-129)/5)**2),m,5); return d
def linen(x,y,z): t,r,g=cuffloc(x,y,z); return smax(np.abs(r-47-.8*np.sin(g*5))-4-1.5*np.exp(-((t-143)/4)**2),smax(112-t,t-147,2),4)
def studs():
    L=[]
    for g in(-1.35,-.45,.45,1.35): 
        gg=np.pi/2*0+g; u,w=np.cos(gg),np.sin(gg); t=70.; p=E_+AX*t+(EX*u+EZ*w)*(cr(t)+4.); L.append((p,N(EX*u+EZ*w+AX*.15),9.5,6.))
    return L
HSC=.92; HP=np.array([302,740,-50.]); SH=np.array([-25,36,10.])                                                                                             # from the smith's hand to this one
def wrist(a,y,z): return chain(a,y,z,[(296,712,-58,36),(305,742,-49,35)])[0]
FJ=np.array([(350,773),(354.5,803),(345,831),(325,846)],float); THUMB=[(328,734,-14,19),(311,760,6,18.5),(302,786,11,16.5),(303,806,8,14.5)]      # joints of the fingers (x, row), hanging relaxed
def _fing():
    L=[]
    for i,o in enumerate((33,11,-11,-31)):
        q=1-.08*abs(i-1.2); le=(1.,1.09,1.02,.86)[i]; c=-36+o; J=FJ[0]+(FJ-FJ[0])*le; P=[(*J[0],c,17*q),(*J[1],c+1.5,17*q),(*J[2],c+3,15.8*q),(*J[3],c+3,13.8*q)]; L.append(spline([(a-3*i,b,c_,r) for a,b,c_,r in P],4))
    return L
FING=_fing()
def hand2w(p): p=np.asarray(p,float); a=np.array([p[0]+SH[0],p[1]+SH[1],p[2]+SH[2]]); a=HP+(a-HP)*HSC; return a*[-1,1,1]
def handR(x,y,z):
    X,Y,Z=-x-SH[0],y-SH[1],z-SH[2]; d=smin(wrist(-x,y,z),ell(X,Y,Z,(345,750,-38),(28,44,43)),22); fd=None
    for i,L in enumerate(FING): f,_=chain(X,Y,Z,L); fd=f if fd is None else smin(fd,f,3)
    d=smin(d,fd,9); t,_=chain(X,Y,Z,spline(THUMB,4)); return smin(d,t,13)
def handL(x,y,z): X,Y,Z=-x+SH[0],y-SH[1],z-SH[2]; d=fist0(X,Y,Z); return smin(d,wrist(x,y,z),14)
def hands(x,y,z):
    a=np.where(x<0,-1.,1.); X=a*x; R=handR(-(HP[0]+(X-HP[0])/HSC),HP[1]+(y-HP[1])/HSC,HP[2]+(z-HP[2])/HSC)*HSC; return np.where(x<0,R,handL(x,y,z))
# ------------------------------------------------ stick in the left fist
SD=np.array([.77,0,.638]); SG=np.array([297,807,-24.]); SK=188.; SB=-604.
def stl(x,y,z): p=np.stack([x-SG[0],y-SG[1],z-SG[2]],-1); s=p@SD; q=p-s[...,None]*SD; return s,q
def stick(x,y,z): s,q=stl(x,y,z); r=np.sqrt((q*q).sum(-1)); R=np.interp(s,[SB,120],[11.5,17.5]); return smax(r-R-.5*np.sin(s*.09),smax(SB+3-s,s-124,2),4)*.97
def knob(x,y,z):
    s,q=stl(x,y,z); r=np.sqrt((q*q).sum(-1)); d=np.sqrt(r*r+((s-SK)*1.06)**2)-36.5; c=smax(r-np.interp(s,[112,118,126,140,150,158],[26,26,20.5,21.5,25,23]),smax(110-s,s-162,2),3); d=smin(d,c,3)
    return smin(d,smax(r-14.5,smax(SB-s,s-SB-62,2),3),.5)
# ------------------------------------------------ shirt
SW=curve([372,392,420,460,520,600,660,720,800,890],[62,84,120,140,146,150,152,146,140,146]); SF=curve([372,400,430,470,520,580,640,670,720,790,840,890],[34,50,72,102,130,160,180,181,170,166,163,160])
def shirt_s(x,y,z): return loft(x,z,SW(y),SF(y),CB(np.clip(y,372,700))-14,2.15)*.92-3.4*(folds(x+.2*y,y,.03,.008,21)-.5)*ss(600,660,y)*ss(700,680,y)-4*(folds(x,y,.034,.004,23)-.5)*ss(790,850,y)
torso_s=shirt_s
def vneck(x,y): return smax((np.abs(x)-np.interp(y,[372,400,430,470,524],[64,58,46,26,0]))*.9,y-524,3)
def shirt(x,y,z):
    s=shirt_s(x,y,z)+4.5*ss(740,752,y)*ss(822,806,y)*(z>40); d=smax(np.abs(s+3.6)-3.6,384-y,4); d=np.where(z>-10,smax(d,-vneck(x,y),5),d); a=np.abs(x)
    nt=np.where(y>790,a-(1.+.16*(y-795)),30.); d=smax(d,smax(y-876-.07*a,np.where(y>760,-nt,-50.),3),4); d=smax(d,np.where(y>770,a-125,-30.),4)
    d=smin(d,smax(np.abs(s-6-3*ss(30,80,a)*0)-3.6,SCM(a,y),5),1.); d=np.where(z>-60,d,smax(s,-s-6,1)); sc=loft(x,z,KW(y),KF(y),KB(y),2.25)*.9; w=ss(-46,-14,z); m=COL(a,y)*w+np.maximum(y-409+.05*z,-60)*(1-w)
    d=smax(d,sc+10-5*np.maximum(m-1,0)-60*ss(450,482,y),2); return d
SCM=Mask([(60,372),(74,378),(74,410),(69,452),(64,482),(46,455),(30,474),(25,474),(43,430),(56,400)],smooth=False,pad=50,res=.5,blur=2.2)
def laces(x,y,z):
    d=None
    for a,b in(((-21,497),(19,508)),((20,496),(-18,509)),((-12,478),(12,486))):
        if a[1]<490: continue
        P=[]
        for t in np.linspace(0,1,5): X=a[0]+(b[0]-a[0])*t; Y=a[1]+(b[1]-a[1])*t; P.append((X,Y,onsurf(shirt_s,X,Y,0)+3.+2.*np.sin(np.pi*t),3.1))
        k,_=chain(x,y,z,P); d=k if d is None else np.minimum(d,k)
    return d
# ------------------------------------------------ sash, belt and what hangs on it
def ledge(y,z,c,h,k): return np.abs(y-c-k*z)-h
def sash(x,y,z):
    q=y-718-.11*z; fo=2.2*np.sin(q*.30+x*.012+1.2*np.sin(x*.03))+1.2*np.sin(q*.62+x*.02); fr=loft(x,z,154,SF(np.clip(y,372,890))+6,140,2.15)*.92; bk=coat_s(x,y,z)-5
    h=np.abs(q)-(57+.05*z); d1=smax(np.abs(fr+fo*.5)-5,smax(h,np.maximum(np.abs(x)-112,30-z),3),5); d2=smax(np.abs(bk+fo*.5)-5,smax(h,z+18,4),5); return np.minimum(d1,d2)
def belt_s(x,z): return loft(x,z,172,188,143,2.25)*.93
def bq(y,z): return y-713-.105*z
def belt(x,y,z):
    s=belt_s(x,z); q=bq(y,z); m=np.abs(q)-24-.7*np.sin(x*.05); d=smax(np.abs(s-1)-5-1.5*np.exp(-((m+5)/3)**2),m,4)
    e=smax(smax(np.abs(q-3-.02*(x-40))-23+.012*np.maximum(x-60,0)**2*0,x-116+.028*(q-3)**2,6),34-x,2); d=smin(d,np.where(z>0,smax(np.abs(s-8)-4,e,4),20.),1); return d
def bfront(x,y,z): return loft(x,z,172,188,143,2.25)*.93-9
def buckle(x,y,z):
    s=bfront(x,y,z); X=x; q=bq(y,z)-1; m=smax(np.abs(X)-42,np.abs(q)-37,14); i=smax(np.abs(X)-28,np.abs(q)-24,8); d=smax(np.abs(s-3)-6,smax(m,-i,2),6)
    t,_=chain(X,q,s-8,[(-38,0,0,5.5),(-8,0,2,5)]); d=smin(d,t,2); return np.where(z>100,d,20.)
PC=np.array([-163,742,92.]); PNn=N([-.80,0,.60]); PT=N(np.cross([0,1.,0],PNn))
def ploc(x,y,z): p=np.stack([x-PC[0],y-PC[1],z-PC[2]],-1); return p@PT,p[...,1],p@PNn
def pouch(x,y,z):
    u,v,n=ploc(x,y,z); b=box(u,v,n,(0,0,16),(46-1.5*0,54,22),13)-2*np.exp(-((v-10)/40)**2); g=np.abs(u)-46; d=b+1.6*np.exp(-((n-20)/2.)**2)*(np.abs(u)>30)
    fl=smax(smax(np.abs(u)-49,v-14+.012*u*u,12),-60-v,6); f=smax(np.abs(box(u,v,n,(0,0,16),(46,54,22),13)-4)-4-1.4*np.exp(-((fl+4)/3)**2),smax(fl,8-n,4),4); d=smin(d,f,1); return smin(d,smax(np.abs(u)-52,smax(np.abs(v+40)-14,np.abs(n+2)-9,4),4),3)
QC=np.array([214,806,40.])
def qloc(x,y,z): return x-QC[0],y-QC[1],z-QC[2]
def purse(x,y,z):
    u,v,n=qloc(x,y,z); g=np.arctan2(n,u)*40; pl=wr(lambda g:folds(g,v,.09,.006,31),n,u,40)
    d=ell(u,v,n,(4,8,0),(46,50,44)); d=smin(d,chain(u,v,n,[(-4,-28,0,30),(-10,-66,0,24)])[0],26)-6*(pl-.5)*ss(-10,-40,v); fl=ell(u,v,n,(2,-6,2),(51,60,48)); m=smax(smax(v+18-.5*u*0+.008*n*n*2,-78-v,8),-26-u,4)
    d=smin(d,smax(np.abs(fl-1)-3.6-1.3*np.exp(-((m+4)/3)**2),m,4),1); d=smin(d,smax(np.abs(np.hypot((u+22),(v+84)*.8)-19)-4,np.abs(n)-17,4),2)
    return smin(d,chain(u,v,n,[(50,-18,8,4.5),(53,2,8,5.5),(46,8,10,5)])[0],2)
def tails_s(x,y,z): return z-np.interp(y,[740,790,850,980],[181,183,180,176])+.0024*(x-20)**2-3*np.sin(x*.16+.6*np.sin(y*.02))-1.5*np.sin(x*.33+y*.01)
def tails(x,y,z):
    s=tails_s(x,y,z); a=smax(np.abs(x-52-.04*(y-760))-17-.018*(y-760),y-928,3); b=smax(np.abs(x-88-.12*(y-760))-21-.03*(y-760),y-966,3)
    fr=lambda e,x0:np.where(e>0,2.6*(np.sin((x-x0)*1.05)**2),0); a=a+fr(y-900,52)-0; b=b+fr(y-936,88)
    d1=smax(np.abs(s+5)-3.6,a,4); d2=smax(np.abs(s-3)-3.6,b,4); d2=smin(d2,smax(np.abs(s-3)-5,smax(np.abs(y-934)-2.5,b,2),2),1); d1=smin(d1,smax(np.abs(s+5)-5,smax(np.abs(y-898)-2.5,a,2),2),1); d=smax(np.minimum(d1,d2),744-y,3); return np.where(z>90,d,30.)
# ------------------------------------------------ brass bits in one part
def _brass():
    p,n=surfpt(coat_s,-PF-np.radians(-2),846.); L=bset(); k=[]
    q,m=surfpt(coat_s,-PF,843.); L.append((q+m*13,m,10.,7.)); L.append((q*[-1,1,1]+m*[-1,1,1]*13,m*[-1,1,1],10.,7.))
    c=PC+PNn*46+np.array([0,-1.,0]); L.append((c,PNn,9.5,7.)); v=N([.72,-.15,.55]); L.append((QC+np.array([2,-6,2])+v*54+[0,-18,0],v,8.5,6.))
    return L
BR=_brass()
def brass(x,y,z):
    d=buckle(x,y,z)
    for p,n,r,h in BR: d=np.minimum(d,disc(x,y,z,p,n,r,h))
    for p,n,r,h in studs(): d=np.minimum(d,disc(np.abs(x),y,z,p,n,r,h))
    return d
# ------------------------------------------------ legs
LC=curve([760,860,920,1000,1050],[70,88,99,113,118]);LW=curve([760,860,920,970,1000,1025,1050],[70,78,76,72,75,70,58]);LZ=curve([760,860,920,1000,1050],[-6,-16,-24,-34,-38]);LD=curve([760,860,920,970,1000,1025,1050],[108,96,86,82,84,78,64])
_b,_s,_o=boots,bstrap,sole
def fs(f):
    def g(x,y,z): a=np.abs(x); return f(118+(a-118)/.86,y,2+(z-2)/.95)*.86
    return g
boots,bstrap,sole=fs(_b),fs(_s),fs(_o)
def pants(x,y,z):
    a=np.abs(x); h=loft(x,z,np.interp(y,[720,800,880],[146,156,158]),122.,np.interp(y,[720,800,880],[116,124,108]),2.3); h=smax(h,y-872+.25*np.abs(z),30); l=ell2(a-LC(y),z-LZ(y),LW(y),LD(y),2.2)*.9; l=smax(l,830-y,30); l=smax(l,y-1050,6)
    f=lambda A,B_,s:wr(lambda g:folds(y+A*g,g,.036,.010,s),a-LC(y),z-LZ(y),78)-.5
    l=l-8*f(.22,0,61)*ss(955,985,y)*ss(1045,1025,y)-6*f(-.5,0,63)*ss(850,900,y)*ss(985,940,y); return smax(smin(h,l,14),722-y,4)
def tcloc(x,y,z): return np.abs(x)-118,z+36,y-1067+.05*(z+36)
def tcuff(x,y,z):
    u,w,t=tcloc(x,y,z); r=ell2(u,w,76,80,2.2)*.95-7*ss(5,40,t)+5*np.exp(-((t+12)/16)**2)-3.5*ss(-26,-38,t)*0-4*(wr(lambda g:folds(g,y,.02,.02,67),u,w,80)-.5); g=np.arctan2(u,w)
    d=smax(np.abs(r)-5-1.2*np.exp(-((t-33)/3)**2),np.abs(t)-38,5); d=smin(d,smax(np.abs(r+7)-7,np.abs(t+32)-6,4),4); n=np.where((w>0)&(t>-24),np.abs(g-np.radians(24))*78-(t+24)*.36,40.); return smax(d,-n,3)
