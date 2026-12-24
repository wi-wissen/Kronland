"""Body parts as SDFs. Units: sheet pixels. x right (viewer), y down (sheet row), z front."""
import numpy as np
from sdf import *
def loft(x,z,w,f,b,n): 
    q=np.where(z>0,f,b); return ell2(x,z,w,q,n)
N=lambda v:np.array(v,float)/np.linalg.norm(v)
TW=curve([325,340,350,365,385,420,470,520,580,622,645,665],[74,104,134,164,178,175,166,158,155,161,154,144])
TF=curve([325,345,400,450,500,550,600,630,660],[42,48,72,99,118,128,134,134,126])
TB=curve([325,345,385,450,540,600,660],[80,100,128,137,130,126,122])
def torso(x,y,z):
    d=loft(x,z,TW(y),TF(y),TB(y),2.25)*.9
    d=smax(d,(332-y)*.9,14); d=smax(d,y-668,6)
    a=np.abs(x); w=ss(560,640,y)
    d=d+2.2*np.sin(y*.13+a*.03+1.5*np.sin(x*.02))*w*ss(-60,60,np.abs(x))   # tuck folds
    return d
# ---- arms
ARM=spline([(-128,428,-66,66),(-176,446,-78,73),(-214,496,-90,73),(-250,560,-98,72)],6)
CA=np.array([-250,560,-98.]);AX=N([-.49,.86,-.08]);EX=N(np.cross([0,0,1.],AX));EZ=np.cross(AX,EX)
def armloc(x,y,z):
    p=np.stack([-np.abs(x)-CA[0],y-CA[1],z-CA[2]],-1); return p@AX,p@EX,p@EZ
def sleeve(x,y,z):
    a=-np.abs(x); d,T=chain(a,y,z,ARM)
    t,u,w=armloc(x,y,z)
    d=smax(d,t+18,10)
    # soft folds
    d=d+2.6*np.sin(t*.16+u*.035+w*.02)*ss(-110,-50,t)*(1-ss(-34,-22,t))
    r=ell2(u,w,77,87,2.0)
    rl=lambda c,h,k:smax(np.abs(t-c)-h,r+(((t-c)/h)**2)*4-k,16)
    c=smin(rl(-24+u*.03,17,1),rl(6-u*.02,19,5),7)
    d=smin(d,c,5)
    inn=ell2(u,w,64,74,2.0); d=smax(d,-smax(inn,8-t,4),8)
    return d
def shirt(x,y,z): 
    s=sleeve(x,y,z); d=smin(torso(x,y,z),s,10+26*ss(470,400,y)); return smax(d,-smax(ell2(x,z+12,79,66,2.1),y-394,6),4)
FA=spline([(-222,505,-95,58),(-262,582,-99,65),(-292,632,-90,55),(-322,690,-66,40)],6)
def forearm(x,y,z): return chain(-np.abs(x),y,z,FA)[0]
def gplane(a,y,z): return (635+.485*(a+300)-.29*(z+80)-y)/1.15
GL=[(-299,625,-86,75),(-318,672,-74,58),(-331,712,-58,40)]
def gaunt(a,y,z):
    d,_=chain(a,y,z,GL); p=gplane(a,y,z)
    inn,_=chain(a,y,z,[(q[0],q[1],q[2],q[3]-9) for q in GL])
    d=smax(d,p,6); d=smax(d,-smax(inn,-p-26,4),4)
    # welt around the opening
    d=smin(d,smax(np.abs(chain(a,y,z,GL)[0]-1)-4,np.abs(p+7)-6,4),3)
    d=d+2.5*np.exp(-((y-700-.25*(a+331))/5)**2)
    return d
# ---- right hand on the hammer
D_=np.array([-.77,0,.638]);E_=np.array([.638,0,.77]);G=np.array([-322,771,-34.]);HC=np.array([-424,772,G[2]+102/.77*.638])
def hloc(x,y,z,o):
    X,Z=x-o[0],z-o[2]; return X*D_[0]+Z*D_[2], X*E_[0]+Z*E_[2], y-o[1]
def rhand(x,y,z):
    s,e,v=hloc(x,y,z,G)
    d,_=chain(x,y,z,[(-331,708,-58,39),(-334,738,-48,38)])
    d=smin(d,ell(s,v,e,(-2,-22,-12),(47,38,33)),26)
    fd=None
    for i,o in enumerate((-34,-12,11,33)):
        q=1-.07*abs(i-1.3); L=[(o*.96,-14,-29,18*q),(o,16,-31,18*q),(o,37,-10,17*q),(o,35,14,16*q),(o,16,27,15*q)]
        f,_=chain(s,v,e,spline(L,4)); fd=f if fd is None else smin(fd,f,5)
    d=smin(d,fd,12)
    t,_=chain(s,v,e,spline([(14,-34,2,20),(20,-28,24,18),(20,-6,35,17),(16,18,34,15)],4)); return smin(d,t,7)
def lhand(x,y,z):
    d,_=chain(x,y,z,[(331,708,-58,39),(338,738,-46,37)])
    d=smin(d,ell(x,y,z,(347,752,-38),(29,42,44)),24)
    fd=None
    for i,o in enumerate((34,12,-10,-31)):
        q=1-.08*abs(i-1.2); c=-36+o; dx=-3*i
        L=[(353,770,c,18*q),(366+dx,800,c+2,17.5*q),(358+dx,829-2*i,c+4,16.5*q),(336+dx,846-3*i,c+5,15.5*q),(318+dx,850-3*i,c+6,14.5*q)]
        f,_=chain(x,y,z,spline(L,4)); fd=f if fd is None else smin(fd,f,5)
    d=smin(d,fd,12)
    t,_=chain(x,y,z,spline([(328,734,-14,20),(303,752,6,20),(286,772,14,19),(278,790,14,18)],4)); return smin(d,t,14)
def gloves(x,y,z):
    g=gaunt(-np.abs(x),y,z); return np.where(x<0,smin(g,rhand(x,y,z),8),smin(g,lhand(x,y,z),8))
def handle(x,y,z):
    s,e,v=hloc(x,y,z,HC); r=np.sqrt(e*e+v*v); return smax(r-18.5-1.2*ss(-150,-230,s),np.maximum(s-59,-250-s),7)
def hammer(x,y,z):
    s,e,v=hloc(x,y,z,HC); a,b,c=np.abs(s),np.abs(e),np.abs(v)
    w=9*(np.minimum(c,82)/82)**2.2; d=smax(np.maximum(a-47+w,b-47+w),c-82,5)
    d=smax(d,(a+b)*.7071-(59-w*1.9),4); d=smax(d,(a+c)*.7071-83,4); return smax(d,(b+c)*.7071-83,4)
# ---- apron
AP=Mask([(-82,452),(82,452),(112,455),(121,464),(122,500),(131,560),(141,612),(147,650),(144,690),(143,705),(150,760),(164,850),(176,945),(174,962),(150,970),(100,979),(0,986),(-80,981),(-97,966),(-103,977),(-150,970),(-174,962),(-176,945),(-164,850),(-150,760),(-143,705),(-144,690),(-147,650),(-141,612),(-131,560),(-122,500),(-121,464),(-112,455)],smooth=False,pad=80,res=.5,blur=1.5)
KW=curve([660,700,760,850,960],[153,154,162,177,192]);KF=curve([660,700,760,850,960],[137,138,141,140,138])
def aprons(x,y,z):
    b=torso_s(x,y,z)-5; k=loft(x,z,KW(y),KF(y),KF(y),2.35)-0
    t=ss(655,690,y); d=b*(1-t)+k*t
    return d+1.5*np.sin(x*.05+y*.02)*ss(880,980,y)+2.5*np.sin(y*.11+.0008*x*x)*np.exp(-((y-640)/22)**2)-2.0*np.exp(-((y-730-.001*x*x)/10)**2)
def torso_s(x,y,z): return loft(x,z,TW(np.clip(y,365,999)),TF(np.clip(y,0,630)),TB(y),2.25)*.9
def apron(x,y,z):
    s=aprons(x,y,z); d=smax(np.abs(s)-4.5,AP(x,y),6); return np.where(z>0,d,20.)
PK=[[(-77,519),(74,519),(75,530),(76,619),(70,626),(0,629),(-68,626),(-76,619),(-76,530)],[(-106,743),(-60,748),(10,750),(17,755),(25,750),(60,748),(110,743),(113,800),(116,876),(110,883),(55,889),(0,891),(-55,889),(-108,883),(-114,876),(-111,800)]]
PM=[Mask(p,smooth=False,pad=60,res=.5,blur=1.2) for p in PK]
RV=[(-99,756),(101,756),(-102,872),(104,872)]
def pockets(x,y,z):
    s=aprons(x,y,z); m=np.minimum(PM[0](x,y),PM[1](x,y)); d=smax(np.abs(s-5)-5.5,m,5)
    for a,b in RV: d=smin(d,np.sqrt((x-a)**2+(y-b)**2+(s-10)**2)-5.5,1.5)
    return np.where(z>0,d,20.)
def beltf(x,y,z):
    f=loft(x,z,154,146,133,2.3); c=674+z*.085; d=smax(np.abs(f)-6,np.abs(y-c)-20,6); return d
ST=Mask([(-114,492),(-74,488),(-80,450),(-85,400),(-86,376),(-118,348),(-136,340),(-134,360),(-129,400),(-124,440)],smooth=False,pad=80,res=.5,blur=1.5)
def straps(x,y,z):
    a=-np.abs(x); s=np.where(z>-1000,loft(x,z,TW(y),TF(y),TB(y),2.25)*.9,0)
    s=smax(s,(332-y)*.9,14)
    d=smax(np.abs(s-5-8*ss(438,462,y))-4.5,ST(a,y),5); return np.where((z>-70),d,20.)
def buttons(x,y,z):
    a=np.abs(x); s=torso(x,y,z); return smax(np.sqrt((a-94)**2+(y-470)**2)-9.5,np.abs(s-20)-5,6)
# ---- scarf
def ring(P,x,y,z,sq=1.): return chain(np.abs(x),y*sq,z,spline([(p[0],p[1]*sq,p[2],p[3]) for p in P],8),0)
R1=[(0,309,-98,19),(50,310,-88,19),(82,318,-52,18),(86,334,-4,18),(60,360,40,16),(28,383,66,14),(0,392,76,13)]
R2=[(0,338,-118,16),(62,336,-108,17),(107,342,-70,18),(111,350,-20,20),(84,374,40,19),(40,394,74,16),(0,400,86,12)]
TRI=Mask([(-122,326),(122,326),(118,350),(60,384),(8,412),(0,415),(-8,412),(-60,384),(-118,350)],smooth=False,pad=80,res=.5,blur=2)
FD=Mask([(-126,338),(-126,350),(-90,378),(-42,405),(-14,410),(14,410),(42,405),(90,378),(126,350),(126,338),(96,300),(82,318),(76,335),(56,358),(26,380),(0,386),(-26,380),(-56,358),(-76,335),(-82,318),(-96,300)],smooth=False,pad=80,res=.5,blur=2)
def scarf(x,y,z):
    a=np.abs(x); d=ring(R1,x,y,z,.85)[0]; d=smin(d,ring(R2,x,y,z,.85)[0],5)
    s=torso(x,y,z); w=1.8*np.sin(np.hypot(x,(y-300)*1.3)*.17)
    t=smax(np.abs(s-6+w)-7,TRI(x,y),6); d=np.where(z<-20,smin(d,t,10),d)
    t=smax(np.abs(s-7+.6*w)-7,FD(x,y),7); d=np.where(z>-70,smin(d,t,9),d)
    k=ell(x,y,z,(0,394,84),(24,25,19)); k=k+1.5*np.exp(-((a-9)/3)**2)*ss(395,380,y)
    q,_=chain(a,y,(z-88-(y-400)*.48)/.55,spline([(9,404,0,8),(26,426,0,16),(41,448,0,16),(53,469,0,3)],6)); q=q*.7+1.8*np.exp(-((a-9-(y-404)*.62)/3.2)**2)
    return smin(d,smin(k,q,2),2)
# ---- pants
PW=curve([655,700,750,800,850,880],[143,146,155,164,170,172]);
LC=curve([780,860,920,945,965,1000,1026,1050],[86,101,110,113,112,119,118,117]);LW=curve([780,860,920,945,965,1000,1014,1030,1050],[86,73,74,77,71,80,74,60,55])
LZ=curve([780,860,920,1000,1050],[-8,-18,-26,-30,-30]);LD=curve([780,860,920,945,965,1000,1014,1030,1050],[112,96,86,87,79,87,81,66,60])
def pants(x,y,z):
    a=np.abs(x); h=loft(x,z,PW(y),118-0*y,np.interp(y,[655,740,800,880],[122,131,126,112]),2.3)
    h=smax(h,y-835+.25*np.abs(z),30); h=h+5*np.exp(-(x/9)**2)*ss(700,760,y)*(z<0)
    h=smin(h,ell(a,y,z,(70,782,-88),(66,66,46)),26)
    l=ell2(a-LC(y),z-LZ(y),LW(y),LD(y),2.2)*.9; l=smax(l,790-y,30); l=smax(l,y-1045,6)
    l=l+2.5*np.sin(y*.12+z*.045+a*.03)*ss(860,930,y)
    d=smin(h,l,16); return smax(d,655-y,4)
def tcuff(x,y,z):
    a=np.abs(x); t=y-1052+.13*(a-122)-.15*(z+30); r=ell2(a-122,z+30,77,86,2.3)-4*ss(0,34,t)-2.5*ss(-10,-32,t)+1.5*np.sin(a*.06+z*.05)
    d=smax(r,np.abs(t)-35,14); return smax(d,-smax(ell2(a-122,z+30,66,74,2.2),24-np.abs(t),4),6)
# ---- boots
BO=np.array([129,0,-46.]);an=np.radians(21)
def bl(x,z): a=np.abs(x)-BO[0]; b=z-BO[2]; return a*np.sin(an)+b*np.cos(an), a*np.cos(an)-b*np.sin(an)
def bupper(x,y,z):
    f,s=bl(x,z); d=ell2(f+6,s,60+2*np.sin(y*.21),57+1.5*np.sin(y*.21),2.1); d=smax(d,np.maximum(1070-y,y-1200),20)
    d=smin(d,ell(f,y,s,(-14,1194,0),(58,52,52)),24)
    i,_=chain(f,y,s,[(8,1134,0,50),(72,1194,2,50)]); d=smin(d,i,38)
    d=smin(d,ell(f,y,s,(100,1210,3),(66,48,62)),24); return d
def boots(x,y,z):
    f,s=bl(x,z); d=bupper(x,y,z)
    d=d+2.0*np.exp(-((toe(f,y,s))/2.2)**2)
    d=d+3*np.sin((y-1100)*.19+f*.01)*ss(1095,1115,y)*(1-ss(1140,1160,y))
    return smax(d,y-1226,4)
def toe(f,y,s): return f-(88-.45*(y-1180)-.007*s*s)
def bstrap(x,y,z):
    f,s=bl(x,z); d=bupper(x,y,z); p=(f*.72+(y-1160)*.69)-22+.006*s*s
    q=(f*.72+(y-1160)*.69)
    m=smax(np.abs(q-44+.004*s*s)-13,np.abs(s)-43,8); e=smax(np.abs(d-3)-4,m,4)
    m2=smax(np.abs(y-1118+.2*f)-16,np.abs(s)-34,8); e2=smax(np.abs(d-1)-3.5,m2,4)
    e=smin(e,e2,3); return np.where(f>10,smin(e,np.sqrt((np.abs(s)-35)**2+(q-41)**2+(d-6)**2)-5,2),20.)
SO=Mask([(-74,0),(-68,34),(-40,52),(0,54),(50,56),(95,65),(135,62),(162,38),(172,2),(162,-34),(135,-56),(95,-58),(50,-52),(0,-50),(-40,-49),(-68,-32)],n=8,pad=60,res=.5,blur=2)
def sole(x,y,z):
    f,s=bl(x,z); m=SO(f,s); b=1250-9*ss(-14,-6,f)*(1-ss(10,50,f))-6*ss(120,175,f)
    d=smax(m,np.maximum(1221-6*np.exp(-((f-14)/40)**2)-y,y-b),6); return d
