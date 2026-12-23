"""Materials (colour, relief, gloss) and things drawn on them. u,v = directions of the cloth in px, P = points in figure units."""
from engine.sdf import *
from engine.figure import Mat,Deco
MAG=np.array([250,3,201.])                       # team colour: never tint, mix or dirty it with other hues
A=lambda c:np.array(c,float)
# ---- relief
def grain(a,b,f,s): return vnoise(a*f+11,b*f+5,s)-.5
def weave(u,v,p,k): a=2*np.pi/p; return k*np.sin(u*a)*np.sin(v*a)
def ridge(n,w=.09): return np.exp(-((n-.5)/w)**2)
def leather_rel(x,y,z,k=1.):
    u=x+z*.7; a,b=warp(u,y,.05,3); cr=ridge(vnoise(a*.11+3,b*.07+9,5),.05)*ss(.45,.7,vnoise(a*.02+2,b*.02+8,6)); return k*(-.22*cr+.16*grain(u,y,.45,7)+.28*grain(u,y,.16,8))
# ---- cloth
def linen(color=(240,216,196),soil=1.,k=1.,shade=(208,178,144)):
    def col(P,g,t):
        x,y,z=P.T; c=T(color,len(P)); n=fbm(x+z*.5,y,.03,3); c=mix(c,A(shade),ss(.42,.8,n)*.38*min(soil,1)); sl=.5*vnoise(g*.09+5,t*.9+3,33)+.5*vnoise(g*.9+5,t*.09+3,34); c=c*(1+.10*(sl-.5))[:,None]
        return mix(c,A((190,154,118)),ss(.62,.85,fbm(x-z,y,.018,36))*.22*soil)
    return Mat(col,lambda P,g,t:k*(weave(g,t,3.6,.10)+.3*grain(g*.25,t*1.6,.5,31)+.25*grain(g*1.6,t*.25,.5,32)),(.9,.06),0,.12,.7,(.60,.42,.34),.5)
def twill(color=(112,102,91),dark=(88,80,72),rib=7.4,k=1.):
    """trousers, coarse cloth with a diagonal weave"""
    def col(P,g,t):
        x,y,z=P.T; c=T(color,len(P)); c=mix(c,A(dark),ss(.4,.8,fbm(x+z*.6,y,.03,70))*.5); w=np.sin((g+t)*2*np.pi/rib)*np.sin((g-t)*2*np.pi/rib); return c*(1+.12*k*w)[:,None]
    return Mat(col,lambda P,g,t:k*weave(g+t,g-t,rib,.28)+.5*grain(g,t,.35,4),(.93,.04),0,.15,.8)
def cloth(color=(120,90,70),var=.12,weft=3.2,k=.12,soft=1.):
    """plain wool or cotton in one colour (dresses, scarves, capes)"""
    def col(P,g,t):
        x,y,z=P.T; c=T(color,len(P)); n=fbm(x+z*.6,y,.02,73); m=vnoise(g*.5+9,t*.5+3,74); return c*(1+var*(n-.5)*1.4+var*.5*(m-.5))[:,None]
    return Mat(col,lambda P,g,t:weave(g,t,weft,k)+.5*grain(P[:,0]+P[:,2],P[:,1]*2,.2,3)*soft,(.86,.06),0,.06,.5)
def team(kind='cloth',color=MAG):
    """team coloured cloth: magenta that only gets darker or lighter, never another hue"""
    m=cloth(color,.05); 
    return m.but(rough=(.82,.06),wear=0.,cav=.4,tint=(.6,.0,.6),st=.35)
def suede(color=(174,113,65),dark=(138,84,46)):
    def col(P,g,t): x,y,z=P.T; c=T(color,len(P)); c=mix(c,A(dark),ss(.4,.72,fbm(x+z,y,.03,80))*.6); return c*(1+.12*(fbm(x-z,y,.15,82)-.5))[:,None]
    return Mat(col,lambda P,g,t:.7*grain(P[:,0]+P[:,2],P[:,1],.3,5)+.8*grain(P[:,0]-P[:,2],P[:,1],.12,6),(.85,.08),0,.45,.7)
# ---- leather, metal, wood
LE,LD,LO=(108,60,39),(66,38,28),(150,80,44)
def leather(base=LE,dark=LD,light=LO,s=0,k=1.2,rough=(.56,.2),wear=.9,cav=.9,f=.012):
    def col(P,u,v):
        x,y,z=P.T; c=T(base,len(P)); n=fbm(x+z*.4,y,f,20+s); m=fbm(x-z*.3,y,f*1.7,40+s); q=fbm(x+z*.2,y,f*4.5,60+s); c=mix(c,A(dark),ss(.35,.8,n+.25*(q-.5))*.55); c=mix(c,A(light),ss(.52,.85,m+.35*(q-.5))*.38); return c*(1+.16*(fbm(x,y+z,f*12,80+s)-.5))[:,None]
    m=Mat(col,lambda P,u,v:leather_rel(*P.T,k),rough,0,wear,cav); m.light=A(light); return m
def bootleather(base=(142,77,49),dark=(92,48,33),k=.9,rough=(.44,.16)):
    def col(P,u,v): x,y,z=P.T; c=T(base,len(P)); q=fbm(x-z,y,.09,95); c=mix(c,A(dark),ss(.4,.7,fbm(x+z,y,.025,90)+.25*(q-.5))*.65); return c*(1+.12*(q-.5))[:,None]
    return Mat(col,lambda P,u,v:leather_rel(*P.T,k),rough,0,.25,.7)
def metal(color=(62,57,56),dark=(45,42,43),rough=(.42,.16),shine=.35,pits=1.):
    """iron/steel. For brass or gold see brass()"""
    def col(P,u,v): x,y,z=P.T; return mix(T(color,len(P)),A(dark),ss(.4,.7,fbm(x+z*.7,y,.04,5))*.6)
    return Mat(col,lambda P,u,v:pits*(.4*grain(P[:,0]+P[:,2]*.7,P[:,1],.1,41)+.15*grain(P[:,0]-P[:,2],P[:,1],.4,42)),rough,shine,.7,.6)
def steel(): return metal((168,170,176),(128,130,138),(.30,.10),.55,.3)
def brass(): return metal((206,150,58),(128,82,30),(.32,.12),.5,.5)
def wood(color=(158,92,52),dark=(112,60,34),axis=(1,0,0),k=.9,rough=(.55,.12)):
    """grain runs along axis"""
    a=N(axis); b=N(np.cross(a,[.31,.2,.93])); d=np.cross(a,b)
    def g(P,f1,f2,s): return vnoise((P@b)*f1+20,(P@d)*f1+(P@a)*f2+9,s)
    return Mat(lambda P,u,v:mix(T(color,len(P)),A(dark),ss(.45,.8,g(P,.35,.012,3))*.6),lambda P,u,v:k*(g(P,.6,.02,3)-.5),rough,0,.4,.6)
SKIN=(255,171,123)
def skinmat(color=SKIN,red=(240,140,100),k=.8,blot=.4):
    return Mat(lambda P,u,v:mix(T(color,len(P)),A(red),ss(.45,.8,fbm(P[:,0],P[:,1]+P[:,2],.03,37))*blot),lambda P,u,v:.2*grain(P[:,0]+P[:,2]*.5,P[:,1],.2,2),(.50,.08),0,0,.5,(.74,.38,.29),.45)
# ---- drawn on top
def rim(m,w=3.,st=8.,dash=True,color=None,thread=(58,32,24),rel=1.,along=None):
    """light worn edge and a stitched seam st px inside the outline m(x,y,z) (negative inside)"""
    al=along or (lambda x,y,z:x+y); lo=A(LO)*1.02 if color is None else A(color)
    def col(c,P): d=m(*P.T); t=al(*P.T); c=mix(c,lo,gauss(d+2,w)*.75); k=.5+.5*np.sign(np.sin(t*.75)) if dash else 1.; return mix(c,A(thread),gauss(d+st,1.)*k*.5)
    def h(P): d=m(*P.T); t=al(*P.T); return rel*(-.9*gauss(d+st,1.5)+1.5*gauss(d+st,1.)*ss(-.25,.2,np.sin(t*.8)))
    return Deco(col,h)
def seam(d,w=1.4,color=(160,130,100),k=.6,depth=.8,where=None):
    """thin sewn line where d(x,y,z)=0"""
    q=lambda P:gauss(d(*P.T),w)*(where(*P.T) if where else 1.); return Deco(lambda c,P:mix(c,A(color),q(P)*k),lambda P:-depth*q(P))
def tint(m,color,k=1.): return Deco(lambda c,P:mix(c,A(color),np.clip(m(*P.T),0,1)*k))
def scratches(L,color=(168,104,70),w=1.,k=.7,front=True):
    def col(c,P):
        x,y,z=P.T
        for a,b,p,q in L: l=(p-a)**2+(q-b)**2; t=np.clip(((x-a)*(p-a)+(y-b)*(q-b))/l,0,1); c=mix(c,A(color),np.exp(-((x-a-t*(p-a))**2+(y-b-t*(q-b))**2)/w**2)*k*((z>0) if front else 1.))
        return c
    return Deco(col)
def dots(L,r,color,front=True):
    def col(c,P):
        x,y,z=P.T
        for a,b in L: c=mix(c,A(color),(1-ss(r-.5,r+1,np.hypot(x-a,y-b)))*((z>0) if front else 1.))
        return c
    return Deco(col)
