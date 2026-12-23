"""Fine relief (height, in the unit of the part) and roughness per part; only used for the baked maps."""
import numpy as np
from sdf import *
import head as H, body as B
def ridge(n,w=.09): return np.exp(-((n-.5)/w)**2)
def grain(a,b,f,s): return vnoise(a*f+11,b*f+5,s)-.5
def leather(x,y,z,k=1.):
    u=x+z*.7; a,b=warp(u,y,.05,3)
    cr=ridge(vnoise(a*.11+3,b*.07+9,5),.05)*ss(.45,.7,vnoise(a*.02+2,b*.02+8,6))      # fine cracks, only in places
    return k*(-.22*cr+.16*grain(u,y,.45,7)+.28*grain(u,y,.16,8))
def stitch(m,t,off=8.): return -.9*np.exp(-((m+off)/1.5)**2)+1.5*np.exp(-((m+off)/1.0)**2)*ss(-.25,.2,np.sin(t*.8))
def weave(u,v,p,k): a=2*np.pi/p; return k*np.sin(u*a)*np.sin(v*a)
def skin(x,v,z): return .8*grain(x+z*.5,v,.05,2)
def ear(x,v,z): return 0*x
def eye(x,v,z): return 0*x
def beard(x,v,z):
    s,b,f,xf=H.strands(x,v,z); q=np.sign(x)
    bd=3.4*(vnoise(s*55+90,v*.006,21)-.5)+2.2*(vnoise(s*120+90,v*.009,22)-.5)
    p,T=H.mousts(x,v,z); mo=(2.8*(vnoise(p*9+20,T*.12,23)-.5)+2.5*(vnoise(p*20+20,T*.14,24)-.5))*ss(19,12,T)
    w=ss(12,-12,H.moust(x,v,z)-H.beard0(x,v,z)); return bd*(1-w)+mo*w
def brow(x,v,z):
    q=np.abs(x)*.8+v*.35; return 4*(vnoise(q*.16,v*.012,25)-.5)+2.5*(vnoise(q*.36,v*.014,26)-.5)
def hair(x,v,z):
    t=np.arctan2(x,-z); k=ss(-150,-50,z); return 5*((vnoise(t*50+30,v*.005,27)-.5)*(1-k)+(vnoise((v*.03+z*.012)*7,z*.006,28)-.5)*k)
def knit(p,h,k,f=.33): # rows of V stitches
    c=np.abs(p-np.round(p))*2; return k*(np.cos(c*np.pi)*.6+.4*np.sin(h*f+c*3.0))
def cuff(x,v,z): f,h=H.capf(x,v,z); return knit(H.ribp(x,f)*8,h,1.3,.42)
def dome(x,v,z): f,h=H.capf(x,v,z); return knit(np.arctan2(x,f)/(2*np.pi)*140,h,1.2,.42)*ss(20,120,np.hypot(x,f))
def torso(x,y,z):
    u=np.arctan2(x,z+1e-6)*140; se=np.exp(-((y-427-(x/150)**4*12)/1.6)**2)*(z<-40)+np.exp(-(x/1.6)**2)*(z<-40)*(y>427)
    return weave(u,y,3.6,.10)+.3*grain(u*.25,y*1.6,.5,31)+.25*grain(u*1.6,y*.25,.5,32)-.8*np.clip(se,0,1)
def sleeve(x,y,z):
    t,u,w=B.armloc(x,y,z); g=np.arctan2(w,u)*72; return weave(g,t,3.6,.10)+.3*grain(g*.25,t*1.6,.5,31)+.25*grain(g*1.6,t*.25,.5,32)
def gloves(x,y,z):
    a=-np.abs(x); p=B.gplane(a,y,z); se=np.exp(-((a+312+(y-650)*.32)/1.6)**2)*(y<706)*(z>-60)
    return leather(x,y,z,.8)-.9*np.exp(-((p+14)/1.4)**2)-.9*se+stitch(p+14,a*1.3+z,8)*.5
def handle(x,y,z): s,e,v=B.hloc(x,y,z,B.HC); return .9*(vnoise(np.arctan2(v,e)*5+20,s*.02+9,3)-.5)
def hammer(x,y,z):
    s,e,v=B.hloc(x,y,z,B.HC); a,b=warp(s+e,v,.03,9); sc=ridge(vnoise(a*.02+2+.12*b,b*.012+5,35),.015); return .16*grain(s-e,v,.3,33)-.25*sc+.5*grain(s+e,v,.06,34)
def apron(x,y,z):
    m=B.AP(x,y); return leather(x,y,z,1.2)+stitch(m,x+y)
def pockets(x,y,z):
    m=np.minimum(B.PM[0](x,y),B.PM[1](x,y)); return leather(x,y,z,1.2)+stitch(m,x+y)-.9*np.exp(-((y-536)/1.4)**2)*(np.abs(x)<68)
def belt(x,y,z): return leather(x,y,z,1.3)
def straps(x,y,z): return leather(x,y,z,1.)+stitch(B.ST(-np.abs(x),y),y,7)*.7
def buttons(x,y,z): return .3*grain(x,y,.5,2)
def scarf(x,y,z): return weave(np.arctan2(x,z)*100,y,3.2,.12)+.5*grain(x+z,y*2,.2,3)
def pants(x,y,z):
    a=np.abs(x); g=np.where(y>850,np.arctan2(a-B.LC(y),z-B.LZ(y))*78,np.arctan2(x,z+1e-6)*130)
    pk=np.maximum(np.abs(a-76)-37,np.abs(y-721)-4); se=np.exp(-(pk/1.4)**2)*(z<-40)+np.exp(-(x/1.7)**2)*(z<0)*(y<850)
    return weave(g+y,g-y,7.4,.28)+.5*grain(g,y,.35,4)-1.*np.clip(se,0,1)
def tcuff(x,y,z): return .7*grain(x+z,y,.3,5)+.8*grain(x-z,y,.12,6)
def boots(x,y,z):
    f,s=B.bl(x,z); q=B.toe(f,y,s); return leather(x,y,z,.9)+stitch(q,s*1.2+y,-11)*(y>1165)*.6
def bstrap(x,y,z): return leather(x,y,z,.9)
def sole(x,y,z): f,s=B.bl(x,z); return .6*grain(f+s,y*2,.25,7)
def zero(x,y,z): return 0*x
def iron(x,y,z): return .4*grain(x+z*.7,y,.1,41)+.15*grain(x-z,y,.4,42)
def wood(x,y,z): return 1.2*(vnoise((x+z)*.05+7,y*.4,43)-.5)
def wlog(x,y,z): return 1.6*(vnoise(np.arctan2(z-B.AC[2],x-B.AC[0])*26+30,y*.02,43)-.5)*(y>910)
FUN=dict(anvil=iron,block=wlog,tongs=iron,hot=zero,crate=wood,skin=skin,neck=skin,eye=eye,ear=ear,beard=beard,brow=brow,hair=hair,cuff=cuff,dome=dome,torso=torso,sleeve=sleeve,forearm=zero,gloves=gloves,handle=handle,hammer=hammer,apron=apron,pockets=pockets,belt=belt,straps=straps,buttons=buttons,scarf=scarf,pants=pants,tcuff=tcuff,boots=boots,bstrap=bstrap,sole=sole)
# roughness base, spread, metalness, edge wear, cavity depth
MAT=dict(skin=(.50,.08,0,.0,.5),neck=(.55,.08,0,0,.4),eye=(.10,0,0,0,0),ear=(.5,.06,0,.0,.5),beard=(.50,.12,0,.5,.6),brow=(.52,.1,0,.4,.5),hair=(.48,.1,0,.4,.6),
 cuff=(.88,.05,0,0,.35),dome=(.88,.05,0,0,.35),scarf=(.8,.06,0,0,.4),torso=(.9,.06,0,.12,.7),sleeve=(.9,.06,0,.12,.7),forearm=(.5,.08,0,0,.4),
 gloves=(.46,.16,0,.35,.8),handle=(.55,.12,0,.4,.6),hammer=(.42,.16,.35,.7,.6),apron=(.56,.2,0,.9,.9),pockets=(.54,.2,0,.9,.9),belt=(.48,.18,0,.9,.9),straps=(.52,.18,0,.9,.9),buttons=(.35,.1,.5,.5,.6),
 pants=(.93,.04,0,.15,.8),tcuff=(.85,.08,0,.45,.7),boots=(.44,.16,0,.25,.7),bstrap=(.42,.16,0,.7,.9),sole=(.62,.12,0,.6,.8),
 iron=(.42,.16,.4,.7,.7),wood=(.72,.1,0,.3,.3),hot=(.6,0,0,0,0))
for a,b_ in dict(anvil='iron',tongs='iron',block='wood',crate='wood').items(): MAT[a]=MAT[b_]
def rough(n,x,y,z,k):
    b,s,_,_,_=MAT[n]; return b+s*(1.3*(vnoise((x+z*.6)*.05/k+3,y*.05/k+7,91)-.5)+.9*(vnoise((x-z*.5)*.16/k+3,y*.16/k+7,92)-.5))
