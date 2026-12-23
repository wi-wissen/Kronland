"""what only the smith has: gauntlets with his two hands, hammer, forge props, crate. Units: figure units."""
from blocks.mats import *
from engine.figure import Part
# ------------------------------------------------ gauntlets
GL=[(-299,625,-86,75),(-318,672,-74,58),(-331,712,-58,40)]
def gplane(a,y,z): return (635+.485*(a+300)-.29*(z+80)-y)/1.15
def gaunt(a,y,z):
    d,_=chain(a,y,z,GL); p=gplane(a,y,z); inn,_=chain(a,y,z,[(q[0],q[1],q[2],q[3]-9) for q in GL]); d=smax(d,p,6); d=smax(d,-smax(inn,-p-26,4),4); d=smin(d,smax(np.abs(chain(a,y,z,GL)[0]-1)-4,np.abs(p+7)-6,4),3)
    g=np.arctan2(z+60,a+331)*50; return d-5*(wr(lambda g:folds(y+.25*g,g,.05,.012,23),z+60,a+331,50)-.5)*ss(668,695,y)*ss(735,712,y)-3.5*(wr(lambda g:folds(g,y,.02,.012,25),z+60,a+331,50)-.5)*ss(620,650,y)*ss(700,680,y)
D_=np.array([-.77,0,.638]);E_=np.array([.638,0,.77]);G=np.array([-322,771,-34.]);HC=np.array([-424,772,G[2]+102/.77*.638])
def hloc(x,y,z,o): X,Z=x-o[0],z-o[2]; return X*D_[0]+Z*D_[2], X*E_[0]+Z*E_[2], y-o[1]
def rhand(x,y,z):
    s,e,v=hloc(x,y,z,G); d,_=chain(x,y,z,[(-331,708,-58,39),(-334,738,-48,38)]); d=smin(d,ell(s,v,e,(-2,-22,-12),(47,38,33)),26); fd=None
    for i,o in enumerate((-34,-12,11,33)): q=1-.07*abs(i-1.3); f,_=chain(s,v,e,spline([(o*.96,-14,-29,18*q),(o,16,-31,18*q),(o,37,-10,17*q),(o,35,14,16*q),(o,16,27,15*q)],4)); fd=f if fd is None else smin(fd,f,5)
    d=smin(d,fd,12); t,_=chain(s,v,e,spline([(14,-34,2,20),(20,-28,24,18),(20,-6,35,17),(16,18,34,15)],4)); return smin(d,t,7)
_q=lambda i:1-.08*abs(i-1.2)
LF=[[(353,770,-36+o,18*_q(i)),(366-3*i,800,-34+o,17.5*_q(i)),(358-3*i,829-2*i,-32+o,16.5*_q(i)),(336-3*i,846-3*i,-31+o,15.5*_q(i)),(318-3*i,850-3*i,-30+o,14.5*_q(i))] for i,o in enumerate((34,12,-10,-31))]
LT=[(328,734,-14,20),(303,752,6,20),(286,772,14,19),(278,790,14,18)]
def lhand(x,y,z):
    d,_=chain(x,y,z,[(331,708,-58,39),(338,738,-46,37)]); d=smin(d,ell(x,y,z,(347,752,-38),(29,42,44)),24); fd=None
    for L in LF: f,_=chain(x,y,z,spline(L,4)); fd=f if fd is None else smin(fd,f,5)
    d=smin(d,fd,12); t,_=chain(x,y,z,spline(LT,4)); return smin(d,t,14)
def gloves(x,y,z): g=gaunt(-np.abs(x),y,z); return np.where(x<0,smin(g,rhand(x,y,z),8),smin(g,lhand(x,y,z),8))
def glovecol(P,u,v):
    x,y,z=P.T; a=-np.abs(x); c=T((86,65,52),len(P)); n=fbm(x+z,y,.035,8); c=mix(c,A((62,46,37)),ss(.4,.75,n)*.5); p=gplane(a,y,z); c=mix(c,A((92,58,40)),ss(-14,-12.5,p)*.8); c=mix(c,A((42,30,24)),np.exp(-((p+14)/1.3)**2)*.7); return mix(c,A((48,36,30)),np.exp(-((a+312+(y-650)*.32)/1.3)**2)*(y<706)*(z>-60)*.6)
def gloverel(P,u,v):
    x,y,z=P.T; a=-np.abs(x); p=gplane(a,y,z); se=np.exp(-((a+312+(y-650)*.32)/1.6)**2)*(y<706)*(z>-60); d=p+14; st=-.9*gauss(d+8,1.5)+1.5*gauss(d+8,1.)*ss(-.25,.2,np.sin((a*1.3+z)*.8)); return leather_rel(x,y,z,.8)-.9*np.exp(-((p+14)/1.4)**2)-.9*se+st*.5
# ------------------------------------------------ hammer
def handle(x,y,z): s,e,v=hloc(x,y,z,HC); r=np.sqrt(e*e+v*v); return smax(r-18.5-1.2*ss(-150,-230,s),np.maximum(s-59,-250-s),7)
def hammer(x,y,z):
    s,e,v=hloc(x,y,z,HC); a,b,c=np.abs(s),np.abs(e),np.abs(v); w=7*(np.minimum(c,82)/82)**2.2; d=smax(np.maximum(a-47+w,b-47+w),c-82,5); d=smax(d,(a+b)*.7071-(58-w*1.7+3*vnoise(v*.06+9,s*0+3,33)),1.5); d=smax(d,(a+c)*.7071-83,4); d=smax(d,(b+c)*.7071-83,4); n=vnoise(s*.09+20,v*.07+40,31)*vnoise(e*.09+20,v*.09+10,32); return d+1.2*ss(.45,.8,n)
def hamcol(P,u,q):
    s,e,v=hloc(*P.T,HC); a,b,cc=np.abs(s),np.abs(e),np.abs(v); c=T((62,57,56),len(P)); c=mix(c,A((45,42,43)),ss(.4,.7,fbm(s+e,v,.04,5))*.6); ed=ss(-2.2,-.8,(a+b)*.7071-(59-17.1*(np.minimum(cc,82)/82)**2.2))*(cc<74)+ss(108,112,np.maximum(a,b)+cc)*.5; return mix(c,A((128,120,117)),np.clip(ed,0,1)*.7)
def hamrel(P,u,q): s,e,v=hloc(*P.T,HC); a,b=warp(s+e,v,.03,9); sc=ridge(vnoise(a*.02+2+.12*b,b*.012+5,35),.015); return .16*grain(s-e,v,.3,33)-.25*sc+.5*grain(s+e,v,.06,34)
# ------------------------------------------------ forge: stands where he hits it, only visible while he hammers
AC=np.array([-20.,0,262.]); FACE=805.
def anvil(x,y,z):
    X,Z=x-AC[0],z-AC[2]; d=box(X,y,Z,(0,FACE+16,0),(86,16,36),3); t=np.clip((-X-80)/95,0,1); h=np.sqrt(((y-(FACE+15-4*t))*1.05)**2+Z**2)-(31*np.sqrt(1-t)+2); d=smin(d,smax(h,np.abs(X+125)-52,4),6)
    w=ss(FACE+32,FACE+56,y)*ss(904,884,y); b=box(X,y,Z,(0,868,0),(74,38,40),4); return smin(d,smax(b,smax(np.abs(X)-74+34*w,np.abs(Z)-40+16*w,6),4),8)
def block(x,y,z): X,Z=x-AC[0],z-AC[2]; r=np.hypot(X,Z); d=smax(r-75-5*ss(1000,1250,y),np.maximum(906-y,y-1249.9),5); bn=np.minimum(np.abs(y-950),np.abs(y-1190)); return smin(d,smax(r-81.5-5*ss(1000,1250,y),bn-12,2),1)
TA=np.array([186,750,198.]); TB_=np.array([44,796,261.]); TD=N(TB_-TA); TS=N(np.cross([0,1.,0],TD)); TU=np.cross(TD,TS)
def tongs(x,y,z):
    p=np.stack([x-TA[0],y-TA[1],z-TA[2]],-1); s,u,t=p@TS,p@TU,p@TD; L=float(np.linalg.norm(TB_-TA)); d=None
    for q in(-1,1): k,_=chain(s,u,t,spline([(q*9,0,-70,8),(q*8.5,0,60,8.5),(q*14,0,L-75,8),(-q*2,0,L-42,8.5),(-q*17,0,L-20,8),(-q*13,0,L+16,7)],4)); d=k if d is None else smin(d,k,2)
    return smin(d,np.maximum(np.hypot(s,t-L+45)-13,np.abs(u)-10),3)
def hot(x,y,z): return box(x,y,z,(4,FACE-6,AC[2]),(66,6,12),2.5)
KC=np.array([0,640,262.]);KH=np.array([112,78,82.])
def rope(x,y,z): return chain(np.abs(x),y,z,spline([(112,592,KC[2]-34,9),(133,612,KC[2]-28,9),(136,622,KC[2],9.5),(133,612,KC[2]+28,9),(112,592,KC[2]+34,9)],5))[0]
def crate(x,y,z):
    X,Y,Z=x-KC[0],y-KC[1],z-KC[2]; d=box(X,Y,Z,(0,0,0),KH-6,4); g=(Y+KH[1])/31; g=np.abs(g-np.round(g))*31; d=d+2.5*np.exp(-(g/2)**2)*(np.abs(Y)<70)
    for a in(-1,1): d=smin(d,box(np.abs(X),Y,Z,(KH[0]-15,0,a*(KH[2]-3)),(15,KH[1],5),2),1); d=smin(d,box(X,Y,Z,(0,a*(KH[1]-8),0),(KH[0],8,KH[2]),2),1)
    d=smax(d,-box(X,Y,Z,(0,-KH[1],0),(KH[0]-14,16,KH[2]-14),3),2); return smin(d,rope(x,y,z),1)
IR=metal(); WD=wood()
def anvilcol(c,P): x,y,z=P.T; return mix(c,A((126,120,117)),ss(808,805.5,y)*(x>-108)*.8)
def blockcol(c,P):
    x,y,z=P.T; r=np.hypot(x-AC[0],z-AC[2]); g=np.arctan2(z-AC[2],x-AC[0]); c=T((104,72,48),len(P)); c=mix(c,A((62,42,31)),ss(.4,.7,vnoise(g*9+20,y*.012,121))*.8); top=(1-ss(905.5,908,y)); c=mix(c,mix(T((178,128,82),len(P)),A((128,84,50)),.5+.5*np.sin(r*.75+2*vnoise(x*.05,z*.05,122))),top); b=np.minimum(np.abs(y-950),np.abs(y-1190)); return mix(c,A((58,54,54)),(b<13)*(1-top))
def hotcol(c,P): x,y,z=P.T; return mix(T((110,42,30),len(P)),mix(T((226,84,22),len(P)),A((255,196,84)),ss(50,-25,x)),ss(75,20,x))
def cratecol(c,P): x,y,z=P.T; k=np.floor((y-KC[1]+KH[1])/31); g=vnoise((x+z)*.03+k*7,y*.5,124); c=T((176,126,78),len(P)); c=mix(c,A((128,82,48)),ss(.3,.8,g)*.6); c=c*(.88+.24*vnoise(k*3.3+5,0*k,125))[:,None]; return np.where((rope(x,y,z)<1)[:,None],A((196,164,116))*(.8+.2*np.sin((x+y+z)*.9))[:,None],c)
def parts():
    lm=Mat(glovecol,gloverel,(.46,.16),0,.35,.8); hm=Mat(hamcol,hamrel,(.42,.16),.35,.7,.6)
    return [Part('gloves',gloves,lm,bind='hand',tri=2800,dens=1.05,vox=1.2),Part('handle',handle,wood(axis=D_),bind='tool:hammer',tri=190,vox=1.1),Part('hammer',hammer,hm,bind='tool:hammer',tri=300,dens=1.1,vox=1.1),
     Part('anvil',anvil,IR,bind='prop:forge',tri=250,dens=.6,vox=1.4,color=anvilcol),Part('block',block,WD,bind='prop:forge',tri=240,dens=.4,vox=1.8,color=blockcol),Part('tongs',tongs,IR,bind='prop:tongs',tri=230,dens=.5,vox=1.),Part('hot',hot,IR,bind='prop:forge',tri=12,dens=.8,vox=1.,color=hotcol),Part('crate',crate,WD.but(rough=(.72,.1),wear=.3,cav=.3),bind='prop:crate',tri=250,dens=.6,vox=1.4,color=cratecol)]
HANDS=dict(L=dict(fingers=[np.array([p[:3] for p in L]) for L in LF],thumb=np.array([(334,722,-24)]+[p[:3] for p in LT])),R=None)
