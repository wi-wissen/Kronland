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

def courses(base=((148,130,110),(134,118,101),(163,143,118),(140,124,110)),light=(212,192,162),dark=(88,74,62),joint=(70,58,50),nb=7,sub=1,j=.20,jw=.0040,rough=1.):
    """one ring of round masonry (made by lathe): blocks and joints are painted around the axis. nb = blocks per ring, sub = brick rows in the ring, j = irregularity, jw = joint width"""
    T=A(*base)
    def cell(c,L):
        r=c.info['r']; H=c.info['H']; rh=H/sub; th=np.arctan2(L[:,2],L[:,1])/2/np.pi+.5; x=np.clip(L[:,0]-c.info['h0'],0,H*.9999); row=np.floor(x/rh).astype(int); h=lambda i,k:np.modf(np.abs(np.sin((np.mod(i,nb)+1)*12.9898+(row+1)*78.233+c.seed*.7131+k*37.7))*43758.5453)[0]
        u=th*nb+.5*(row%2)+c.seed%1000/77.; i=np.floor(u).astype(int); b=lambda i:i+(h(i,0)-.5)*2*j; i=np.where(u<b(i),i-1,i); i=np.where(u>b(i+1),i+1,i); w=2*np.pi*r/nb; e=np.minimum(u-b(i),b(i+1)-u)*w; e=np.minimum(e,np.minimum(x-row*rh,(row+1)*rh-x)+(0 if sub>1 else .004)); return e,h(i,1),h(i,2)
    def col(c):
        e,a,b=cell(c,c.L); q=c.P; o=T[(a*len(T)).astype(int)%len(T)]*(1+.20*(b-.5))[:,None]; m=fbm(q,13,c.seed+2); o=mix(o,A(*dark),ss(.48,.82,m)*.5); o=mix(o,A(*light),ss(.55,.85,vn(q,16,c.seed+4))*.3); o=o*(1+.14*(vn(q,48,c.seed+3)-.5))[:,None]
        no=vn(q,38,c.seed+9); o=mix(o,A(*light),np.exp(-((e-jw*1.9)/(jw*.8))**2)*(.15+.75*ss(.3,.7,no))*.62); o=mix(o,A(*dark),ss(jw*3.4,jw*1.2,e)*.25); return mix(o,A(*joint),ss(jw*1.25,jw*.45,e)*.80)
    def rel(c,L): e,a,b=cell(c,L); return rough*(.006*(fbm(L,26,c.seed+2)-.5))+.009*ss(jw*.4,jw*2.2,e)
    return Mat(col,rel,None,0.,.008,(.58,.50,.44),.74)
def bricks(**k): return courses(**{**dict(base=((172,66,38),(154,54,32),(188,84,52),(142,48,30),(166,74,46)),light=(222,134,92),dark=(104,34,22),joint=(96,66,52),nb=9,sub=2,j=.08,jw=.0034,rough=.6),**k})
def glow(hot=(255,236,142),mid=(255,158,34),edge=(196,58,14)):
    """fire or molten metal: bright in the middle of the face; L[1],L[2] across the face, info cy,cz,w,h"""
    def col(c):
        q=c.L; r=np.hypot((q[:,1]-c.info['cy'])/max(c.info['w'],1e-6)*1.9,((q[:,2]-c.info['cz'])/max(c.info['h'],1e-6)+c.info.get('low',.18))*1.6)+.42*(fbm(q,(20,34,34),c.seed)-.5); return mix(mix(np.tile(A(*hot),(len(q),1)),A(*mid),ss(.12,.62,r)),A(*edge),ss(.62,1.15,r))
    return Mat(col,None,None,0.,.01,(.92,.66,.40),.30)
def copper(base=(180,90,46),dark=(102,44,22),light=(236,156,100),patina=(112,150,112),seams=0,green=.35):
    """beaten copper, turned parts; seams = painted folds running down a dome, green = verdigris in the damp places"""
    def fold(c,L): th=(np.arctan2(L[:,2],L[:,1])/2/np.pi)*seams; return np.abs(th-np.round(th))*2*np.pi/seams*np.hypot(L[:,1],L[:,2])
    def col(c):
        q=c.P; m=fbm(q,(9,9,9),c.seed+1); o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.46,.8,m)*.55); o=mix(o,A(*light),ss(.52,.85,vn(q,(17,11,17),c.seed+3))*.34+np.clip(c.N[:,1],0,1)**3*.22)
        if seams: e=fold(c,c.L); o=mix(o,A(*light),np.exp(-((e-.013)/.006)**2)*.55); o=mix(o,A(*dark)*.9,ss(.008,.002,e)*.7)
        return mix(o,A(*patina),ss(.60,.78,fbm(q,(13,20,13),c.seed+7))*green)
    def rel(c,L): return .005*(fbm(L,28,c.seed)-.5)+(.006*np.exp(-(fold(c,L)/.007)**2) if seams else 0)
    return Mat(col,rel,A(*light),.8,.006,(.60,.40,.32),.8)
def potion(liquid=(104,196,52),deep=(38,112,24),glas=(206,226,206),level=.55):
    """glass vessel made by lathe: coloured liquid up to 'level' (share of the profile), pale glass above, painted highlight"""
    def col(c):
        x=c.L[:,0]/max(c.info.get('H',1.),1e-6); o=mix(np.tile(A(*liquid),(len(x),1)),A(*deep),ss(.30,.0,x)*.6+ss(.5,.9,vn(c.P,26,c.seed))*.25); o=mix(o,A(*glas),ss(level-.03,level+.03,x)*.72); o=mix(o,A(250,255,235),np.exp(-((x-level)/.03)**2)*.45)
        h=c.N@(A(.42,.62,.66)/np.linalg.norm(A(.42,.62,.66))); return mix(o,A(255,255,244),ss(.90,.97,h)*.8+ss(.55,.95,h)*.16)
    return Mat(col,None,None,0.,.01,(.66,.62,.52),.55)
def brew(hot=(214,255,122),mid=(112,214,48),edge=(36,122,30)):
    """glowing brew seen from above, with bubbles"""
    def col(c): q=c.P; r=np.hypot(c.L[:,1],c.L[:,2])/max(c.info.get('r',.1),1e-6); n=vn(q,(26,1,26),c.seed); o=mix(mix(np.tile(A(*hot),(len(q),1)),A(*mid),ss(.05,.6,r+.5*(n-.5))),A(*edge),ss(.6,1.05,r)); return mix(o,A(240,255,190),ss(.74,.82,vn(q,(62,1,62),c.seed+3))*.8)
    return Mat(col,None,None,0.,.01,(.7,.9,.5),.25)
def sulfur(base=(226,178,10),dark=(176,116,4),light=(250,216,50)):
    def col(c): q=c.P; return mix(mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.48,.8,vn(q,34,c.seed))*.6),A(*light),ss(.55,.8,vn(q,46,c.seed+3))*.7)
    return Mat(col,lambda c,L:.010*(vn(L,40,c.seed)-.5),A(*light),.8,.007,(.74,.56,.30),.7)
def rubble(rh=.10,sw=.125,v0=0.,base=((138,120,104),(124,107,92),(150,131,112),(130,114,100)),light=(198,176,150),dark=(76,64,54),joint=(84,70,58),j=.24,jw=.0042):
    """coursed rubble painted on a flat wall slab (L[1] along, L[2] up): for sides that are rarely seen, joints only in colour and relief"""
    T=A(*base)
    def cell(c,L):
        u,v=L[:,1],L[:,2]-v0; v=v+.004*(vn(L,(1,9,9),c.seed+6)-.5); row=np.floor(v/rh).astype(int); h=lambda i,k:np.modf(np.abs(np.sin((i+31.)*12.9898+(row+61)*78.233+c.seed*.7131+k*37.7))*43758.5453)[0]
        x=u/sw+.5*(row%2)+h(0,9)*.6; i=np.floor(x).astype(int); b=lambda i:i+(h(i,0)-.5)*2*j; i=np.where(x<b(i),i-1,i); i=np.where(x>b(i+1),i+1,i); return np.minimum(np.minimum(x-b(i),b(i+1)-x)*sw,np.minimum(v-row*rh,(row+1)*rh-v)),h(i,1),h(i,2)
    def col(c):
        e,a,b=cell(c,c.L); q=c.P; o=T[(a*len(T)).astype(int)%len(T)]*(1+.22*(b-.5))[:,None]; o=mix(o,A(*dark),ss(.48,.82,fbm(q,13,c.seed+2))*.5); o=mix(o,A(*light),ss(.55,.85,vn(q,16,c.seed+4))*.3); o=o*(1+.14*(vn(q,48,c.seed+3)-.5))[:,None]
        o=mix(o,A(*light),np.exp(-((e-jw*1.9)/(jw*.8))**2)*(.15+.75*ss(.3,.7,vn(q,38,c.seed+9)))*.6); return mix(o,A(*joint),ss(jw*1.25,jw*.45,e)*.75)
    def rel(c,L): e,a,b=cell(c,L); return .006*(fbm(L,26,c.seed+2)-.5)+.010*ss(jw*.4,jw*2.2,e)
    return Mat(col,rel,None,0.,.008,(.62,.54,.47),.74)

def bronze(base=(158,106,48),dark=(82,50,26),light=(240,192,106)):
    def col(c): q=c.L; m=fbm(c.P,(12,12,12),c.seed); o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.48,.8,m)*.55); o=mix(o,A(*light),ss(.55,.85,vn(c.P,(18,18,18),c.seed+3))*.35); return mix(o,A(*light),np.clip(c.N[:,1],0,1)**4*.42)
    return Mat(col,lambda c,L:.003*(fbm(L,34,c.seed)-.5),A(*light),.9,.006,(.55,.40,.28),.9)
def coal(base=(56,53,58),light=(118,114,120)):
    def col(c): q=c.P; return mix(np.tile(A(*base),(len(q),1))*(.75+.6*vn(q,38,c.seed))[:,None],A(*light),ss(.62,.86,vn(q,52,c.seed+4))*.5)
    return Mat(col,lambda c,L:.012*(vn(L,46,c.seed)-.5),A(*light),.75,.006,(.45,.42,.44),.7)
def clay(base=(168,104,66),dark=(112,62,38),light=(214,156,110)): 
    return Mat(lambda c:mix(mix(np.tile(A(*base),(len(c.L),1)),A(*dark),ss(.45,.8,fbm(c.P,16,c.seed))*.55),A(*light),ss(.6,.85,vn(c.P,22,c.seed+2))*.4),lambda c,L:.006*(fbm(L,24,c.seed)-.5),A(*light),.7,.007,(.55,.42,.34),.85)

# ---- smithy
def slate(tones=((47,44,46),(38,36,39),(56,52,54),(33,31,34),(44,40,40),(51,46,45)),light=(120,111,106),dark=(20,18,19),brown=(70,50,39)):
    """soot-black roof slate: footprint in L[1], L[2] like tile()"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*tones[int(r.integers(len(tones)))])*(1+.16*(r.random()-.5)); q=c.L; o=np.tile(b,(len(q),1)); s=vn(q,(8,75,8),c.seed+1); m=fbm(q,(9,14,11),c.seed+2)
        o=mix(o,A(*dark),ss(.5,.85,m)*.5); o=mix(o,A(*light),ss(.55,.9,s)*.13); v=ss(0,1,(q[:,2]-c.info['v0'])/max(c.info['v1']-c.info['v0'],1e-6)); o=mix(o,A(*light),(1-v)**2*.16); o=mix(o,A(*dark),ss(.45,1.,v)*.5); g=fbm(c.P,(5.5,5.5,5.5),91); return mix(o,A(*brown),ss(.56,.76,g)*.38)
    return Mat(col,lambda c,L:.005*(fbm(L,(9,26,12),c.seed+2)-.5)+.0030*(vn(L,(8,75,8),c.seed+1)-.5),A(*light),.95,.0095,(.62,.54,.50),.62)
def plate(base=(98,91,88),light=(158,148,138),dark=(62,56,54),rust=(150,76,34)):
    """riveted iron patch, rust running down from the edge"""
    def col(c): q=c.L; o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.8,fbm(q,(10,14,14),c.seed))*.6); o=mix(o,A(*light),ss(.55,.85,vn(q,(12,18,18),c.seed+4))*.35); return mix(o,A(*rust),ss(.46,.66,fbm(q,(12,26,9),c.seed+2))*.75)
    return Mat(col,lambda c,L:.004*(fbm(L,30,c.seed)-.5),A(*light),.95,.008,(.55,.46,.42),.7)
def soot(base=(66,54,48),dark=(34,27,25)): return Mat(lambda c:mix(np.tile(A(*base),(len(c.P),1)),A(*dark),ss(.35,.7,fbm(c.P,14,c.seed))),None,None,0.,.01,(.5,.4,.36),.8)
def hearth(y0,y1,hot=(255,206,92),mid=(250,120,24),red=(150,44,14),dark=(42,26,22)):
    """inside of the hearth: glowing at the bed (y0), soot at the arch (y1), brick courses showing through"""
    def col(c):
        t=(c.P[:,1]-y0)/(y1-y0)+.22*(fbm(c.P,(13,9,13),c.seed)-.5); o=mix(np.tile(A(*hot),(len(t),1)),A(*mid),ss(-.05,.28,t)); o=mix(o,A(*red),ss(.25,.62,t)); return mix(o,A(*dark),ss(.55,1.05,t))
    return Mat(col,None,None,0.,.01,(.9,.6,.4),.25)
def embers(hot=(255,228,120),mid=(255,140,26),red=(206,58,12),crust=(74,34,26)):
    """bed of coals: bright cracks and hot heart, dark crust at the rim. info r = radius"""
    def col(c):
        r=np.hypot(c.L[:,1],c.L[:,2])/max(c.info.get('r',.1),1e-6); n=vn(c.P,34,c.seed); m=vn(c.P,17,c.seed+3); h=r+.55*(n-.5)+.35*(m-.5); o=mix(np.tile(A(*hot),(len(r),1)),A(*mid),ss(.12,.50,h)); o=mix(o,A(*red),ss(.55,.88,h)); return mix(o,A(*crust),ss(.86,1.08,h)*.9)
    return Mat(col,lambda c,L:.014*(vn(L,34,c.seed)-.5),None,0.,.01,(.9,.62,.42),.22)
def lava(hot=(255,176,58),mid=(236,92,16),red=(130,30,12)):
    """single glowing coal: hot below, dark red on top"""
    def col(c): n=vn(c.P,42,c.seed); return mix(mix(np.tile(A(*hot),(len(n),1)),A(*mid),ss(.25,.5,n)),A(*red),ss(.55,.8,n))
    return Mat(col,None,None,0.,.01,(.9,.55,.35),.3)
def flame(hot=(255,226,112),mid=(255,164,30),tip=(228,74,10)):
    """tongue of fire, L[0] runs from the foot to the tip (info len)"""
    def col(c): t=c.L[:,0]/max(c.info['len'],1e-6)+.20*(vn(c.L,(9,30,30),c.seed)-.5); return mix(mix(np.tile(A(*hot),(len(t),1)),A(*mid),ss(.12,.45,t)),A(*tip),ss(.45,.85,t))
    return Mat(col,None,None,0.,.01,(1,.8,.6),.10)
def leather(base=(196,122,62),dark=(122,66,32),light=(240,176,108)):
    def col(c): q=c.P; o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.46,.8,fbm(q,(13,13,13),c.seed))*.55); return mix(o,A(*light),ss(.55,.85,vn(q,24,c.seed+3))*.35)
    return Mat(col,lambda c,L:.005*(fbm(L,24,c.seed)-.5),A(*light),.8,.008,(.52,.36,.28),.95)
def forged(base=(86,84,88),light=(214,210,206),dark=(48,46,50),k=.75):
    """anvil and blades: dark sides, polished upper faces and edges"""
    def col(c): q=c.P; o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.8,fbm(q,20,c.seed))*.5); return mix(o,A(*light),np.clip(c.N[:,1],0,1)**3*k*(.75+.4*vn(q,30,c.seed+2)))
    return Mat(col,lambda c,L:.003*(fbm(L,40,c.seed)-.5),A(*light),1.,.007,(.5,.47,.46),.75)
def water(base=(86,112,100),dark=(38,56,50),light=(206,220,200)):
    def col(c): q=c.P; n=fbm(q,(16,1,16),c.seed); return mix(mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.4,.7,n)),A(*light),ss(.66,.74,vn(q,(30,1,14),c.seed+2))*.75)
    return Mat(col,None,None,0.,.01,(.6,.62,.55),.6)
