"""colours of body and clothes"""
import numpy as np
from sdf import *
import body as B, smithcol as SB
from smithcol import T,fbm
from headcol import S,MAG
OC=np.array([216,136,42.]);RE=np.array([194,58,36.]);BRN=np.array([128,66,40.]);THR=np.array([96,44,24.])
def stitch(c,d,t,on,st=27.,L=8.):
    """a seam at d=0 with hand made cross stitches, on: 0..1"""
    c=mix(c,THR*.8,np.exp(-(d/1.3)**2)*on*.85); c=mix(c,THR,np.exp(-((np.abs(d)-3.2)/2.6)**2)*on*.22); i=np.round(t/st); j=(vnoise(i*7.3+3,i*0+5,61)-.5); u=t-i*st-6*j-d*.25*j; gone=vnoise(i*5.1+9,i*0+2,62)>.72
    return mix(c,np.array([92,40,20.]),ss(3.0,1.6,np.abs(u))*ss(L+2.5,L,np.abs(d+j*4))*on*~gone)
def seams(x,y,z):
    """regions (0 ochre, 1 red) and seams [(distance, along, where)] of the coat body"""
    a=np.abs(x); up=y<742; fr=z>-30; ys=562-22*ss(70,150,a); xb=90+55*np.clip((y-745)/255.,0,1.1); xl=122+22*np.clip((y-845)/155.,0,1.1)
    red=np.where(up,np.where(fr,(y<ys)|(a>143),x<0),np.where(x<0,np.where(z<-90,a<xb,(z<6)&(y>842)),(z<-12)&(a>xl)&(y>845)))
    g=np.arctan2(a,z)*200; L=[(y-ys,x,up&fr&(z>-26)),(a-143,y,up&fr&(y>ys-2)&(z>30)),(x,y,~fr&(y<815)),(y-500,x,up&~fr),(z+30,y,up&(a>100)&(x>0)),
     (a-xb,y,~up&(x<0)&(z<-60)&(z<-90+400*(a<xb+30))),(z-6,y,~up&(x<0)&(y>842)&(a>120)),(y-842,g,~up&(x<0)&(z<6)&(z>-90)),(z+90,y,~up&(x<0)&(y>842)&(a>xb+20)),(y-845,g,~up&(x>0)&(z<-12)&(a>xl)),(a-xl,y,~up&(x>0)&(y>845)&(z<-60)),(z+12,y,~up&(x>0)&(y>845)&(a>xl+20))]
    return red,L
def suede(c,x,y,z,s=0):
    n=fbm(x+z*.4,y,.012,20+s); m=fbm(x-z*.5,y,.03,40+s); k=fbm(x+z*.7,y,.2,44+s); c=c*(1-.07*ss(.42,.8,n)+.05*ss(.5,.85,m))[:,None]; c=mix(c,np.array([120,66,30.]),ss(.62,.9,fbm(x-z,y,.02,60+s))*.06); return c*(1+.16*(k-.5))[:,None]
def coat(P):
    x,y,z=P.T; red,L=seams(x,y,z); c=np.where(red[:,None],RE,OC); c=suede(c,x,y,z); s=B.coat_s(x,y,z); 
    for d,t,on in L: c=stitch(c,d,t,on*1.*(s>-4))
    e=B.coat_edge(x,y,z); c=mix(c,np.minimum(c*1.18+8,255),np.exp(-((e+2)/3.)**2)*.6); c=mix(c,THR,np.exp(-((e+13)/1.2)**2)*.55*(s>-4)); c=mix(c,np.array([96,52,28.]),ss(955,1040,y)*ss(.4,.7,fbm(x+z,y,.03,33))*.35)
    a=np.abs(x)                                                                                                         # button holes on the left
    for _,yb in B.BTN: xx=a-(B.OP(y)+22); c=mix(c,np.array([88,42,22.]),ss(13,10,np.abs(xx))*np.exp(-((y-yb-3+.12*xx)/2.4)**2)*(x>0)*(z>40)*.9)
    return np.where((s<-7)[:,None],np.array([140,44,28.])*(.85+.2*fbm(x,y,.03,9))[:,None],c)
def collar(P):
    x,y,z=P.T; c=suede(T((212,138,48),len(P)),x,y,z,5); w=ss(-46,-14,z); m=B.COL(np.abs(x),y)*w+np.maximum(y-409+.05*z,-60)*(1-w); c=mix(c,np.minimum(c*1.15+6,255),np.exp(-((m+2)/3)**2)*.6); return mix(c,THR,np.exp(-((m+12)/1.2)**2)*.6)
def pockets(P):
    x,y,z=P.T; u=B.pk(x,y,z); s=B.coat_s(x,y,z); f=B.FLP(u,y); m=B.PKT(u,y); fl=(f<1)&(s>4.5); c=np.where(fl[:,None],np.array([196,92,34.]),RE*.93); c=suede(c,x,y,z,9); k=np.where(fl,f,m); c=mix(c,np.minimum(c*1.2+8,255),np.exp(-((k+2)/3)**2)*.5); return mix(c,THR*.8,np.exp(-((k+11)/1.2)**2)*(.35+.65*(np.sin((u+y)*.62)>-.2))*.65)
def sleeve(P):
    x,y,z=P.T; t,u,w=B.armloc(x,y,z); L_=x>0; g=np.arctan2(w,u); a=np.abs(x)                                              # g: 0 outwards, +pi/2 front
    dl=lambda g0:((g-g0+np.pi)%(2*np.pi)-np.pi)*64; g1,g2=(np.where(L_,-2.7,-1.95),np.where(L_,.35,2.55)); r=np.where(L_,(dl(g1)>0)&(dl(g2)<0),~((dl(g1)>0)&(dl(g2)<0)));  r=np.where(L_,((g-g1)%(2*np.pi))<((g2-g1)%(2*np.pi)),((g-g2)%(2*np.pi))<((g1-g2)%(2*np.pi)))
    c=np.where(r[:,None],RE,OC); c=suede(c,x,y,z,13); c=stitch(c,dl(g1),t,1.,31); c=stitch(c,dl(g2),t+9,1.,34)
    q=np.maximum(np.abs(dl(-1.0)-.12*(t+5))-40,np.abs(t+2+.10*dl(-1.0))-44); q=np.where(L_,60,q); c=mix(c,suede(T((150,76,46),len(P)),x,y,z,21),ss(1,-1,q)); c=stitch(c,q,np.where(np.abs(dl(-1.))>np.abs(t+2)*.9,t,dl(-1.)),(q<20)*1.,15,6); return c
def cuffs(P):
    x,y,z=P.T; t,r,g=B.cuffloc(x,y,z); c=SB.leather(x,y,z,3)*[1.22,1.15,1.08]; c=mix(c,np.array([168,94,56.]),np.exp(-((t-49)/6)**2)*.5+np.exp(-((t-131)/3)**2)*.4); c=mix(c,THR*.7,np.exp(-((t-61)/1.1)**2)*.5); return c
def linen(P): x,y,z=P.T; return SB.cloth(x,y,z,x,y)*[1.0,.98,.92]
def shirt(P):
    x,y,z=P.T; c=SB.cloth(x,y,z,np.arctan2(x,z+1e-6)*140,y)*[1.03,1.03,.96]; s=B.shirt_s(x,y,z); m=B.SCM(np.abs(x),y); c=mix(c,np.array([186,150,112.]),np.exp(-((m+7)/1.1)**2)*(s>0)*.6); v=B.vneck(x,y); c=mix(c,np.array([190,152,116.]),np.exp(-((v-6)/1.1)**2)*(y>468)*(z>30)*.5)
    c=mix(c,np.array([190,152,116.]),np.exp(-((y-866-.07*np.abs(x))/1.2)**2)*.6); return c
def laces(P): return T((122,66,38),len(P))
def silk(P,q): x,y,z=P.T; return T(MAG,len(P))*(1-.05*(vnoise(x*.4+z*.3,y*.4,72)-.5))[:,None]
def sash(P): x,y,z=P.T; q=y-718-.11*z; f=np.sin(q*.30+x*.012+1.2*np.sin(x*.03)); return mix(silk(P,q),MAG*.74,ss(-.55,-1,-f)*.5)
def tails(P):
    x,y,z=P.T; s=B.tails_s(x,y,z); c=silk(P,0); return mix(c,MAG*.7,((y>938)&(s>-1)|(y>902)&(s<-1))*ss(.0,.9,np.cos(x*2.1))*.55)
def belt(P):
    x,y,z=P.T; c=SB.leather(x,y,z,13)*[1.12,1.08,1.05]; q=B.bq(y,z); c=mix(c,SB.LO*1.1,np.exp(-((np.abs(q)-22)/2.2)**2)*.6); c=mix(c,THR*.6,np.exp(-((np.abs(q)-16)/1.)**2)*.35)
    for xh in(-112,-72,62,88): c=mix(c,np.array([34,18,12.]),1-ss(3.5,5,np.hypot(x-xh,q-1)*(1+(z<0)*50)))
    e=x-116+.028*(q-3)**2; return mix(c,np.array([48,24,16.]),np.exp(-((e-2)/1.6)**2)*(z>40)*(x>70)*.8)
def pouch(P):
    x,y,z=P.T; u,v,n=B.ploc(x,y,z); c=SB.leather(x,y,z,23)*[1.18,1.12,1.08]; fl=np.maximum(np.abs(u)-49,v-14+.012*u*u); c=mix(c,SB.LO*1.12,np.exp(-((fl+3)/3)**2)*(n>20)*.7); c=mix(c,THR*.6,np.exp(-((fl+9)/1.1)**2)*(n>34)*.6); return mix(c,np.array([52,26,18.]),np.exp(-((fl-2)/2)**2)*(n>20)*.6)
def purse(P):
    x,y,z=P.T; u,v,n=B.qloc(x,y,z); c=SB.leather(x,y,z,29)*[1.22,1.18,1.12]; return mix(c,SB.LO*1.1,ss(.7,1.,1-np.abs(v+18+.016*n*n)/10)*.35)
def brass(P):
    x,y,z=P.T; c=T((206,150,58),len(P)); c=mix(c,np.array([128,82,30.]),ss(.45,.8,fbm(x+z,y,.09,120))*.5); return c
def knob(P): s,q=B.stl(*P.T); c=brass(P); return mix(c,np.array([150,112,50.]),(s<-300)*.6)
def stick(P):
    s,q=B.stl(*P.T); g=np.arctan2(q@np.array([0,1.,0]),q@np.array([.638,0,-.77])); c=T((132,68,38),len(P)); n=vnoise(np.cos(g)*4+20+.004*s,np.sin(g)*4+s*.012+40,121); c=mix(c,np.array([74,36,22.]),ss(.4,.75,n)*.7); return mix(c,np.array([170,98,56.]),ss(.6,.9,vnoise(np.cos(g)*7+20,np.sin(g)*7+s*.01+60,122))*.4)
def hands(P):
    x,y,z=P.T; c=T(S,len(P)); c=mix(c,np.array([244,136,98.]),ss(.4,.75,fbm(x+z*.5,y,.035,37))*.35)
    s_=np.where(x<0,.92,1.); X,Y,Z=302+(-x-302)/s_+25,740+(y-740)/s_-36,-50+(z+50)/s_-10; tip=ss(842,866,Y)*(x<0); c=mix(c,np.array([246,126,92.]),tip*.5)
    nl=np.minimum(((X-314)/7)**2*0+((Y-800)/8.5)**2+((Z-13)/8)**2+((X-289)/9)**2,99.); c=mix(c,np.array([255,200,172.]),ss(1.3,.7,nl)*(x<0)*.8); return c
def pants(P):
    x,y,z=P.T; c=T((92,72,50),len(P)); a=np.abs(x); n=fbm(x+z*.6,y,.02,70); c=mix(c,np.array([60,46,33.]),ss(.4,.8,n)*.6); g=np.arctan2(a-B.LC(y),z-B.LZ(y))*78; c=c*(1+.10*np.sin((g+y)*.849)*np.sin((g-y)*.849))[:,None]; c=mix(c,np.array([112,86,58.]),ss(.6,.9,fbm(x-z,y,.03,74))*.3)
    return mix(c,np.array([44,32,24.]),np.exp(-((z+34)/1.4)**2)*(a>B.LC(y))*.6)
def tcuff(P):
    x,y,z=P.T; u,w,t=B.tcloc(x,y,z); c=SB.tcuff(P)*[1.04,1.02,1.02]; return mix(c,np.array([112,66,38.]),np.exp(-((t-29)/1.1)**2)*.4)
def fs(f):
    def g(P): Q=P.copy(); Q[:,0]=np.sign(P[:,0])*(118+(np.abs(P[:,0])-118)/.86); Q[:,2]=2+(P[:,2]-2)/.95; return f(Q)
    return g
boots,bstrap,sole=fs(SB.boots),fs(SB.bstrap),fs(SB.sole)
