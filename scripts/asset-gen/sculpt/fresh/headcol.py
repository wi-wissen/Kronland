import numpy as np
from sdf import *
import head as H
S=np.array([255,171,123.]);RED=np.array([232,96,66.]);DK=np.array([70,34,28.])
def skin(P):
    x,v,z=P.T;a=np.abs(x)
    c=np.tile(S,(len(P),1))
    c=mix(c,np.array([255,196,146.]),(1-ss(380,520,v))*ss(200,400,z)*.6)
    ch=np.exp(-(((a-225)/85)**2+((v-735)/75)**2)**.9)*(z>0); c=mix(c,np.array([234,100,70.]),ch*.72)
    n=np.exp(-((a/150)**2+((v-745)/88)**2)**1.3)*ss(330,440,z); c=mix(c,np.array([238,92,60.]),n*.9)
    c=mix(c,np.array([120,40,30.]),np.exp(-((a-66)/26)**2-((v-800)/14)**2)*ss(380,410,z)*.7)
    e=np.exp(-(((a-150)/115)**2+((v-560)/75)**2)**2)*(z>150); c=mix(c,np.array([226,132,92.]),e*.45)
    o=H.OPEN(a,v); f=(z>200)
    up=ss(5,-12,v-(597+ (a-147)*.05))
    rr=np.sqrt((a-H.EYE[0])**2+(v-H.EYE[1])**2+(z-H.EYE[2])**2)-H.ER; ln=(1-ss(9,14,o))*f*up*(1-ss(16,26,rr)); c=mix(c,np.array([42,22,20.]),ln)
    lo=(1-ss(4,14,o))*f*(1-up); c=mix(c,np.array([214,112,86.]),lo*.7)
    ml=892-30*(a/180)**2
    lp=np.exp(-((v-ml-10)/15)**2)*(1-ss(130,180,a))*(z>200); c=mix(c,np.array([200,88,64.]),lp*.55)
    mo=np.exp(-((v-ml)/5.5)**2)*(1-ss(150,185,a))*(z>200); c=mix(c,np.array([110,42,34.]),mo*.9)
    ne=ss(20,120,v-1000)*.3; c=mix(c,np.array([232,130,88.]),ne)
    return c
def ear(P):
    x,v,z=P.T; c=np.tile(np.array([240,134,94.]),(len(P),1)); a=np.abs(x)
    px,pv,pz=a-392,v-733,z+128; b=pz*np.cos(H.EA)-px*np.sin(H.EA); n=pz*np.sin(H.EA)+px*np.cos(H.EA)
    e=H.EB(b,pv); cc=H.EC(b,pv); f=ss(-20,-5,n)
    c=mix(c,np.array([224,108,76.]),(1-ss(-20,8,e))*f*.8); return mix(c,np.array([176,70,50.]),(1-ss(-22,6,cc))*f*.7)
def eye(P):
    x,v,z=P.T;a=np.abs(x); sx=np.sign(x)
    ix=np.where(x<0,-139,145); r=np.sqrt((x-ix)**2+(v-596)**2); f=z>250
    c=np.tile(np.array([255,250,244.]),(len(P),1))
    c=mix(c,np.array([205,160,145.]),(1-ss(548,575,v))*.35)
    ir=(1-ss(43,46,r))*f; col=mix(np.tile(np.array([176,92,58.]),(len(P),1)),np.array([112,50,32.]),ss(-20,-45,v-596)*.7); col=mix(col,np.array([92,38,26.]),ss(37,43,r))
    c=mix(c,col,ir); c=mix(c,np.array([18,10,10.]),(1-ss(26,29,r))*f)
    hl=np.sqrt((x-ix-14)**2+(v-582)**2); return mix(c,np.array([255,255,255.]),(1-ss(13,16,hl))*f)
HB=np.array([70,60,58.]);HD=np.array([36,29,29.]);HL=np.array([116,101,95.])
def hairc(P,k,lift=0):
    b,f,xf=k; c=np.tile(HB,(len(P),1))
    c=mix(c,HD,(1-ss(.15,.45,b))*.4); c=mix(c,HL,ss(.45,.95,f)*.25); return mix(c,HD,ss(.55,.95,xf)*.25)
def beard(P):
    x,v,z=P.T; s,b,f,xf=H.strands(x,v,z); c=hairc(P,(b,f,xf)); c=mix(c,HD*.7,H.crease(s,v)*.6)
    c=mix(c,HL,np.exp(-(x/170)**2-((v-1000)/75)**2)*(z>0)*.28)
    return mix(c,moust(P),ss(12,-12,H.moust(x,v,z)-H.beard0(x,v,z)))
def moust(P):
    x,v,z=P.T; p,T=H.mousts(x,v,z); w=ss(19,10,T); f=lambda q:q*w+.5*(1-w); return hairc(P,(f(vnoise(p*1.9+20,T*.1,11)),f(vnoise(p*6+20,T*.1,12)),f(vnoise(p*15+20,T*.12,13))))
def brow(P):
    x,v,z=P.T;a=np.abs(x); q=a*.8+v*.35; return hairc(P,(vnoise(q*.07,v*.01,5),vnoise(q*.16,v*.01,6),vnoise(q*.35,v*.01,7)))*.86
def hair(P):
    x,v,z=P.T; t=np.arctan2(x,-z); k=ss(-150,-50,z)
    m=lambda a,b,s:vnoise(t*a+30,v*.004,s)*(1-k)+vnoise((v*.03+z*.012)*b,z*.004,s)*k
    return hairc(P,(m(14,1,4),m(50,3,5),m(110,7,6)))*.9
MAG=np.array([250,3,201.])
def cuff(P):
    x,v,z=P.T;f,h=H.capf(x,v,z); g=H.groove(H.ribp(x,f)+.5,.06); k=.5+.5*np.sin(H.ribp(x,f)*2*np.pi*7)
    c=mix(np.tile(MAG,(len(P),1)),MAG*.75,g*.55); return c*(1-.05*k)[:,None]
def dome(P):
    x,v,z=P.T; f,h=H.capf(x,v,z); k=.5+.5*np.sin(np.arctan2(x,f)*150); return MAG*(1-.05*k)[:,None]
