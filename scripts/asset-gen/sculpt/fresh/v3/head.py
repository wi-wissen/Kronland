"""Head parts as signed distance fields. Units: 1/4 sheet pixel. x right (viewer), v down, z to the front."""
import numpy as np
from sdf import *
W=curve([250,300,480,600,700,800,870,900,1000,1100,1160],[285,300,320,322,320,306,284,268,245,200,150])
F=curve([250,300,350,400,480,590,700,800,905,960,1060,1160],[350,375,402,426,440,385,378,396,434,432,425,370])
def theta(x,z): return np.arctan2(np.abs(x),z)
EYE=(115,597,214); ER=120.
def eye_u(x): return np.abs(x)
# almond opening, front view, |x| (mirrored)
OPEN=Mask([(92,612),(93,577),(111,551),(143,540),(178,545),(209,567),(231,604),(214,628),(178,646),(140,648),(108,636)],n=12,res=.5)
MOUTH=Mask([(0,884),(100,878),(160,866),(187,866),(188,905),(180,955),(158,985),(118,1003),(95,985),(68,968),(55,938),(0,936),(-55,938),(-68,968),(-95,985),(-118,1003),(-158,985),(-180,955),(-188,905),(-187,866),(-160,866),(-100,878)],n=6)
R0=330.
def th(a): return np.radians(a)*R0
CHEEK=Mask([(-60,300),(-60,835),(th(8),815),(th(20),782),(th(30),786),(th(40),822),(th(46),872),(th(50),892),(th(56),862),(th(64),812),(th(72),765),(th(76),700),(th(77),640),(th(76),560),(th(73),500),(th(70),440),(th(68),300)],n=8)
BROW=Mask([(46,428),(52,416),(90,412),(160,407),(205,414),(247,443),(277,490),(287,524),(280,533),(262,521),(225,502),(180,494),(120,495),(64,496),(47,486)],n=8)
def skull(x,v,z):
    w,f=W(v),F(v); bk=np.where(z>0,f,385.)
    d=ell2(x,z,w,bk,2.0)
    d=smax(d,(300-v)*.8,40); d=smax(d,(v-1130)*.8,120); d=smax(d,(v-(860+(z+100)*.8))*.75,80)
    return d
def nose(x,v,z):
    a=np.abs(x)
    d=ell(x,v,z,(0,728,462),(112,95,100))
    br,_=chain(x,v,z,[(0,470,392,46),(0,560,386,46),(0,640,408,58)])
    d=smin(d,br,70)
    w=ell(a,v,z,(94,746,416),(50,49,62))
    d=smin(d,w,26)
    n=ell(a,v,z,(66,802,432),(28,20,34))
    return smax(d,-n,24)
def lids(x,v,z):
    a=np.abs(x); return np.sqrt((a-EYE[0])**2+((v-EYE[1])*1.02)**2+(z-EYE[2])**2)-(ER+10)
def skin_raw(x,v,z):
    a=np.abs(x)
    d=skull(x,v,z)
    d=smin(d,ell(a,v,z,(205,745,225),(110,95,120)),90)           # cheeks
    d=smin(d,ell(a,v,z,(108,668,332),(58,74,54)),70)
    d=smin(d,ell(a,v,z,(128,468,322),(112,46,92)),80)            # brow ridge
    d=smax(d,-ell(a,v,z,(150,600,452),(130,72,118)),80)          # sockets
    d=smin(d,lids(x,v,z),50)
    d=smin(d,nose(x,v,z),74-46*ss(665,730,v))
    d=d-13*np.exp(-((v-922)/24)**2-(a/115)**2)*(z>150)                # lower lip roll
    ml=892-30*(a/180)**2
    g=np.sqrt((v-ml)**2+(z-F(v)*np.sqrt(np.clip(1-(a/W(v))**2,0,1)))**2)-5
    d=np.where(a<185,smax(d,-g,14),d)
    return d
def skin(x,v,z):
    d=skin_raw(x,v,z); a=np.abs(x)
    near=(z>150)&(np.abs(v-597)<120)&(a<300)&(a>30)
    o=np.where(near,OPEN(a,v),200.)
    s=np.sqrt((a-EYE[0])**2+(v-EYE[1])**2+(z-EYE[2])**2)-(ER-6)
    o=o-.55*np.clip(s-18,0,60)
    d=np.where(near,smax(d,-np.maximum(o-4,-(z-180)),8),d)
    return d
def eyeball(x,v,z):
    a=np.abs(x); return np.sqrt((a-EYE[0])**2+(v-EYE[1])**2+(z-EYE[2])**2)-ER
def groove(p,c): # p cyclic coordinate -> narrow valley 0..1
    f=p-np.floor(p); return np.exp(-((f-.5)/c)**2)
def strands(x,v,z):
    """clump valleys and fine strands along the beard flow"""
    t=np.arctan2(x,np.maximum(z,-1e4)); s=t+np.sign(x)*(.00035)*(v-900)*ss(.3,1.,np.abs(t))
    s=s+.05*np.sin(v*.012+3*s)
    p=s*4.6+1.1*(vnoise(s*2.2+50,v*.005+3,1)-.5)+.5*(vnoise(s*9+50,v*.012+3,4)-.5); c=p-np.floor(p); big=(4*c*(1-c))**.55
    k=vnoise(p+77,0*v+5,8); big=1-(1-big)*(.35+.65*k)*ss(820+110*k,960+110*k,v+160*np.abs(np.sin(t)))   # clumps open towards the tips
    fine=vnoise(s*30+90,v*.006,2); xf=vnoise(s*85+90,v*.008,3)
    return s,big,fine,xf
Bw=curve([600,760,850,950,1000,1050,1100,1150,1185,1200],[335,344,350,350,338,308,252,176,95,30])
Bf=curve([600,850,935,960,1000,1080,1140,1185,1200],[400,425,441,452,466,476,462,425,390])
CR=[(-.09,1010,1190),(.085,1050,1150)]
def crease(s,v):
    g=np.zeros(s.shape)
    for s0,a,b in CR:
        w=ss(a,a+80,v)*ss(b,b-60,v); g=np.maximum(g,np.exp(-((s-s0-.00022*(v-a)*np.sign(s0))*340/8)**2)*w)
    return g
def beard(x,v,z):
    return smin(beard0(x,v,z),moust(x,v,z),24)
def beard0(x,v,z):
    f=Bf(v); d=ell2(x,z-0,Bw(v),f,2.25)*.92
    d=smax(d,(v-1196)*.8,30)
    # rear edge in side view
    L=(z+60)*-1.0; d=smax(d,L,40)
    q=((v-985)*250-(z+30)*185)/311.; d=smax(d,q,60)              # jaw line
    sk=skull(x,v,z)
    t=theta(x,z)*R0
    d=smax(d,sk-ss(690,930,v)*200-(8+32*ss(640,790,v))*ss(200,20,z)*ss(1000,800,v)-14,40)                          # thin sideburns
    c=CHEEK(t,v)*1.0
    m=np.where(z>120,MOUTH(x,v),300.)
    lim=10+.55*np.minimum(np.clip(c,0,400),np.clip(m,0,400)*1.1); d=smax(d,sk-np.where(z>-40,lim,300),40)
    c=np.where(z>-150,c,300)
    tt=t*.052+.8*vnoise(t*.02+5,v*0+2,7); tooth=tt-np.floor(tt); rag=(16*np.minimum(tooth/.7,(1-tooth)/.3)-8)*ss(748,790,v)*(.5+vnoise(np.floor(tt)+9,v*0+4,6))
    d=smax(d,-(c+rag-2),30)
    tb=np.abs(x)*.07+.7*vnoise(np.abs(x)*.03+5,v*0+8,9); tb=tb-np.floor(tb); rm=(6*np.minimum(tb/.6,(1-tb)/.4)-3)*ss(930,965,v)
    d=smax(d,-(m-9+rm),22)
    s,b,fi,xf=strands(x,v,z)
    d=d+5*crease(s,v)*ss(0,30,np.maximum(m,0))
    d=d+13*(1-b)*ss(5,60,np.maximum(c,0))*ss(0,40,np.maximum(m,0))+4*(fi-.5)
    return d
MP=spline([(16,840,430,43),(70,834,426,53),(126,823,396,56),(176,818,344,46),(214,842,292,37),(236,885,240,32),(243,930,190,28)],6)
def mousts(x,v,z,T=None):
    a=np.abs(x)
    if T is None: d,T=chain(a,v,z,MP)
    g=lambda k:np.interp(T,np.arange(len(MP)),MP[:,k])
    e=.8; tx=np.interp(T+e,np.arange(len(MP)),MP[:,0])-np.interp(T-e,np.arange(len(MP)),MP[:,0]); tv=np.interp(T+e,np.arange(len(MP)),MP[:,1])-np.interp(T-e,np.arange(len(MP)),MP[:,1])
    l=np.sqrt(tx*tx+tv*tv)+1e-6; c=(-(a-g(0))*tv+(v-g(1))*tx)/l
    return np.arctan2(c,z-g(2)),T
def moust(x,v,z):
    a=np.abs(x); d,T=chain(a,v,z,MP); psi,_=mousts(x,v,z,T)
    st=vnoise(psi*1.9+20,T*.10,11)
    d=d+(9*(1-ss(.2,.6,st))+4.5*(vnoise(psi*4.5+7,T*.12,15)-.5))*ss(19,10,T)
    return d+9*np.exp(-(a/14)**2)*ss(840,885,v)
def brow(x,v,z):
    a=np.abs(x); sk=skin_raw(x,v,z); m=BROW(a,v)
    st=vnoise((a*.8+v*.35)*.07,v*.01,5)
    d=smax(np.abs(sk)-(27-7*ss(150,285,a)),m,20)+4*(st-.5)+1.5*(vnoise((a*.8+v*.35)*.2,v*.01,6)-.5)
    return np.where(z>50,d,200.)
def hair(x,v,z):
    sk=np.where(z>0,skull(x,v,z),ell2(x,z,W(np.minimum(v,800))-ss(0,-300,z)*20,385.-40*ss(650,850,v)-75*ss(810,940,v),2.0))
    a=np.abs(x); t=theta(x,z)*R0
    d=np.abs(sk)-22-22*ss(-260,-160,z)*ss(170,20,z)*ss(760,640,v)+12*ss(640,760,v)*ss(-120,-40,z)
    d=smax(d,-CHEEK(np.minimum(t,R0*2),v)+4,24)
    lo=935-ss(-330,-170,z)*115; lo=np.where(z>-120,900-110*ss(-20,-70,z),lo)
    d=smax(d,-np.where(z>120,MOUTH(x,v)-60,300.),10)
    d=smax(d,(v-lo)*.8,80); d=smax(d,300-v,20)
    s=vnoise(np.arctan2(x,-z)*14+30,v*.004,9); s2=vnoise(v*.03+z*.012,z*.004,4)
    k=ss(-150,-50,z); return d+8*((1-k)*(1-ss(.2,.5,s))+k*(1-ss(.2,.5,s2)))
# ---- ear: outline in side view (su,v) relative to ear centre
EO=Mask([(-10,-152),(40,-145),(82,-110),(100,-50),(98,10),(92,60),(100,110),(88,140),(55,146),(15,128),(-30,90),(-75,35),(-108,-30),(-112,-85),(-80,-130)],n=10,pad=80,res=.5,blur=2)
EB=Mask([(-5,-104),(45,-94),(66,-55),(60,-12),(48,18),(58,45),(50,70),(22,66),(-12,38),(-48,0),(-72,-45),(-58,-88)],n=10,pad=80,res=.5,blur=5)
EC=Mask([(20,-40),(50,-28),(50,10),(45,45),(20,45),(-8,18),(-22,-12),(-8,-34)],n=10,pad=80,res=.5,blur=9)
EA=np.radians(29)
def ear(x,v,z):
    a=np.abs(x); px,pv,pz=a-392,v-733,z+128
    px,pv,pz=px/1.06,pv/1.04,pz/1.12
    # local: b = towards the front, n = outwards
    b=pz*np.cos(EA)-px*np.sin(EA); b=pz*np.cos(EA)+(-px)*np.sin(EA); n=pz*np.sin(EA)+px*np.cos(EA)
    o=EO(b,pv); e=EB(b,pv); c=EC(b,pv)
    top=26+10*(1-ss(-60,0,o))*0
    top=top+5*np.exp(-((o+20)/14)**2)-26*(1-ss(-24,8,e))-17*(1-ss(-26,8,c))
    top=top+20*np.exp(-(((b-62)/20)**2+((pv-12)/26)**2))                    # tragus
    top=top+17*np.exp(-((np.hypot((b-18)*1.0,(pv+22)*.8)-50)/10)**2)*ss(30,-5,b)*ss(60,25,pv)       # antihelix
    d=smax(smax(n-top,-46-n,40),o,42)
    return d*.85
# ---- cap
ca,sa=np.cos(np.radians(27.4)),np.sin(np.radians(27.4))
def capf(x,v,z):
    dz=z-33;du=574-v; return dz*ca+du*sa, -dz*sa+du*ca
def ribp(x,f): return np.arctan2(x/400,f/455)/(2*np.pi)*22
def cuff(x,v,z):
    f,h=capf(x,v,z)
    r=ell2(x,f,410,468,2.03); hh=112
    r=r+18*((h-100)/110)**2
    top=ss(-440,440,f)*30+212
    d=smax(smax(r,-(h-26*ss(150,460,f)),62),h-top,60)
    g=groove(ribp(x,f)+.5,.10)
    d=d+3.5*g*ss(-40,0,r+30)
    return d
BP=spline([(0,204,-40,110),(0,224,-190,110),(0,275,-310,112),(0,360,-400,108)],6)
def dome(x,v,z):
    f,h=capf(x,v,z)
    d=ell(x,h,f,(0,185,-8),(376,308,418))
    d=smax(d,120-h,20)
    b,_=chain(x*.53,v,z,BP)
    d=smin(d,b,9+45*ss(320,235,v)); d=d+4.5*(1-folds(np.arctan2(x,f)*200,h,.02,.006,81))*ss(0,-200,f)*ss(200,260,h)
    return d
def neck(x,v,z):
    import body as B
    d=ell2(x,z+48,300,246,2.1); X,Y,Z=x/4,v/4+50,z/4
    t=(loft_(X,Y,Z)-3.5)*4; t=smax(t,-(z-40),20); t=smax(t,np.abs(x)-430,10); t=smax(t,1330-v,10); d=smin(d,t,70)
    return smax(smax(d,770-v,60),v-1420,10)
def loft_(x,y,z):
    import body as B
    return B.loft(x,z,B.TW(y),B.TF(y),B.TB(y),2.25)*.9
