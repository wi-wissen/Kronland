import numpy as np
from sdf import *
import head as H
S=np.array([255,171,123.]);MAG=np.array([222,3,184.]); T=lambda c,n:np.tile(np.array(c,float),(n,1))
def skin0(P):
    x,y,z=P.T; X,Y,Z=np.abs(x)-H.EYE[0],H.EYE[1]-y,z-H.EYE[2]; el=np.arctan2(Y,Z)-.10*(X/30)**2; c=T((246,158,114),len(P)); c=mix(c,np.array([232,128,92.]),ss(.95,.45,el)*.5); return mix(c,np.array([70,32,24.]),ss(H.LID0+.10,H.LID0+.03,el))
def skin(P):
    x,y,z=P.T;a=np.abs(x); c=T(S,len(P)); c=mix(c,np.array([255,194,142.]),ss(215,190,y)*ss(60,110,z)*.4)
    c=mix(c,np.array([244,98,68.]),np.exp(-(((a-70)/25)**2+((y-291)/21)**2)**.9)*(z>0)*.75)
    c=mix(c,np.array([244,96,66.]),np.exp(-((a/40)**2+((y-292)/27)**2)**1.5)*ss(108,128,z)*.85); c=mix(c,np.array([255,150,112.]),np.exp(-(((x-6)/12)**2+((y-279)/8)**2))*(z>150)*.5)
    c=mix(c,np.array([130,44,32.]),np.exp(-((a-17)/7)**2-((y-311)/4)**2)*(z>105)*.7)
    st=ss(318,345,y+.10*z)*ss(410,400,y)*ss(-60,-30,z)*(1-.6*np.exp(-(a/30)**2-((y-350)/14)**2)); c=mix(c,np.array([206,146,112.]),st*(.42+.2*(vnoise(x*.8+z*.5,y*.8,3)-.5)))     # stubble
    c=mix(c,np.array([232,128,88.]),np.exp(-(((a-46)/32)**2+((y-240)/18)**2)**2)*(z>40)*.45)
    o=H.OPEN(a,y); up=ss(1.2,-3,y-(250+(a-42)*.05)); rr=np.sqrt((a-H.EYE[0])**2+(y-H.EYE[1])**2+(z-H.EYE[2])**2)-H.ER
    c=mix(c,np.array([44,18,14.]),(1-ss(2.1,3.3,o))*(z>50)*up*(1-ss(4,6.5,rr))); c=mix(c,np.array([218,108,82.]),(1-ss(1,3.5,o))*(z>50)*(1-up)*.7)
    c=mix(c,np.array([226,118,84.]),np.exp(-((y-270)/1.6)**2)*ss(28,18,np.abs(a-44))*(z>40)*.5)
    ml=339-5*(a/40)**2; c=mix(c,np.array([232,112,88.]),np.exp(-(a/24)**4-((y-348)/7)**2)*(z>90)*.75); c=mix(c,np.array([120,40,32.]),np.exp(-((y-ml)/1.5)**2)*(1-ss(30,38,a))*(z>90)*.9); return mix(c,np.array([58,16,15.]),(1-ss(1.2,3.,H.mouth(a,y,z)))*(z>70)*ss(-6.,-14,H.skin_raw0(x,y,z)))
def lids(P): c=skin0(P); return c
def neck(P):
    x,y,z=P.T; c=T((246,150,106),len(P)); c=mix(c,np.array([222,112,78.]),ss(420,385,y)*.6); hx=np.abs(x+1.5)/12.; hy=(y-480)/9.; c=mix(c,np.array([226,84,84.]),ss(1.15,.85,np.hypot(hx,(hy+.35*np.sqrt(hx)*1.6-.3)*1.05))*(z>30)*.7)        # little heart on the chest
    return c
def ear(P):
    x,y,z=P.T; b,pv,n=H.earloc(x,y,z); c=T((244,136,98),len(P)); f=ss(-20,-5,n); c=mix(c,np.array([226,106,76.]),(1-ss(-20,8,H.EB(b,pv)))*f*.8); return mix(c,np.array([176,66,48.]),(1-ss(-22,6,H.EC(b,pv)))*f*.75)
def eye(P):
    x,y,z=P.T; ix=np.where(x<0,-42.5,43.5); r=np.hypot(x-ix,y-249); f=z>95; c=T((255,249,242),len(P)); c=mix(c,np.array([205,160,145.]),(1-ss(236,243,y))*.4)
    col=mix(T((206,92,22),len(P)),np.array([120,44,18.]),ss(-3,-11,y-249)*.75); col=mix(col,np.array([90,34,18.]),ss(11,13.6,r)); col=mix(col,np.array([236,132,40.]),np.exp(-((r-8)/2)**2)*ss(0,6,y-249)*.6)
    c=mix(c,col,(1-ss(13.4,14.2,r))*f); c=mix(c,np.array([16,8,8.]),(1-ss(6.6,7.4,r))*f); return mix(c,np.array([255,255,255.]),(1-ss(2.6,3.4,np.hypot(x-ix-3.6,y-244.5)))*f)
HB=np.array([166,131,107.]);HD=np.array([86,62,50.]);HI=np.array([222,194,170.])
def tone(n,big,f,xf,lift=0.):
    c=T(HB,n); c=mix(c,HD,ss(.55,.28,big)*.62); c=mix(c,HI,np.clip(ss(.45,.8,f)*.55+lift,0,1)); return mix(c,HD,ss(.55,.85,xf)*.28)
def lk(L,P):
    psi,T_,i,r,g=L(*P.T,full=True); q=np.cos(psi)+np.sin(psi)*.6; f=vnoise(np.cos(psi)*7+i*5+30,np.sin(psi)*7+T_*2+30,33); x=vnoise(np.cos(psi)*17+i*5+60,np.sin(psi)*17+T_*2+60,34); return g,f,x,T_
def hair(P):
    x,y,z=P.T; psi,t,i,r_,g=H.HL(x,y,z,full=True); f=vnoise(np.cos(psi)*4+i*5+30,np.sin(psi)*4+t*1.6+30,33); w=vnoise(np.cos(psi)*9+i*5+60,np.sin(psi)*9+t*1.6+60,34)
    k=lambda g,f,w,l:mix(mix(mix(T(HB,len(P)),HD,ss(.58,.28,g)*.72),HI,np.clip(ss(.45,.85,f)*.42+l,0,1)),HD,ss(.6,.9,w)*.16)
    c=k(g,f,w,.30*np.exp(-((t-.55)/.24)**2)*ss(290,345,y)+.10*np.exp(-((t-.4)/.2)**2)); u=ss(2,8,H.HL(x,y,z)); n=vnoise(np.arctan2(x,z)*14+40,y*.012,35); c=mix(c,k(n,n,0*n,0.)*.86,u); return mix(c,HD,ss(262,222,y)*.22)
def beard(P):
    x,y,z=P.T; g,f,xf,t=lk(H.ML,P); m=tone(len(P),g,f,xf)*.97; u=H.goats(x,y,z); k=lambda a,s:vnoise(u*a+20,y*.014+3,s); c=tone(len(P),k(3.4,41),k(12,43),k(26,44),.38); c=mix(c,HB,ss(372,356,y)*.5)
    return mix(c,m,(H.moust(x,y,z)<H.goat(x,y,z))*1.)
def brow(P):
    x,y,z=P.T; q=np.abs(x)*.55+y; w=(np.abs(x)-y*.3)*.03; return tone(len(P),vnoise(q*.17,w,5),vnoise(q*.4,w,6)*.92,vnoise(q*.9,w,7)*.9)*.84
def felt(P,s): x,y,z=P.T; return T(MAG,len(P))*(1-.07*(vnoise(x*.05+z*.03,y*.05,s)-.5)-.05*(vnoise(x*.5+z*.3,y*.5,s+1)-.5))[:,None]
def brim(P): X,f,h=H.hf(*P.T); r,_=H.brims(X,f); return mix(felt(P,3),MAG*.72,np.exp(-(((r-1)*196+15)/1.5)**2)*.6)
def crown(P): return felt(P,6)
def band(P): X,f,h=H.hf(*P.T); c=T((122,70,34),len(P)); g=vnoise(np.arctan2(X,f)*14+20,h*.12,3); return mix(c,np.array([82,44,24.]),ss(.4,.75,g)*.6)
def feather(P):
    s,l,n=H.floc(*P.T); b=s-np.abs(l)*1.05; c=T((242,214,168),len(P)); f=vnoise(b*.13+30,np.abs(l)*.012+np.sign(l),51); x=vnoise(b*.5+30,np.abs(l)*.02+np.sign(l),52); c=mix(c,np.array([196,150,96.]),ss(.45,.85,f)*.38+ss(.5,.9,x)*.1); c=mix(c,np.array([205,158,104.]),ss(.35,-.05,s/H.FL)*.35)
    return mix(c,np.array([170,122,76.]),np.exp(-((np.abs(l)-5)/1.6)**2)*.5)
def teeth(P): x,y,z=P.T; c=T((250,238,216),len(P)); return mix(c,np.array([150,96,74.]),np.exp(-((np.abs((x+4.2)%8.4-4.2))/.7)**2)*.45+ss(336,328,y)*.6)
