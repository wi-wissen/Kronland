"""Painted materials. A material is col(ctx)->0..255 and rel(ctx,L)->relief height in model units.
ctx: L local position (x along the part), P,N world, e distance to the nearest sharp edge, seed, tone, info."""
import numpy as np, numba as nb
A=lambda *c:np.array(c,float)
@nb.njit(cache=True,fastmath=True)
def _vn(p,s):
    o=np.empty(len(p),np.float32)
    for i in range(len(p)):
        x,y,z=p[i,0],p[i,1],p[i,2]; X=np.floor(x);Y=np.floor(y);Z=np.floor(z); fx=x-X;fy=y-Y;fz=z-Z; fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);fz=fz*fz*(3-2*fz); r=0.
        for a in(0,1):
            for b in(0,1):
                for c in(0,1):
                    h=(np.int64(X)+a)*374761393+(np.int64(Y)+b)*668265263+(np.int64(Z)+c)*2147483647+np.int64(s)*1274126177; h=(h^(h>>13))*1274126177; h=h^(h>>16); v=(h&0xffffff)/16777215.
                    r+=v*(fx if a else 1-fx)*(fy if b else 1-fy)*(fz if c else 1-fz)
        o[i]=r
    return o
def vn(P,f,s=0): return _vn(np.ascontiguousarray(P*np.asarray(f,float)+s*3.7,np.float64),int(s))
def fbm(P,f,s=0,o=3): f=np.asarray(f,float); return sum(vn(P,f*2.03**i,s+i*17)*.5**i for i in range(o))/sum(.5**i for i in range(o))
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t): return a+(b-a)*np.asarray(t)[...,None]
class Mat:
    """wear = light painted edges (colour light, width in units), dirt = darkening in corners, bright = colour strength of the corner shade"""
    def __init__(s,col,rel=None,light=None,wear=.7,w=.006,cav=(.55,.42,.34),st=1.,flatao=False): s.col,s.rel,s.light,s.wear,s.w,s.cav,s.st=col,rel,light,wear,w,A(*cav),st; s.flatao=flatao
def wood(base=(130,76,33),dark=(84,46,18),light=(206,134,70),f=1.,k=1.,wear=.75):
    def g(L,s): q=L+np.stack([np.zeros(len(L)),.014*(vn(L,(7*f,9,9),s+5)-.5),.014*(vn(L,(7*f,9,9),s+6)-.5)],1); return q
    def col(c):
        q=g(c.L,c.seed); a=vn(q,(3*f,70,70),c.seed+1); b=fbm(q,(2.2*f,26,26),c.seed+2); m=vn(c.L,(9,12,12),c.seed+3)
        o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.42,.8,b)*.75); o=mix(o,A(*light),ss(.56,.84,a)*.34+ss(.55,.85,m)*.24); return mix(o,A(*dark)*.8,ss(.70,.80,vn(q,(2*f,44,44),c.seed+4))*.6)
    def rel(c,L): q=g(L,c.seed); return k*(.0022*(vn(q,(3*f,70,70),c.seed+1)-.5)*-1+.0045*(fbm(q,(2.2*f,26,26),c.seed+2)-.5)*-1)
    return Mat(col,rel,A(*light),wear,.0075)
def tile(tones=((174,58,33),(162,47,27),(188,76,44),(144,42,27),(168,55,31)),light=(216,112,66),dark=(104,26,18)):
    """clay tile: footprint in L[1] (across) and L[2] (up the slope)"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*tones[int(r.integers(len(tones)))])*(1+.08*(r.random()-.5)); q=c.L; o=np.tile(b,(len(q),1)); s=vn(q,(8,60,7),c.seed+1); m=fbm(q,(9,14,11),c.seed+2)
        o=mix(o,A(*dark),ss(.5,.85,m)*.45); o=mix(o,A(*light),ss(.55,.9,s)*.22); v=ss(0,1,(q[:,2]-c.info['v0'])/max(c.info['v1']-c.info['v0'],1e-6)); o=mix(o,A(*light),(1-v)**2*.22); o=mix(o,A(*dark),ss(.45,1.,v)*.42); g=fbm(c.P,(5.5,5.5,5.5),91); return mix(o*(1+.10*(g-.5))[:,None],A(128,44,24),ss(.54,.78,g)*.34)
    return Mat(col,lambda c,L:.004*(fbm(L,(9,26,12),c.seed+2)-.5)+.0022*(vn(L,(8,60,7),c.seed+1)-.5),A(*light),.8,.0085,(.56,.34,.30))
def stone(base=((148,130,110),(134,118,101),(163,143,118),(140,124,110)),light=(212,192,162),dark=(88,74,62)):
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*base[int(r.integers(len(base)))])*(1+.12*(r.random()-.5)); q=c.P; m=fbm(q,13,c.seed+2); s=vn(q,48,c.seed+3); o=np.tile(b,(len(q),1)); o=mix(o,A(*dark),ss(.48,.82,m)*.5); o=mix(o,A(*light),ss(.55,.85,vn(q,16,c.seed+4))*.3); return o*(1+.14*(s-.5))[:,None]
    return Mat(col,lambda c,L:.007*(fbm(L,26,c.seed+2)-.5)+.002*(vn(L,70,c.seed+3)-.5),A(*light),.8,.008,(.58,.50,.44))
def mortar(base=(92,78,64)): return Mat(lambda c:A(*base)*(1+.3*(fbm(c.P,30,c.seed)-.5))[:,None],lambda c,L:.004*(fbm(L,40,c.seed)-.5),None,0.,.01,(.5,.42,.36))
def plaster(base=(240,217,176),stain=(202,162,106),light=(250,234,200)):
    def col(c):
        q=c.P; m=fbm(q,(6,7,6),c.seed+1); s=fbm(q,(17,12,17),c.seed+2); o=np.tile(A(*base),(len(q),1)); o=mix(o,A(*light),ss(.5,.8,vn(q,9,c.seed+4))*.6); o=mix(o,A(*stain),ss(.52,.74,m)*.45); o=mix(o,A(*stain)*.86,ss(.66,.72,s)*.5); return o
    return Mat(col,lambda c,L:.005*(fbm(L,14,c.seed+1)-.5)+.003*ss(.66,.72,fbm(c.P,(17,12,17),c.seed+2))*-1,A(*light),0.,.006,(.60,.44,.28),1.15)
def iron(base=(74,72,76),light=(138,134,136)): return Mat(lambda c:mix(A(*base)*(1+.35*(fbm(c.P,30,c.seed)-.5))[:,None],A(96,62,44),ss(.6,.85,fbm(c.P,22,c.seed+5))*.5),lambda c,L:.003*(fbm(L,50,c.seed)-.5),A(*light),.8,.006,(.45,.42,.42))
def glass(lit=(255,214,100),dim=(206,120,38)):
    """warm window light, brightest in the lower middle"""
    def col(c): q=c.L; r=np.hypot((q[:,1]-c.info['cy'])/max(c.info['w'],1e-6)*1.35,((q[:,2]-c.info['cz'])/max(c.info['h'],1e-6)+.14)*1.25); return mix(np.tile(A(*lit),(len(q),1)),A(*dim),ss(.12,.8,r+.25*(vn(q,40,c.seed)-.5)))
    return Mat(col,None,None,0.,.01,(.80,.60,.38),.45)
def flat(c0,var=.12,cav=(.4,.3,.25)): return Mat(lambda c:A(*c0)*(1+var*2*(fbm(c.P,16,c.seed)-.5))[:,None],None,None,0.,.01,cav)
def sack(base=(214,188,142),dark=(150,112,70),light=(240,222,184)):
    def col(c): q=c.P; o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.8,fbm(q,(11,8,11),c.seed))*.5); return o*(1+.09*np.sin(q[:,1]*420)*np.sin((q[:,0]+q[:,2])*420))[:,None]
    return Mat(col,lambda c,L:.007*(fbm(L,(12,22,22),c.seed+1)-.5),A(*light),.5,.008)
def cloth(base=(226,204,160),dark=(176,138,88)):
    def col(c): q=c.L; return mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.85,fbm(q,(9,14,14),c.seed))*.45)*(1+.08*(vn(q,(90,6,6),c.seed+2)-.5))[:,None]
    return Mat(col,lambda c,L:.005*(vn(L,(14,3,3),c.seed)-.5),A(248,234,202),.5,.006)
def hay(base=(212,164,66),dark=(140,92,28),light=(248,216,122)):
    def col(c): q=c.L; a=vn(q,(9,90,90),c.seed); b=vn(q,(14,60,60),c.seed+3); o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.5,.8,a)*.7); return mix(o,A(*light),ss(.55,.85,b)*.6)
    return Mat(col,lambda c,L:.007*(vn(L,(9,90,90),c.seed)-.5)*-1,A(*light),.6,.009)
def leaf(base=(92,140,34),dark=(44,82,18),light=(150,196,66)):
    def col(c): q=c.P; return mix(mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.7,vn(q,45,c.seed))),A(*light),ss(.6,.85,vn(q,60,c.seed+3)))
    return Mat(col,lambda c,L:.006*(vn(L,60,c.seed)-.5),A(*light),.6,.006,(.35,.42,.2))
def team():
    """flag: pure magenta, only brighter or darker"""
    return Mat(lambda c:A(238,0,238)*(.93+.14*vn(c.P,(20,9,20),c.seed)-.10*ss(.55,.8,vn(c.L,(26,4,4),c.seed+2)))[:,None],None,None,0.,.01,(.72,0,.72),0.)

def log(bark=(128,80,46),dark=(80,45,22),light=(172,118,72),sawn=(206,154,88),ring=(158,104,50),pale=(230,184,118)):
    """round timber: bark along the side, year rings on the sawn ends (info ax = axis) and on a flat cut (info cut = its normal)"""
    def split(c): e=np.abs(c.N@c.info['ax']); k=ss(.55,.8,e); f=ss(.8,.95,c.N@c.info['cut']) if 'cut' in c.info else 0*k; return k,f
    def col(c):
        q=c.L; k,f=split(c); a=vn(q,(5,55,55),c.seed+1); b=fbm(q,(4,24,24),c.seed+2); m=vn(q,(11,14,14),c.seed+3)
        o=mix(np.tile(A(*bark),(len(q),1)),A(*dark),ss(.5,.75,a)*.75); o=mix(o,A(*light),ss(.55,.85,b)*.45); o=mix(o,A(*light)*1.12,ss(.74,.84,m)*.35)
        r=np.hypot(q[:,1],q[:,2])/max(c.info['w'],1e-6)*2; w=r+.07*(vn(q,(1,30,30),c.seed+5)-.5); t=np.tile(A(*sawn),(len(q),1)); t=mix(t,A(*pale),ss(.5,.85,vn(q,(1,26,26),c.seed+6))*.5); t=mix(t,A(*ring),ss(.1,.8,np.sin(w*22))*.55*ss(.05,.2,r)); t=mix(t,A(*ring),ss(.84,.97,r)*.8)
        ang=np.arctan2(q[:,2],q[:,1]); t=mix(t,A(*dark),ss(.93,1.,np.cos(ang-c.seed%7))*ss(.1,.4,r)*ss(.95,.6,r)*.45); o=mix(o,t,k)
        z=np.tile(A(*sawn)*1.04,(len(q),1)); z=mix(z,A(*ring),ss(.5,.8,vn(q,(4,70,70),c.seed+7))*.5); return mix(o,z,f*(1-k))
    return Mat(col,lambda c,L:.010*(vn(L,(5,55,55),c.seed+1)-.5)*-1*(1-split(c)[0]*.85),A(*light)*1.15,.45,.007,(.52,.38,.28),.9)
def steel(base=(118,118,124),light=(186,186,192),dark=(84,80,84)):
    """ground sheet metal with rings, a bright rim and a little rust; L[1],L[2] measured from the middle"""
    def col(c): q=c.L; r=np.hypot(q[:,1],q[:,2]); o=mix(np.tile(A(*base),(len(q),1)),A(*light),ss(.3,.9,vn(np.c_[r,r*0,r*0],(110,1,1),c.seed))*.35); o=mix(o,A(*light),ss(.55,.8,vn(c.P,9,c.seed+4))*.45); return mix(o,A(122,76,50),ss(.6,.8,fbm(c.P,16,c.seed+2))*.5)
    return Mat(col,None,A(*light),.9,.006,(.5,.46,.44),.8)
def dust(base=(222,180,112),dark=(178,128,66),light=(244,212,150)):
    """sawdust and chips"""
    def col(c): q=c.P; return mix(mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.5,.8,fbm(q,(16,16,16),c.seed))*.55),A(*light),ss(.6,.8,vn(q,75,c.seed+3))*.7)
    return Mat(col,lambda c,L:.006*(vn(L,75,c.seed+3)-.5),None,0.,.01,(.72,.56,.40),.8)
def worn(m,c=(196,164,120),k=.45,f=(7,9,7),lo=.6):
    """the same material with bleached, rubbed patches painted over it"""
    g=m.col; n=Mat(lambda x:mix(g(x),A(*c)*(.8+.4*vn(x.L,(4,60,60),x.seed+8))[:,None],ss(lo,lo+.18,fbm(x.P,f,77))*k),m.rel,m.light,m.wear,m.w); n.cav,n.st=m.cav,m.st; return n
