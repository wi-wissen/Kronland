import numpy as np
from sdf import *
import body as B
import headcol as HC
T=lambda c,n:np.tile(np.array(c,float),(n,1))
def fbm(x,y,f,s):
    x,y=.83*x+.55*y,-.55*x+.83*y; x=x+14*np.sin(y*.031+s)+5*np.sin(y*.083); y=y+14*np.sin(x*.027+2*s)
    return (vnoise(x*f+31,y*f+57,s)+.5*vnoise(x*f*2.1+11,y*f*2.1+7,s+1)+.25*vnoise(x*f*4.3,y*f*4.3+3,s+2))/1.75
SH=(234,212,186)
def shirt(P):
    x,y,z=P.T; a=-np.abs(x); c=T(SH,len(P)); n=fbm(x+z*.5,y,.03,3); c=mix(c,np.array([214,188,156.]),ss(.45,.8,n)*.35)
    w=.5+.25*np.sin((x+z)*1.1)+.25*np.sin(y*1.1); c=c*1.0
    d1=B.torso(x,y,z); d2=B.sleeve(x,y,z); se=np.exp(-((d1-d2)/1.5)**2); c=mix(c,np.array([150,120,92.]),se*.55)
    bk=z<-40; tor=d1<d2
    c=mix(c,np.array([160,130,100.]),np.exp(-((y-427-(x/150)**4*12)/1.4)**2)*bk*tor*.6); c=mix(c,np.array([160,130,100.]),np.exp(-(x/1.3)**2)*bk*(y>427)*.6)
    v=np.maximum(np.clip(454-y,0,60)*.42-np.abs(x),np.minimum(80-np.abs(x),(396-y)-np.abs(x)*.35)); c=mix(c,HC.S*.95,ss(-1,1.5,v)*np.where(y<396,z>-30,z>40)); c=mix(c,np.array([170,130,98.]),np.exp(-(v/1.6)**2)*(z>40)*(y<456)*(y>400)*.7)
    return c
def forearm(P):
    x,y,z=P.T; c=T(HC.S,len(P)); return mix(c,np.array([238,122,84.]),ss(590,670,y)*.45)
def gloves(P):
    x,y,z=P.T; a=-np.abs(x); c=T((84,63,50),len(P)); n=fbm(x+z,y,.035,8); c=mix(c,np.array([62,46,37.]),ss(.4,.75,n)*.5)
    p=B.gplane(a,y,z); c=mix(c,np.array([92,58,40.]),ss(-14,-12.5,p)*.8); c=mix(c,np.array([42,30,24.]),np.exp(-((p+14)/1.3)**2)*.7)
    c=mix(c,np.array([48,36,30.]),np.exp(-((a+312+(y-650)*.32)/1.3)**2)*(y<706)*(z>-60)*.6); return c
def handle(P):
    s,e,v=B.hloc(*P.T,B.HC); c=T((158,92,52),len(P)); g=vnoise(v*.35+e*.12+20,s*.012+9,3); c=mix(c,np.array([112,60,34.]),ss(.45,.8,g)*.6)
    end=ss(-246,-249,s)+ss(49,52,s); return mix(c,np.array([176,110,66.]),end*.7)
def hammer(P):
    s,e,v=B.hloc(*P.T,B.HC); a,b,cc=np.abs(s),np.abs(e),np.abs(v); c=T((70,64,63),len(P)); n=fbm(s+e,v,.04,5); c=mix(c,np.array([52,48,49.]),ss(.4,.7,n)*.6)
    ed=ss(-2.2,-.8,(a+b)*.7071-(59-17.1*(np.minimum(cc,82)/82)**2.2))*(cc<74)+ss(108,112,np.maximum(a,b)+cc)*.5; return mix(c,np.array([128,120,117.]),np.clip(ed,0,1)*.7)
LE=np.array([106,59,38.]);LD=np.array([74,42,30.]);LO=np.array([138,76,44.])
def leather(x,y,z,s=0,f=.012):
    c=T(LE,len(x)); n=fbm(x+z*.4,y,f,20+s); m=fbm(x-z*.3,y,f*1.7,40+s); c=mix(c,LD,ss(.35,.8,n)*.6); return mix(c,LO,ss(.5,.9,m)*.55)
SC=[(120,930,126,914),(60,812,78,796),(66,832,84,802),(-60,610,-52,604),(50,596,58,584),(20,950,34,944),(100,908,108,905)]
def scr(c,x,y,L=SC,col=(168,104,70),w=1.0,k=.7):
    for a,b,p,q in L:
        l=(p-a)**2+(q-b)**2; t=np.clip(((x-a)*(p-a)+(y-b)*(q-b))/l,0,1); c=mix(c,np.array(col,float),np.exp(-((x-a-t*(p-a))**2+(y-b-t*(q-b))**2)/w**2)*k)
    return c
def rim(c,m,x,y,w=3.,st=8,dash=True):
    c=mix(c,LO*1.02,np.exp(-((m+2)/w)**2)*.75); k=.5+.5*np.sign(np.sin((x+y)*.75)) if dash else 1
    return mix(c,np.array([58,32,24.]),np.exp(-((m+st)/1.0)**2)*k*.75)
def apron(P):
    x,y,z=P.T; c=leather(x,y,z); m=B.AP(x,y); c=rim(c,m,x,y)
    c=scr(c,x,y); return mix(c,LO,ss(930,985,y)*fbm(x,y,.05,60)*.8)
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
    u=(x+z*.7); w=np.sin((u+y)*.75)*np.sin((u-y)*.75); c=c*(1+.025*w)[:,None]
    a=np.abs(x); c=mix(c,np.array([62,56,52.]),np.exp(-(x/1.5)**2)*(z<0)*(y<850)*.8)
    c=mix(c,np.array([66,59,54.]),np.exp(-((z+42-.06*(y-850))/1.4)**2)*(a>B.LC(y))*.6)
    pk=np.maximum(np.abs(a-76)-37,np.abs(y-721)-4); return mix(c,np.array([60,54,50.]),np.exp(-(pk/1.3)**2)*(z<-40)*.75)
def tcuff(P):
    x,y,z=P.T; c=T((174,113,65),len(P)); n=fbm(x+z,y,.03,80); return mix(c,np.array([146,90,48.]),ss(.4,.75,n)*.55)
BC=np.array([124,66,39.])
def boots(P):
    x,y,z=P.T; f,s=B.bl(x,z); c=T(BC,len(P)); n=fbm(x+z,y,.03,90); c=mix(c,np.array([106,56,38.]),ss(.42,.75,n)*.5)
    ln=np.exp(-(B.toe(f,y,s)/1.4)**2)*(y>1165); c=mix(c,np.array([70,36,26.]),ln*.7)
    h=np.abs(((f+18)/40)**2+((y-1215)/62)**2-1); return mix(c,np.array([74,38,28.]),np.exp(-(h/.035)**2)*(f<0)*(y<1212)*.6)
def bstrap(P): return T(BC*1.04,len(P))
def sole(P): 
    c=T((108,59,37),len(P)); return mix(c,np.array([80,42,30.]),ss(1244,1250,P[:,1])*.6)
