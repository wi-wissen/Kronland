import numpy as np
from sdf import *
import smithbody as B
import headcol as HC
T=lambda c,n:np.tile(np.array(c,float),(n,1))
def fbm(x,y,f,s):
    x,y=.83*x+.55*y,-.55*x+.83*y; x=x+14*np.sin(y*.031+s)+5*np.sin(y*.083); y=y+14*np.sin(x*.027+2*s)
    return (vnoise(x*f+31,y*f+57,s)+.5*vnoise(x*f*2.1+11,y*f*2.1+7,s+1)+.25*vnoise(x*f*4.3,y*f*4.3+3,s+2))/1.75
SH=(240,216,196)
def cloth(x,y,z,g,t):
    c=T(SH,len(x)); n=fbm(x+z*.5,y,.03,3); c=mix(c,np.array([208,178,144.]),ss(.42,.8,n)*.38)
    sl=.5*vnoise(g*.09+5,t*.9+3,33)+.5*vnoise(g*.9+5,t*.09+3,34); c=c*(1+.10*(sl-.5))[:,None]                 # linen slubs
    return mix(c,np.array([190,154,118.]),ss(.62,.85,fbm(x-z,y,.018,36))*.22)                               # soot and sweat
def torso(P):
    x,y,z=P.T; c=cloth(x,y,z,np.arctan2(x,z+1e-6)*140,y); d1=B.torso(x,y,z); d2=B.sleeve(x,y,z); bk=z<-40
    c=mix(c,np.array([150,120,92.]),np.exp(-((d1-d2+2)/1.6)**2)*.6)
    c=mix(c,np.array([160,130,100.]),np.exp(-((y-427-(x/150)**4*12)/1.4)**2)*bk*.6); c=mix(c,np.array([160,130,100.]),np.exp(-(x/1.3)**2)*bk*(y>427)*.6)
    v=np.maximum(np.clip(454-y,0,60)*.42-np.abs(x),np.minimum(112-np.abs(x),(398-y)-np.abs(x)*.12)); c=mix(c,HC.S*.95,ss(-1,1.5,v)*np.where(y<396,z>-30,z>40)); return mix(c,np.array([170,130,98.]),np.exp(-(v/1.6)**2)*(z>40)*(y<456)*(y>400)*.7)
def sleeve(P):
    x,y,z=P.T; t,u,w=B.armloc(x,y,z); return cloth(x,y,z,np.arctan2(w,u)*72,t)
def forearm(P):
    x,y,z=P.T; c=T(HC.S,len(P)); c=mix(c,np.array([236,116,80.]),ss(585,665,y)*.5); return mix(c,np.array([240,140,100.]),ss(.45,.8,fbm(x,y+z,.03,37))*.4)
def gloves(P):
    x,y,z=P.T; a=-np.abs(x); c=T((86,65,52),len(P)); n=fbm(x+z,y,.035,8); c=mix(c,np.array([62,46,37.]),ss(.4,.75,n)*.5)
    p=B.gplane(a,y,z); c=mix(c,np.array([92,58,40.]),ss(-14,-12.5,p)*.8); c=mix(c,np.array([42,30,24.]),np.exp(-((p+14)/1.3)**2)*.7)
    c=mix(c,np.array([48,36,30.]),np.exp(-((a+312+(y-650)*.32)/1.3)**2)*(y<706)*(z>-60)*.6); return c
def handle(P):
    s,e,v=B.hloc(*P.T,B.HC); c=T((158,92,52),len(P)); g=vnoise(v*.35+e*.12+20,s*.012+9,3); c=mix(c,np.array([112,60,34.]),ss(.45,.8,g)*.6)
    end=ss(-246,-249,s)+ss(49,52,s); return mix(c,np.array([176,110,66.]),end*.7)
def hammer(P):
    s,e,v=B.hloc(*P.T,B.HC); a,b,cc=np.abs(s),np.abs(e),np.abs(v); c=T((62,57,56),len(P)); n=fbm(s+e,v,.04,5); c=mix(c,np.array([45,42,43.]),ss(.4,.7,n)*.6)
    ed=ss(-2.2,-.8,(a+b)*.7071-(59-17.1*(np.minimum(cc,82)/82)**2.2))*(cc<74)+ss(108,112,np.maximum(a,b)+cc)*.5; return mix(c,np.array([128,120,117.]),np.clip(ed,0,1)*.7)
LE=np.array([108,60,39.]);LD=np.array([66,38,28.]);LO=np.array([150,80,44.])
def leather(x,y,z,s=0,f=.012):
    c=T(LE,len(x)); n=fbm(x+z*.4,y,f,20+s); m=fbm(x-z*.3,y,f*1.7,40+s); k=fbm(x+z*.2,y,f*4.5,60+s)
    c=mix(c,LD,ss(.35,.8,n+.25*(k-.5))*.55); c=mix(c,LO,ss(.52,.85,m+.35*(k-.5))*.38)
    return c*(1+.16*(fbm(x,y+z,f*12,80+s)-.5))[:,None]
SC=[(120,930,126,914),(60,812,78,796),(66,832,84,802),(-60,610,-52,604),(50,596,58,584),(20,950,34,944),(100,908,108,905)]
def scr(c,x,y,L=SC,col=(168,104,70),w=1.0,k=.7):
    for a,b,p,q in L:
        l=(p-a)**2+(q-b)**2; t=np.clip(((x-a)*(p-a)+(y-b)*(q-b))/l,0,1); c=mix(c,np.array(col,float),np.exp(-((x-a-t*(p-a))**2+(y-b-t*(q-b))**2)/w**2)*k)
    return c
def rim(c,m,x,y,w=3.,st=8,dash=True):
    c=mix(c,LO*1.02,np.exp(-((m+2)/w)**2)*.75); k=.5+.5*np.sign(np.sin((x+y)*.75)) if dash else 1
    return mix(c,np.array([58,32,24.]),np.exp(-((m+st)/1.0)**2)*k*.5)
def apron(P):
    x,y,z=P.T; c=leather(x,y,z); m=B.AP(x,y); c=rim(c,m,x,y)
    c=scr(c,x,y); return mix(c,np.array([164,86,44.]),ss(890,985,y)*ss(.35,.75,fbm(x,y,.035,60))*.5)
def pockets(P):
    x,y,z=P.T; c=leather(x,y,z,7); m=np.minimum(B.PM[0](x,y),B.PM[1](x,y)); c=rim(c,m,x,y)
    c=mix(c,np.array([62,34,25.]),np.exp(-((y-536)/1.2)**2)*(np.abs(x)<68)*.8*(.5+.5*np.sign(np.sin(x*.75))))
    c=scr(c,x,y)
    for a,b in B.RV: r=np.hypot(x-a,y-b); c=mix(c,np.array([170,100,66.]),1-ss(5,6.5,r))
    return c
def belt(P):
    x,y,z=P.T; c=leather(x,y,z,13)*.93; t=np.abs(y-674-z*.085); c=np.where((z>0)[:,None],scr(c,x,y,[(38,690,58,677),(58,677,56,669)],(48,26,20),1.3,.9),c); return mix(c,LO,np.exp(-((t-19)/2)**2)*.45)
def straps(P):
    x,y,z=P.T; c=leather(x,y,z,17); return rim(c,B.ST(-np.abs(x),y),x,y,2.5,7,False)
def buttons(P): return T((128,118,112),len(P))
def scarf(P):
    x,y,z=P.T; d=np.abs(B.ring(B.R1,x,y,z,.85)[0]-B.ring(B.R2,x,y,z,.85)[0])
    kn=B.ell(x,y,z,(0,394,84),(24,25,19)); g=np.exp(-(d/2.5)**2)*.6*(np.abs(x)>26)
    g=np.maximum(g,np.exp(-((kn-2)/2.0)**2)*(z>60)*(np.abs(x)<27)*(y<424)*.75); g=np.maximum(g,np.exp(-((np.abs(x)-8-.15*(y-394))/1.3)**2)*(kn<4)*(z>80)*.4)
    return mix(T(HC.MAG,len(P)),HC.MAG*.68,g)
def pants(P):
    x,y,z=P.T; c=T((112,102,91),len(P)); n=fbm(x+z*.6,y,.03,70); c=mix(c,np.array([88,80,72.]),ss(.4,.8,n)*.5)
    u=(x+z*.7); g=np.where(y>850,np.arctan2(np.abs(x)-B.LC(y),z-B.LZ(y))*78,np.arctan2(x,z+1e-6)*130); w=np.sin((g+y)*.849)*np.sin((g-y)*.849); c=c*(1+.12*w)[:,None]
    a=np.abs(x); c=mix(c,np.array([62,56,52.]),np.exp(-(x/1.5)**2)*(z<0)*(y<850)*.8)
    c=mix(c,np.array([66,59,54.]),np.exp(-((z+42-.06*(y-850))/1.4)**2)*(a>B.LC(y))*.6)
    pk=np.maximum(np.abs(a-76)-37,np.abs(y-721)-4); return mix(c,np.array([60,54,50.]),np.exp(-(pk/1.3)**2)*(z<-40)*.75)
def tcuff(P):
    x,y,z=P.T; c=T((174,113,65),len(P)); n=fbm(x+z,y,.03,80); c=mix(c,np.array([138,84,46.]),ss(.4,.72,n)*.6); return c*(1+.12*(fbm(x-z,y,.15,82)-.5))[:,None]
BC=np.array([142,77,49.])
def boots(P):
    x,y,z=P.T; f,s=B.bl(x,z); c=T(BC,len(P)); n=fbm(x+z,y,.025,90); k=fbm(x-z,y,.09,95)
    c=mix(c,np.array([92,48,33.]),ss(.4,.7,n+.25*(k-.5))*.65); c=mix(c,np.array([160,92,58.]),ss(.55,.8,fbm(f,y,.03,97))*.45*(B.toe(f,y,s)>0))
    return c*(1+.12*(k-.5))[:,None]
def bstrap(P): x,y,z=P.T; return mix(T(BC*1.06,len(P)),np.array([96,50,34.]),ss(.4,.75,fbm(x+z,y,.04,99))*.55)
def sole(P): 
    c=T((108,59,37),len(P)); return mix(c,np.array([80,42,30.]),ss(1244,1250,P[:,1])*.6)

# ---- forge props and the crate
def anvil(P):
    x,y,z=P.T; c=T((60,57,58),len(P)); n=fbm(x+z,y,.03,120); c=mix(c,np.array([96,62,46.]),ss(.5,.8,n)*.45); return mix(c,np.array([126,120,117.]),ss(808,805.5,y)*(x>-108)*.8)
def block(P):
    x,y,z=P.T; r=np.hypot(x-B.AC[0],z-B.AC[2]); g=np.arctan2(z-B.AC[2],x-B.AC[0]); c=T((104,72,48),len(P)); c=mix(c,np.array([62,42,31.]),ss(.4,.7,vnoise(g*9+20,y*.012,121))*.8)
    top=(1-ss(905.5,908,y)); c=mix(c,mix(T((178,128,82),len(P)),np.array([128,84,50.]),.5+.5*np.sin(r*.75+2*vnoise(x*.05,z*.05,122))),top)
    b=np.minimum(np.abs(y-950),np.abs(y-1190)); return mix(c,np.array([58,54,54.]),(b<13)*(1-top))
def tongs(P): x,y,z=P.T; return mix(T((66,62,62),len(P)),np.array([104,68,50.]),ss(.5,.8,fbm(x+z,y,.05,123))*.4)
def hot(P):
    x,y,z=P.T; k=ss(75,20,x); return mix(T((110,42,30),len(P)),mix(T((226,84,22),len(P)),np.array([255,196,84.]),ss(50,-25,x)),k)
def crate(P):
    x,y,z=P.T; q=np.abs(np.abs(x)-B.KH[0])<9; k=np.floor((y-B.KC[1]+B.KH[1])/31); g=vnoise((x+z)*.03+k*7,y*.5,124); c=T((176,126,78),len(P)); c=mix(c,np.array([128,82,48.]),ss(.3,.8,g)*.6); c=c*(.88+.24*vnoise(k*3.3+5,0*k,125))[:,None]
    ro=B.rope(x,y,z)<1; return np.where(ro[:,None],np.array([196,164,116.])*(.8+.2*np.sin((x+y+z)*.9))[:,None],c)
