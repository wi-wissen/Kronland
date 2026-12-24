"""Storehouse parts, all sizes in TILES (S = model units per tile): roof like a boat hull turned keel up, wooden shingles, striped awnings, crates, produce."""
import numpy as np
from .forge import *
from . import mats as M
S=.55
A=M.A; mix=M.mix; ss=M.ss; vn=M.vn; fbm=M.fbm
v3=lambda p:np.asarray(p,float)*S
def shingle(tones=((144,142,134),(129,127,119),(157,155,146),(118,115,107),(150,143,130),(137,135,129)),light=(212,209,198),dark=(98,88,77),brown=(140,108,76)):
    """weathered wooden shingle: silver grey with long grain and cracks, some still brown"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*tones[int(r.integers(len(tones)))])*(1+.14*(r.random()-.5)); q=c.L; o=np.tile(b,(len(q),1)); s=vn(q,(8,95,6),c.seed+1); g=vn(q,(8,42,3.5),c.seed+3); m=fbm(q,(9,14,11),c.seed+2)
        o=mix(o,A(*dark),ss(.62,.86,s)*.50+ss(.60,.85,g)*.28); o=mix(o,A(*light),ss(.55,.9,1-s)*.28); o=mix(o,A(*dark),ss(.55,.85,m)*.25); v=ss(0,1,(q[:,2]-c.info['v0'])/max(c.info['v1']-c.info['v0'],1e-6)); o=mix(o,A(*light),(1-v)**2*.20); o=mix(o,A(*dark),ss(.42,1.,v)*.45)
        if r.random()<.16: o=mix(o,A(*brown),.30+.25*m)
        g=fbm(c.P,(5.5,5.5,5.5),91); return mix(o,A(132,122,84),ss(.58,.78,g)*.28)
    return M.Mat(col,lambda c,L:.006*(fbm(L,(9,30,8),c.seed+2)-.5)-.0045*(vn(L,(8,95,6),c.seed+1)-.5),A(*light),.95,.0095,(.62,.52,.43),.66)
def stripes(a=(240,176,34),b=(250,238,206),dark=(176,116,30),n=6):
    """striped cloth: L[0] across in stripes, L[1] down the slope 0..1"""
    def col(c):
        q=c.L; k=np.floor(q[:,0]+.012*np.sin(q[:,1]*9+c.seed)).astype(int)%2; o=np.where(k[:,None]==0,A(*a),A(*b)); e=np.abs(q[:,0]-np.round(q[:,0])); o=o*(1-.16*np.exp(-(e/.05)**2))[:,None]
        o=mix(o,A(*dark)*np.where(k[:,None]==0,.92,1.12),ss(.50,.85,fbm(c.P,(7,5,7),c.seed))*.26); o=mix(o,A(255,250,226),ss(.55,.9,fbm(c.P,(10,6,10),c.seed+4))*.18); return mix(o,A(*dark),ss(.93,1.,q[:,1])*.28)
    return M.Mat(col,lambda c,L:.0045*(vn(c.P,(13,13,13),c.seed)-.5),None,0.,.01,(.72,.54,.34),.60)
def skin(base,dark,light,f=16,gloss=.5,cav=(.55,.34,.24),streak=0):
    """fruit, cheese, glazed clay: soft blotches and a painted highlight from the upper left"""
    H=A(.42,.70,.58)/np.linalg.norm(A(.42,.70,.58))
    def col(c):
        r=np.random.default_rng(c.seed); o=np.tile(A(*base)*(1+.16*(r.random()-.5)),(len(c.P),1)); o=mix(o,A(*dark),ss(.42,.8,fbm(c.P,f,c.seed))*.6+ss(.1,-.7,c.N[:,1])*.3); o=mix(o,A(*light),ss(.30,1.,c.N@H)*.45)
        if streak: o=mix(o,A(*light),ss(.62,.8,vn(c.L,(3,streak,streak),c.seed+4))*.5)
        return mix(o,A(255,248,226),ss(.93,.985,c.N@H)*gloss)
    return M.Mat(col,lambda c,L:.004*(fbm(L,26,c.seed)-.5),None,0.,.01,cav,.8)
def fruitheap(cols,r=.030,dark=(70,30,14)):
    """heap of round things painted on a low dome"""
    T=A(*cols)
    def cell(P,seed):
        q=P[:,[0,2]]/r/1.75; i0=np.floor(q); d1=np.full(len(q),9.); h=np.zeros(len(q))
        for a in(-1,0,1):
            for b in(-1,0,1):
                c=i0+[a,b]; n1=np.modf(np.abs(np.sin(c[:,0]*127.1+c[:,1]*311.7+seed%97))*43758.5)[0]; n2=np.modf(np.abs(np.sin(c[:,0]*269.5+c[:,1]*183.3+seed%89))*43758.5)[0]; d=np.hypot(q[:,0]-c[:,0]-.5-(n1-.5)*.35,q[:,1]-c[:,1]-.5-(n2-.5)*.35); w=d<d1; d1=np.where(w,d,d1); h=np.where(w,n1,h)
        return d1,h
    def col(c):
        d,h=cell(c.P,c.seed); o=T[(h*len(T)).astype(int)%len(T)]; o=mix(o,A(255,236,190),ss(.42,.0,d)*.35); return mix(o,A(*dark),ss(.40,.66,d)*.85)
    return M.Mat(col,lambda c,L:.016*np.sqrt(np.clip(1-(cell(c.P,c.seed)[0]/.62)**2,0,1)),None,0.,.01,(.55,.36,.26),.8)
def rollcloth(base,dark,light):
    """cloth on a roll: dull folds along the side, a spiral on the ends"""
    def col(c):
        q=c.L; r=np.hypot(q[:,1],q[:,2]); th=np.arctan2(q[:,2],q[:,1])/2/np.pi; e=ss(.6,.85,np.abs(c.N@c.info['ax'])); o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.5,.8,vn(q,(6,30,30),c.seed))*.45); o=mix(o,A(*light),ss(.55,.85,vn(q,(4,40,40),c.seed+2))*.4+np.clip(c.N[:,1],0,1)**2*.2)
        s=np.abs(np.modf(r/.0095+th+9)[0]-.5)*2; return mix(o,mix(np.tile(A(*light),(len(q),1)),A(*dark),ss(.35,.7,s)*.8),e)
    return M.Mat(col,lambda c,L:.003*(vn(L,(6,40,40),c.seed)-.5),A(*light),.5,.006,(.55,.42,.32),.85)
class TB(SB):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood; O=dict(k=.42,lo=.55)
        s.m.update(tile=shingle(),deck=M.flat((66,44,28)),plank=M.worn(W((132,86,50),(86,52,28),(188,138,88)),k=.16),under=M.worn(W((104,70,42),(62,40,24),(164,120,78)),k=.3),stripe=stripes(),beam=M.worn(W((132,80,40),(84,48,21),(208,144,82)),**O),crate=M.worn(W((188,132,70),(136,86,38),(236,188,118),wear=.8),k=.35),crate2=M.worn(W((158,100,50),(108,64,29),(214,154,92),wear=.8),k=.35),frame2=W((116,70,34),(74,42,18),(190,128,70)),grey2=M.worn(W((156,142,122),(104,90,74),(206,194,170),wear=.8),k=.3),
            apple=skin((206,44,24),(140,20,14),(238,120,50),20,.75),applel=skin((176,190,50),(128,140,30),(226,226,110),20,.6),cabb=M.leaf((126,170,70),(66,112,36),(196,218,128)),cheese=skin((240,184,62),(206,136,32),(252,216,120),15,.25,(.66,.46,.26)),rind=skin((206,104,36),(150,66,20),(236,150,72),15,.35),pot=skin((190,96,50),(136,58,28),(230,150,96),16,.35),pot2=skin((92,130,70),(52,84,40),(160,190,120),16,.6),pot3=skin((226,200,150),(170,134,84),(250,234,196),16,.4),
            apples=fruitheap(((208,48,26),(220,82,34),(190,34,22),(206,168,46))),turnips=fruitheap(((236,220,176),(226,200,150),(214,150,70)),dark=(96,66,32)),rollr=rollcloth((186,62,34),(120,32,18),(228,122,80)),rollg=rollcloth((104,132,62),(62,86,34),(164,186,108)),rollc=rollcloth((236,214,164),(180,144,92),(252,240,208)),rollo=rollcloth((222,130,44),(160,80,22),(246,184,98)),lamp=M.glass((255,232,140),(238,158,48)),sail=M.cloth())
        for k in ('beam','crate','crate2','under','frame2'): s.m[k].st=.84; s.m[k].cav=A(.58,.44,.34)
    # tile-sized wrappers
    def T(s,a,b,w,h=None,mat='beam',mid=False,**k): return s.beam(v3(a),v3(b),w*S,(h or w)*S,mat=mat,mid=mid,**{'capch':min(w,h or w)*S*.10,**k})
    def P(s,x,z,y1,w=.22,foot=.34,fh=.20,y0=-.1):
        s.box(v3((x,(y0+fh)/2,z)),(foot*S,(fh-y0)*S,foot*S),'stone',ch=.014,puff=.14,jit=.005,group='foot'); s.beam(v3((x,fh-.02,z)),v3((x+s.r(.01),y1,z+s.r(.01))),w*S,w*S,up=(1,0,0),mat='beam',ch=w*S*.15,mid=False,wob=1.,group='post')
    def Bx(s,c,size,mat,yaw=0.,ch=0.,**k): return s.box(v3(c),np.asarray(size,float)*S,mat,R=rotY(yaw),ch=ch,**k)
    def bend(s,f,parts):
        """moves finished parts and turns their normals with them"""
        e=1e-3
        def g(V,Nn):
            o=f(V); J=np.stack([(f(V+e*np.eye(3)[i])-o)/e for i in range(3)],-1); return o,N(np.einsum('nij,nj->ni',np.linalg.inv(J).transpose(0,2,1),Nn))
        for p in parts:
            if len(p.edges): p.edges=f(p.edges.reshape(-1,3)).reshape(-1,2,3)
            for d in (0,1):
                if not p.tri[d]: continue
                V=np.array([v[0] for t in p.tri[d] for v in t[:3]]); Q=np.array([v[1] for t in p.tri[d] for v in t[:3]]); V,Q=g(V,Q); p.tri[d]=[tuple((V[3*i+j],Q[3*i+j])+tuple(t[j][2:]) for j in range(3))+(t[3],) for i,t in enumerate(p.tri[d])]
    def sheet(s,mat,F,nu,nv,Lf=None,flip=False,size=(1,1),group='cloth',lod=(1,1),**k):
        """curved sheet: F(u,v)->point (tiles), u,v 0..1. size = its extent in tiles; lod = coarser grid of detail 1"""
        p=Part(s.mat(mat)); e=1e-3; Lf=Lf or (lambda u,v:np.array([u*size[0]*S,v*size[1]*S,0]))
        def vt(u,v):
            a=v3(F(u,v)); du=v3(F(min(u+e,1),v))-v3(F(max(u-e,0),v)); dv=v3(F(u,min(v+e,1)))-v3(F(u,max(v-e,0))); n=N(np.cross(du,dv)); return a,(-n if flip else n),Lf(u,v),np.array([u*size[0]*S,v*size[1]*S])
        for d in (0,1):
            a,b=(nu,nv) if d==0 else (max(1,nu//lod[0]),max(1,nv//lod[1]))
            for i in range(a):
                for j in range(b): q=[vt(i/a,j/b),vt((i+1)/a,j/b),vt((i+1)/a,(j+1)/b),vt(i/a,(j+1)/b)]; p.quad(d,q[::-1] if flip else q,0)
        p.group=group; p.__dict__.update(k); return s.add(p)
    # ---- hull roof, ridge along z
    def hull(s,xc,hw,ye,yr,z0,z1,bulge=.25,rows=7,tw=.42,sag=.07,ends=.05,keel=.5,wild=1.9,ribs=True,over=.0,kw=.20):
        h=yr-ye; l=np.hypot(hw,h); nx,ny=h/l,hw/l; i0=len(s.parts)
        def f(V):
            o=np.array(V,float)/S; k=np.clip((o[...,1]-ye)/h,-.1,1.08); b=bulge*np.clip(4*k*(1-k),-.3,1)*(1.12-.24*k); sd=np.tanh((o[...,0]-xc)/.03); o[...,0]+=sd*nx*b; o[...,1]+=ny*b
            t=np.clip((o[...,2]-z0)/(z1-z0),-.1,1.4); q=np.clip(t,0,1); o[...,1]+=(-sag*np.sin(q*np.pi)+ends*np.abs(2*q-1)**2.5)*(.35+.65*k); return o*S
        s.slope(v3((xc+hw,ye,z1)),v3((xc+hw,ye,z0)),v3((xc,yr,z1)),None,rows,tw=tw*S,wild=wild,lap=1.24,gap=.006,back=False) if 0 else None
        for sd in (1,-1):
            a,b=(z1,z0) if sd>0 else (z0,z1); p=v3((xc+sd*hw,ye,a)); q=v3((xc+sd*hw,ye,b)); r=v3((xc,yr,a)); Sx=N(q-p); Tx=N(r-p); s.tiles(p,Sx,Tx,t1=l*S,rows=rows,tw=tw*S,s0=0,s1=(z1-z0)*S,over=over*S,th=.026,wild=wild,lap=1.22,gap=.006,yaw=.05)
        tl=s.parts[i0:]; 
        for sd in (1,-1): s.sheet('under',lambda u,v,sd=sd:(xc+sd*(hw*(1-v)-.035),ye+h*v-.02,z0+.02+(z1-z0-.04)*u),2,5,flip=sd<0,size=(z1-z0,l),group='deck',Lf=lambda u,v:np.array([v*l*S,u*(z1-z0)*S*1.0,0]),dens=.35)
        if ribs:
            for z,o in ((z1-.02,1),(z0+.02,-1)):
                for sd in (1,-1):
                    a=np.array([xc+sd*(hw+.03),ye-.10,z]); b=np.array([xc+sd*.0,yr+.02,z]); s.beams([v3(a+(b-a)*t) for t in np.linspace(0,1,6)],.17*S,kw*S,up=(sd*nx,ny,0),mat='beam',capch=.008,group='barge')
        k=(keel+z1); s.beams([v3((xc,yr+.055,z0-.10+(k-z0+.10)*t)) for t in np.linspace(0,1,6)],.21*S,.19*S,mat='beam',capch=.012,group='ridge')
        s.bend(f,s.parts[i0:]); s.f=f
        def half(y): 
            q=[f(v3((xc+hw*(1-t),ye+h*t,(z0+z1)/2)))/S for t in np.linspace(0,1,60)]; return q
        prof=np.array(half(0)); s.top=lambda x:np.interp(abs(x),(prof[:,0]-xc)[::-1],prof[:,1][::-1])            # height of the skin over a distance from the ridge
        s.keely=lambda z:(f(v3((xc,yr+.055,z)))/S)[1]
        return f
    def gable(s,xc,z,out,y0,x0,x1,n,mat='plank',drop=-.02,holes=()):
        """plank wall under the hull, looks along out*z"""
        w=Wall(v3((xc+x0 if out>0 else xc+x1,0,z)),(out,0,0)); f=lambda u:(s.top((u/S+x0) if out>0 else (x1-u/S))-drop)*S; s.plank_wall(w,0,(x1-x0)*S,y0*S,f,n,mat=mat,d=.0,holes=[[q*S for q in h] for h in holes]); return w
    # ---- goods
    def crateT(s,c,a=.32,yaw=0.,mat='crate',fill=None,h=None,d=None,open=False,frame=True):
        c=np.asarray(c,float); h=h or a; d=d or a; R=rotY(yaw); t=.045
        if not open: s.Bx(c+[0,h/2,0],(a*.94,h*.97,d*.94),mat,yaw,ch=.006,group='crate')
        else:
            for sd in (-1,1): s.Bx(c+R[2]*sd*(d/2-t/2)+[0,h/2,0],(a-2*t,h*.92,t*.8),mat,yaw,group='crate'); s.Bx(c+R[0]*sd*(a/2-t/2)+[0,h/2,0],(t*.8,h*.92,d-t),mat,yaw,group='crate')
        for sx in (-1,1):
            for sz in (-1,1): p=c+R[0]*sx*(a/2-t/2)+R[2]*sz*(d/2-t/2); s.T(p,p+Y*h*1.01,t*1.25,mat='frame2',up=R[0],ch=.005,capch=.004,wob=0,group='cratef')
        if frame:
            for sz in (-1,1):
                q=R[2]*sz*(d/2-.012); s.T(c+q-R[0]*a*.47+Y*h*.12,c+q+R[0]*a*.47+Y*h*.88,.05,.02,mat='frame2',up=R[2]*1.0 if 0 else np.cross(R[2],N(R[0]*a+Y*h*.76)),ch=.003,capch=0,wob=0,group='cratef') if not open else None
            for sx in (-1,1):
                q=R[0]*sx*(a/2-.012); s.T(c+q-R[2]*d*.47+Y*h*.12,c+q+R[2]*d*.47+Y*h*.88,.02,.05,mat='frame2',up=np.cross(R[0],N(R[2]*d+Y*h*.76)),ch=.003,capch=0,wob=0,group='cratef') if not open else None
        if fill: s.fill(c+Y*h*.62,a-2*t,d-2*t,yaw,fill,h*.34)
    def fill(s,c,a,d,yaw,kind,h=.10,n=None):
        """heap in an open box or on a table, a few real pieces on top"""
        c=np.asarray(c,float); R=rotY(yaw); K=dict(apple='apples',turnip='turnips',cabbage=None,greens=None)[kind]
        if kind=='greens':
            for i,(x,z,y) in enumerate(((-.27,-.25,.04),(.27,-.22,.05),(-.24,.27,.03),(.26,.27,.03),(0,0,.14))): s.cabbage(c+R[0]*x*a+R[2]*z*d+Y*y,.092)
            return
        if K: q=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*[d/2,a/2]*S; s.add(loft(s.mat(K),v3(c),np.array([Y,R[2],R[0]]),[(0,q),(h*.55*S,q*.86),(h*S,q*.42)],.0,cap=(False,True),puff=.5,round=True,group='heap',dens=1.2))
        if kind=='apple':
            for x,z in ((-.18,.12),(.20,-.10),(.02,.22)): s.ball3(c+R[0]*x*a+R[2]*z*d+Y*(h+.015),.052,'applel' if x>.1 else 'apple')
        if kind=='cabbage':
            m=max(1,round(a/.20)); k=max(1,round(d/.20))
            for i in range(m):
                for j in range(k): s.cabbage(c+R[0]*((i+.5)/m-.5)*a+R[2]*((j+.5)/k-.5)*d+Y*.06,.105)
            if m*k>3: s.cabbage(c+Y*.20,.105)
    def ball3(s,c,r,mat,n=6,**k): t=np.linspace(-.9,np.pi/2,4); return s.lathe(v3(c),N([s.r(.4),1,s.r(.4)]),[(r*S*np.sin(a),r*S*np.cos(a)) for a in t],n,mat,**{'group':'ball','lod1':False,**k})
    def cabbage(s,c,r=.11): 
        s.lathe(v3(c),N([s.r(.4),1,s.r(.4)]),[(-r*.75*S,r*.55*S),(-r*.2*S,r*1.02*S),(r*.45*S,r*.86*S),(r*.85*S,r*.35*S),(r*.9*S,.001)],7,'cabb',group='cabbage',round=False,thin=(2,))
    def cheeseT(s,c,r=.17,h=.11,ax=Y,mat='cheese',n=10): return s.lathe(v3(c),ax,[(0,r*.93*S),(h*.18*S,r*S),(h*.82*S,r*S),(h*S,r*.93*S),(h*1.0*S,.001)],n,mat,cap=(False,True),group='cheese',round=True,thin=(1,2))
    def roll(s,a,b,r=.075,mat='rollr',n=8): a,b=v3(a),v3(b); p=s.add(loft(s.mat(mat),a,frame(b-a),[(0,ngon(n,r*S)),(np.linalg.norm(b-a),ngon(n,r*S))],0.,round=True,cap=(True,True),group='roll')); p.info['ax']=N(b-a); return p
    def potT(s,c,h=.26,mat='pot',n=9,k=1.): r=h*.42*k*S; H=h*S; s.lathe(v3(c),Y,[(H*.94,r*.60),(H*.90,.002)],n,'dark',cap=(False,True),group='pot'); return s.lathe(v3(c),Y,[(0,r*.55),(H*.35,r*1.0),(H*.62,r*.92),(H*.80,r*.52),(H*.90,r*.52),(H,r*.74),(H*.985,r*.60),(H*.92,r*.54)],n,mat,group='pot',thin=(1,3,6))
    def barrelT(s,c,h=.38,r=.155,fill=None):
        c=v3(c); r*=S; H=h*S; ph=s.u(0,1); s.lathe(c,Y,[(0,r*.80),(.25*H,r*.96),(.5*H,r*1.0),(.75*H,r*.96),(H,r*.80),(H,r*.70),(H*.93,r*.70)],10,'crate2',ph=ph,group='barrel',thin=(1,3))
        for x,k in ((.12,.90),(.74,.965)): s.lathe(c+Y*x*H,Y,[(0,r*k),(0,r*(k+.05)),(.10*H,r*(k+.05-(.05 if x>.5 else -.04))),(.10*H,r*(k-.04))],10,'iron',ph=ph,round=False,group='hoop')
        s.lathe(c+Y*H*.93,Y,[(0,r*.72),(.002,.001)] if not fill else [(0,r*.72),(.03*S*2,r*.5),(.055*S*2,.001)],10,{'apple':'apples','turnip':'turnips',None:'crate'}[fill],ph=ph,round=True,cap=(False,True),group='barrel')
    def sackT(s,c,r=.17,h=.34,lean=(0,0),mat='sack',tied=True): s.sackp(v3(c),r*S,h*S,lean,tied)
    def bagheap(s,c,yaw=0.,n=(3,2),L=.42,w=.27,h=.17):
        """lying grain bags"""
        c=np.asarray(c,float); R=rotY(yaw)
        for j,m in enumerate(n):
            for i in range(m):
                o=c+R[2]*((i-(m-1)/2)*w*1.02+s.r(.02))+Y*(h*.5+j*h*.86); a=yaw+s.r(.12); d=rotY(a)[0]; q=ngon(8,1.)*[w/2*S,h/2*S]; k=L*S*s.u(.95,1.08); s.add(loft(s.mat('sack'),v3(o)-d*k/2,frame(d),[(0,q*[.55,.35]),(k*.12,q*[.98,.92]),(k*.5,q*1.04),(k*.88,q*[.98,.92]),(k,q*[.55,.35])],round=True,group='sack',thin=(2,)))
    # ---- market
    def awning2(s,p0,p1,q0,q1,n,val=.15,sag=.045,mat='stripe',rail=True):
        """striped cloth from the high edge p0-p1 to the low edge q0-q1 (left to right seen from in front of the low edge), scalloped valance; n = number of stripes"""
        p0,p1,q0,q1=[np.asarray(x,float) for x in (p0,p1,q0,q1)]; W_=np.linalg.norm(p1-p0); D=np.linalg.norm(q0-p0); sl=D/(D+val); m=4; vs=[0,sl*.5,sl,1]; out=N(np.cross(p1-p0,Y)); out=out*np.sign(out@(q0-p0)); p=Part(s.mat(mat)); nu=n*2
        def F(u,v):
            t=min(v/sl,1); a=p0+(p1-p0)*u; b=q0+(q1-q0)*u; x=a+(b-a)*t-Y*sag*np.sin(t*np.pi)-Y*.022*np.sin(t*np.pi/2)*np.abs(np.sin(u*np.pi*2.0))
            if v>sl: k=(v-sl)/(1-sl); c=abs(np.sin(u*n*np.pi)); x=x-Y*val*k*(.45+.55*c)+out*.03*k
            return x
        for d in (0,1):
            G=[[None]*(nu+1) for _ in vs]
            for j,v in enumerate(vs):
                for i in range(nu+1):
                    u=i/nu; e=.01; a=F(min(u+e,1),v)-F(max(u-e,0),v); 
                    if j<=1: b=F(u,v+.02)-F(u,max(v-.02,0))
                    elif j==2: b=N(q0-p0)*.7-Y*.5
                    else: b=-Y+out*.1
                    nn=N(np.cross(b,a)); nn=nn if nn@(Y+out*.6)>0 else -nn; G[j][i]=(v3(F(u,v)),nn,np.array([u*n,v,0.]),np.array([u*W_*S,v*(D+val)*S]))
            for j in range(len(vs)-1):
                st=1 if d==0 or j==2 else 2
                for i in range(0,nu,st): p.quad(d,[G[j+1][i],G[j+1][i+st],G[j][i+st],G[j][i]],0)
        p.group='awn'; p.dens=1.1; s.add(p)
        if rail: s.T(q0-(q1-q0)*.03-Y*.066-out*.02,q1+(q1-q0)*.03-Y*.066-out*.02,.075,mat='beam',ch=.004,group='awnf'); s.T(p0-(p1-p0)*.03-Y*.045,p1+(p1-p0)*.03-Y*.045,.075,mat='beam',ch=.004,group='awnf')
    def pole(s,x,z,y1,w=.085,**k): s.T((x,-.1,z),(x,y1,z),w,mat='beam',up=(1,0,0),group='apole',ch=.006,**k)
    def counter(s,c,L,D=.34,yaw=0.,h=.34,skirt=None,tilt=0.):
        """stall table: board front to the customers (+z of its own axes), top of two planks"""
        c=np.asarray(c,float); R=rotY(yaw)
        for sx in (-1,1): s.Bx(c+R[0]*sx*(L/2-.05)+Y*(h/2-.04),(.075,h+.0,D*.86),'frame2',yaw,ch=.005,group='table')
        s.Bx(c+R[2]*(D/2-.05)+Y*(h*.5-.0),(L-.06,h*.72,.035),'crate2',yaw,group='table')
        for i in (-1,1): s.T(c-R[0]*L/2+R[2]*i*D/4+Y*(h-.025),c+R[0]*L/2+R[2]*i*D/4+Y*(h-.025),D/2-.008,.05,mat='crate',capch=.004,ch=.005,group='table')
        return lambda x,z,y=0.:c+R[0]*x+R[2]*z+Y*(h+y)
    def ropeT(s,a,b,w=.035): return s.T(a,b,w,mat='rope',ch=0.,capch=0,wob=0,up=(1,0,.3),group='rope')
