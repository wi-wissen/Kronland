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
def eye(x,v,z): return 0*x
def _st(L,k,a):
    def f(x,y,z):
        psi,T,i,r,g=L(x,y,z,full=True); c,s=np.cos(psi),np.sin(psi); w=np.minimum(1,r/9)*ss(1.,.85,T); return k*w*(1.5*(vnoise(c*a+i*5+30,s*a+T*1.6+30,33)-.5)+1.*(vnoise(c*a*2.3+i*5+60,s*a*2.3+T*1.6+60,34)-.5))
    return f
_hl,_ml=_st(H.HL,.8,4.),_st(H.ML,1.2,7.)
def hair(x,y,z): u=ss(2,8,H.HL(x,y,z)); return _hl(x,y,z)*(1-u)+u*1.5*(vnoise(np.arctan2(x,z)*26+40,y*.012,36)-.5)
def beard(x,y,z):
    u=H.goats(x,y,z); g=1.6*(vnoise(u*12+20,y*.014+3,43)-.5)+1.1*(vnoise(u*26+20,y*.014+3,44)-.5); return np.where(H.moust(x,y,z)<H.goat(x,y,z),_ml(x,y,z),g)
def brow(x,y,z): q=np.abs(x)*.55+y; w=(np.abs(x)-y*.3)*.03; return 1.5*(vnoise(q*.4,w,6)-.5)+1.1*(vnoise(q*.9,w,7)-.5)
def felt(x,y,z): return .20*grain(x+z*.6,y,.55,51)+.35*grain(x-z*.4,y+z*.2,.22,52)+.5*grain(x+z*.3,y,.05,53)
def band(x,y,z): return leather(x,y,z,1.)
def feather(x,y,z): s,l,n=H.floc(x,y,z); b=s-np.abs(l)*1.05; return .45*(.8*(vnoise(b*.5+30,np.abs(l)*.02+np.sign(l),52)-.5)+.8*(vnoise(b*.13+30,np.abs(l)*.012+np.sign(l),51)-.5)+.04*np.sin(b*1.7))*ss(4,8,np.abs(l))
def linwv(u,v,k=1.): return k*(weave(u,v,3.4,.11)+.3*grain(u*.25,v*1.6,.5,31)+.25*grain(u*1.6,v*.25,.5,32))
def ln(m,w=1.3): return np.exp(-(m/w)**2)
def shirt(x,y,z): u=np.arctan2(x,z+1e-6)*140; m=B.SCM(np.abs(x),y); return linwv(u,y)-.7*ln(m+7)*(B.shirt_s(x,y,z)>0)-.7*ln(B.vneck(x,y)-6)*(y<530)*(z>30)-.7*ln(y-866-.07*np.abs(x))
def linen(x,y,z): t,r,g=B.cuffloc(x,y,z); return linwv(g*47,t)-.7*ln(t-141)
def suede(x,y,z,k=1.): return k*(.30*grain(x+z*.7,y,.5,7)+.45*grain(x-z*.5,y,.17,8)+.8*grain(x+z*.4,y,.045,9)-.25*ridge(vnoise((x+z*.6)*.06+3,y*.05+9,5),.05)*ss(.5,.75,vnoise((x+z)*.015+2,y*.02+8,6)))
def seam(d,t,on,st=27.,L=8.):
    i=np.round(t/st); j=(vnoise(i*7.3+3,i*0+5,61)-.5); u=t-i*st-6*j-d*.25*j; gone=vnoise(i*5.1+9,i*0+2,62)>.72; return on*(-1.5*ln(d,1.7)+.5*np.exp(-((np.abs(d)-4)/3)**2)+1.5*ss(3.,1.2,np.abs(u))*ss(L+2.5,L,np.abs(d+j*4))*~gone)
def coat(x,y,z):
    from col import seams
    h=suede(x,y,z); on=B.coat_s(x,y,z)>-4; _,L=seams(x,y,z)
    for d,t,o in L: h=h+seam(d,t,o*on*1.)
    return h+stitch(B.coat_edge(x,y,z),y+x,13.)*on
def collar(x,y,z): w=ss(-46,-14,z); m=B.COL(np.abs(x),y)*w+np.maximum(y-409+.05*z,-60)*(1-w); return suede(x,y,z)+stitch(m,x+y+z,12.)
def pockets(x,y,z): u=B.pk(x,y,z); f=B.FLP(u,y); fl=(f<1)&(B.coat_s(x,y,z)>4.5); return suede(x,y,z)+stitch(np.where(fl,f,B.PKT(u,y)),u+y,11.)
def sleeve(x,y,z):
    t,u,w=B.armloc(x,y,z); L_=x>0; g=np.arctan2(w,u); dl=lambda g0:((g-g0+np.pi)%(2*np.pi)-np.pi)*64; g1,g2=(np.where(L_,-2.7,-1.95),np.where(L_,.35,2.55)); h=suede(x,y,z)+seam(dl(g1),t,1.,31)+seam(dl(g2),t+9,1.,34)
    q=np.maximum(np.abs(dl(-1.0)-.12*(t+5))-40,np.abs(t+2+.10*dl(-1.0))-44); q=np.where(L_,60,q); return h+seam(q,np.where(np.abs(dl(-1.))>np.abs(t+2)*.9,t,dl(-1.)),(q<20)*1.,15,6)+1.3*ss(1.5,-1.5,q)
def cuffs(x,y,z): t,r,g=B.cuffloc(x,y,z); return leather(x,y,z,1.4)+stitch(-(t-49),g*60,12.)
def hands(x,y,z):
    s_=np.where(x<0,.92,1.); X,Y,Z=302+(-x-302)/s_+25,740+(y-740)/s_-36,-50+(z+50)/s_-10; h=.5*grain(x+z*.5,y,.07,2)
    for yy in(806,832): h=h-.5*ln(Y-yy,1.6)*(x<0)*(X>345)
    return h
def sash(x,y,z): return linwv(x+z,y,.7)
def tails(x,y,z): return linwv(x,y,.7)-1.*((y>938)|((y>902)&(B.tails_s(x,y,z)<-1)))*(1-np.abs(np.sin(x*1.05)))
def belt(x,y,z): q=B.bq(y,z); return leather(x,y,z,1.4)+stitch(np.abs(q)-24,x+z,8.)*.7
def pouch(x,y,z): u,v,n=B.ploc(x,y,z); fl=np.maximum(np.abs(u)-49,v-14+.012*u*u); return leather(x,y,z,1.4)+stitch(fl,u+v,9.)*(n>30)
def purse(x,y,z): return leather(x,y,z,1.6)
def brass(x,y,z): return .35*grain(x+z*.7,y,.13,41)+.3*grain(x-z,y,.35,42)
def stick(x,y,z): s,q=B.stl(x,y,z); g=np.arctan2(q[...,1],q@np.array([.638,0,-.77])); return 1.6*(vnoise(np.cos(g)*4+20+.004*s,np.sin(g)*4+s*.012+40,121)-.5)+.9*(vnoise(np.cos(g)*9+20,np.sin(g)*9+s*.012+60,122)-.5)
def laces(x,y,z): return .4*np.sin((x+y)*1.6)
def pants(x,y,z): a=np.abs(x); g=np.arctan2(a-B.LC(y),z-B.LZ(y))*78; return weave(g+y,g-y,7.4,.28)+.5*grain(g,y,.35,4)-.9*np.exp(-((z+34)/1.5)**2)*(a>B.LC(y))
def tcuff(x,y,z): return .7*grain(x+z,y,.3,5)+.8*grain(x-z,y,.12,6)-.7*ln(B.tcloc(x,y,z)[2]-29)
def boots(x,y,z):
    f,s=B.bl(x,z); q=B.toe(f,y,s); return leather(x,y,z,.9)+stitch(q,s*1.2+y,-11)*(y>1165)*.6
def bstrap(x,y,z): return leather(x,y,z,.9)
def sole(x,y,z): f,s=B.bl(x,z); return .6*grain(f+s,y*2,.25,7)
def fs(f):
    def g(x,y,z): return f(np.sign(x)*(118+(np.abs(x)-118)/.86),y,2+(z-2)/.95)
    return g
def boots_(x,y,z): f,s=SBD.bl(x,z); q=SBD.toe(f,y,s); return leather(x,y,z,1.1)+stitch(q,s*1.2+y,-11)*(y>1165)*.6
def sole_(x,y,z): f,s=SBD.bl(x,z); return .6*grain(f+s,y*2,.25,7)
import smithbody as SBD
FUN=dict(skin=skin,lids=eye,teeth=eye,neck=skin,eye=eye,ear=eye,hair=hair,beard=beard,brow=brow,brim=felt,crown=felt,band=band,feather=feather,shirt=shirt,laces=laces,coat=coat,collar=collar,pockets=pockets,sleeve=sleeve,cuffs=cuffs,linen=linen,hands=hands,sash=sash,tails=tails,belt=belt,brass=brass,pouch=pouch,purse=purse,stick=stick,knob=brass,pants=pants,tcuff=tcuff,boots=fs(boots_),bstrap=fs(bstrap),sole=fs(sole_))
# roughness base, spread, metalness, edge wear, cavity depth
_su,_le=(.74,.14,0,.3,.6),(.46,.18,0,.8,.9)
MAT=dict(skin=(.48,.08,0,.0,.5),lids=(.5,.05,0,0,.2),teeth=(.3,.03,0,0,0),neck=(.55,.08,0,0,.4),eye=(.08,0,0,0,0),ear=(.5,.06,0,.0,.5),hair=(.46,.12,0,.2,.12),beard=(.46,.12,0,.3,.45),brow=(.52,.1,0,.4,.5),brim=(.86,.05,0,0,.35),crown=(.86,.05,0,0,.35),band=(.5,.16,0,.6,.8),feather=(.6,.08,0,.05,.25),
 shirt=(.9,.06,0,.1,.7),linen=(.9,.06,0,.1,.7),laces=(.6,.1,0,.3,.6),coat=_su,collar=_su,sleeve=_su,pockets=_su,cuffs=(.44,.18,0,.7,.9),hands=(.5,.08,0,0,.5),sash=(.62,.08,0,0,.4),tails=(.62,.08,0,0,.4),belt=_le,pouch=_le,purse=(.44,.18,0,.6,.9),
 brass=(.30,.14,.9,.4,.7),knob=(.28,.14,.9,.4,.7),stick=(.40,.14,0,.4,.7),pants=(.93,.04,0,.15,.8),tcuff=(.8,.1,0,.5,.7),boots=(.50,.14,0,.35,.7),bstrap=(.40,.16,0,.7,.9),sole=(.62,.12,0,.6,.8))
def rough(n,x,y,z,k):
    b,s,_,_,_=MAT[n]; return b+s*(1.3*(vnoise((x+z*.6)*.05/k+3,y*.05/k+7,91)-.5)+.9*(vnoise((x-z*.5)*.16/k+3,y*.16/k+7,92)-.5))
