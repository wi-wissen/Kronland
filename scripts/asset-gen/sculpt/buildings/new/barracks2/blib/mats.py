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
        o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.42,.8,b)*.75); o=mix(o,A(*light),ss(.58,.9,a)*.22+ss(.55,.85,m)*.20); return mix(o,A(*dark)*.75,ss(.74,.84,a)*.5)
    def rel(c,L): q=g(L,c.seed); return k*(.0022*(vn(q,(3*f,70,70),c.seed+1)-.5)*-1+.0045*(fbm(q,(2.2*f,26,26),c.seed+2)-.5)*-1)
    return Mat(col,rel,A(*light),wear,.0075)
def tile(tones=((172,62,33),(158,52,28),(182,76,40),(140,45,27),(166,57,31),(174,66,42)),light=(210,108,60),dark=(112,34,21)):
    """clay tile: footprint in L[1] (across) and L[2] (up the slope)"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*tones[int(r.integers(len(tones)))])*(1+.08*(r.random()-.5)); q=c.L; o=np.tile(b,(len(q),1)); s=vn(q,(8,60,7),c.seed+1); m=fbm(q,(9,14,11),c.seed+2)
        o=mix(o,A(*dark),ss(.5,.85,m)*.45); o=mix(o,A(*light),ss(.55,.9,s)*.22); v=ss(0,1,(q[:,2]-c.info['v0'])/max(c.info['v1']-c.info['v0'],1e-6)); o=mix(o,A(*light),(1-v)**2*.22); o=mix(o,A(*dark),ss(.45,1.,v)*.42); g=fbm(c.P,(5.5,5.5,5.5),91); return mix(o*(1+.10*(g-.5))[:,None],A(128,44,24),ss(.54,.78,g)*.34)
    return Mat(col,lambda c,L:.004*(fbm(L,(9,26,12),c.seed+2)-.5)+.0022*(vn(L,(8,60,7),c.seed+1)-.5),A(*light),.8,.0095,(.74,.52,.43))
def stone(base=((150,134,118),(136,121,108),(162,144,122),(141,127,116)),light=(206,190,166),dark=(88,75,66)):
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*base[int(r.integers(len(base)))])*(1+.26*(r.random()-.5)); b=b*mix(A(1,1,1),A(1.05,.99,.90),r.random()); q=c.P; m=fbm(q,13,c.seed+2); s=vn(q,48,c.seed+3); o=np.tile(b,(len(q),1)); o=mix(o,A(*dark),ss(.48,.82,m)*.5); o=mix(o,A(*light),ss(.55,.85,vn(q,16,c.seed+4))*.3); return o*(1+.14*(s-.5))[:,None]
    return Mat(col,lambda c,L:.007*(fbm(L,26,c.seed+2)-.5)+.002*(vn(L,70,c.seed+3)-.5),A(*light),.55,.009,(.64,.56,.50))
def mortar(base=(92,78,64)): return Mat(lambda c:A(*base)*(1+.3*(fbm(c.P,30,c.seed)-.5))[:,None],lambda c,L:.004*(fbm(L,40,c.seed)-.5),None,0.,.01,(.5,.42,.36))
def plaster(base=(240,217,176),stain=(202,162,106),light=(250,234,200)):
    def col(c):
        q=c.P; m=fbm(q,(6,7,6),c.seed+1); s=fbm(q,(17,12,17),c.seed+2); o=np.tile(A(*base),(len(q),1)); o=mix(o,A(*light),ss(.5,.8,vn(q,9,c.seed+4))*.6); o=mix(o,A(*stain),ss(.52,.74,m)*.45); o=mix(o,A(*stain)*.86,ss(.66,.72,s)*.5); return o
    return Mat(col,lambda c,L:.005*(fbm(L,14,c.seed+1)-.5)+.003*ss(.66,.72,fbm(c.P,(17,12,17),c.seed+2))*-1,A(*light),0.,.006,(.60,.44,.28),1.15)
def iron(base=(92,90,95),light=(160,156,158)): return Mat(lambda c:mix(A(*base)*(1+.35*(fbm(c.P,30,c.seed)-.5))[:,None],A(96,62,44),ss(.6,.85,fbm(c.P,22,c.seed+5))*.5),lambda c,L:.003*(fbm(L,50,c.seed)-.5),A(*light),.8,.006,(.45,.42,.42))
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
def hay(base=(196,146,78),dark=(130,84,38),light=(230,188,118)):
    def col(c): q=c.L; a=vn(q,(9,90,90),c.seed); b=vn(q,(14,60,60),c.seed+3); o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.5,.8,a)*.7); return mix(o,A(*light),ss(.55,.85,b)*.6)
    return Mat(col,lambda c,L:.007*(vn(L,(9,90,90),c.seed)-.5)*-1,A(*light),.6,.009)
def leaf(base=(92,140,34),dark=(44,82,18),light=(150,196,66)):
    def col(c): q=c.P; return mix(mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.7,vn(q,45,c.seed))),A(*light),ss(.6,.85,vn(q,60,c.seed+3)))
    return Mat(col,lambda c,L:.006*(vn(L,60,c.seed)-.5),A(*light),.6,.006,(.35,.42,.2))
def team():
    """flag: pure magenta, only brighter or darker"""
    return Mat(lambda c:A(238,0,238)*(.93+.14*vn(c.P,(20,9,20),c.seed)-.10*ss(.55,.8,vn(c.L,(26,4,4),c.seed+2)))[:,None],None,None,0.,.01,(.72,0,.72),.45)

def sand(base=(214,166,104),dark=(158,108,58),light=(236,196,138),path=()):
    """trodden sand; path = polylines [(x,z)...] where the ground is worn lighter"""
    def col(c):
        q=c.P*[1,0,1]; o=np.tile(A(*base),(len(q),1)); m=fbm(q,(3.2,1,3.2),c.seed+1); n=fbm(q,(11,1,11),31); o=mix(o,A(*dark),ss(.46,.80,m)*.55+ss(.58,.8,n)*.35); o=mix(o,A(*light),ss(.52,.8,fbm(q,(5,1,5),77))*.55)
        for l in path:
            d=np.full(len(q),9.)
            for a,b in zip(l[:-1],l[1:]): a,b=np.array(a),np.array(b); p=q[:,[0,2]]-a; t=np.clip(p@(b-a)/((b-a)@(b-a)),0,1); d=np.minimum(d,np.linalg.norm(p-t[:,None]*(b-a),axis=1))
            o=mix(o,A(*light),ss(.17,.02,d+.10*(n-.5))*.5)
        s=vn(q,(85,1,85),c.seed+5); return mix(o*(1+.10*(s-.5))[:,None],A(*dark)*.85,ss(.86,.95,vn(q,(38,1,38),c.seed+6))*.55)
    return Mat(col,lambda c,L:.010*(fbm(L,9,c.seed)-.5)+.0035*(vn(L,60,c.seed+3)-.5),None,0.,.01,(.60,.44,.30),.9)
