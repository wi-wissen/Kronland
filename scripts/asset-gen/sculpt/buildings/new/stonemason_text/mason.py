"""Stonemason's parts, all sizes in TILES (U = model units per tile): sails on masts, white limestone blocks, lion, column, treadwheel crane, chips, sled."""
import numpy as np
from .forge import *
from . import mats as M
from .mats import A,vn,fbm,ss,mix,Mat
U=.58
def V3(*p): return np.asarray(p if len(p)==3 else p[0],float)*U
def D2(a): return np.array([np.sin(a),0,np.cos(a)])                             # yaw -> direction, 0 = +z
def limestone(base=((231,225,210),(222,214,197),(237,232,219),(227,218,202)),light=(250,246,236),dark=(166,150,130),tool=1.,margin=.026):
    """white stone. tool = chisel strokes inside a smooth drafted margin along the edges"""
    def stroke(c,q): r=c.seed%3-1; p=np.stack([q[:,0]+q[:,1]*(.6+.2*r)+q[:,2]*.7,q[:,1]-q[:,0]*.7,q[:,2]-q[:,0]*.5],1); return vn(p,(120,26,26),c.seed+11)
    def col(c):
        r=np.random.default_rng(c.seed); o=np.tile(A(*base[int(r.integers(len(base)))])*(1+.07*(r.random()-.5)),(len(c.P),1)); q=c.P
        o=mix(o,A(*dark),ss(.50,.85,fbm(q,(11,8,11),c.seed+2))*.32); o=mix(o,A(214,186,140),ss(.55,.85,fbm(q,(7,13,7),c.seed+6))*.30)
        if tool: k=ss(margin*.8,margin*1.15+1e-4,c.e)*tool; s=stroke(c,q); o=mix(o,A(*dark),ss(.56,.85,s)*.30*k); o=mix(o,A(*light),ss(.40,.16,s)*.35*k); o=mix(o,A(*dark),np.exp(-((c.e-margin)/.0045)**2)*.30*min(tool,1))
        return o
    return Mat(col,lambda c,L:.006*(fbm(L,22,c.seed+2)-.5)+(-.007*ss(.5,.8,stroke(c,c.P))*tool),A(*light),.75,.009,(.70,.60,.51),.70)
def linen(base=(236,223,192),dark=(172,143,104),light=(255,249,230)):
    """sail cloth. L = metres along and across; info: W,H size, focus [(s,t,reach,folds)], pan = panel width, patches [(s,t,w,h,turn,colour)], seams follow t"""
    def folds(c,L):
        f=0
        for s,t,R,k in c.info['focus']:
            x,y=L[:,0]-s,L[:,1]-t; r=np.hypot(x,y)+1e-6; a=np.arctan2(y,x); w=np.sin(a*k+2.2*(vn(np.c_[a*1.5,r*4,0*r],1.,c.seed+4)-.5)*3+s*9); f=f+w*np.exp(-r/R)*ss(.0,.05,r)
        return f
    def patch(c,L):
        o=[]
        for s,t,w,h,a,k in c.info['patches']:
            x,y=L[:,0]-s,L[:,1]-t; u=x*np.cos(a)+y*np.sin(a); v=y*np.cos(a)-x*np.sin(a); j=.006*(vn(L,(22,22,1),c.seed+8)-.5); o.append((np.minimum(w/2-np.abs(u),h/2-np.abs(v))+j,u,v,k))
        return o
    def seam(c,L): p=c.info['pan']; x=L[:,0]/p+.05*np.sin(L[:,1]*7); return (x-np.round(x))*p,np.round(x)
    def border(c,L): return np.minimum(np.minimum(L[:,0],c.info['W']-L[:,0]),np.minimum(L[:,1],c.info['H']-L[:,1]))
    def col(c):
        L=c.L; o=np.tile(A(*base),(len(L),1)); d,i=seam(c,L); pi=np.floor(L[:,0]/c.info['pan']-.5+.05*np.sin(L[:,1]*7)*0+.0); pan=np.where(d>0,i,i-1); o=o*(1+.055*np.sin(pan*4.7+c.seed))[:,None]
        o=mix(o,A(*dark),ss(.50,.82,fbm(L,(4.2,4.2,1),c.seed+1))*.30); o=mix(o,A(*light),ss(.50,.8,fbm(L,(6,3,1),c.seed+3))*.35); o=o*(1+.05*(vn(L,(130,16,1),c.seed+2)-.5)+.05*(vn(L,(16,130,1),c.seed+5)-.5))[:,None]
        o=mix(o,A(*dark),np.exp(-((d+.008)/.005)**2)*.60); o=mix(o,A(*light),np.exp(-((d-.004)/.006)**2)*.55)
        f=folds(c,L); o=mix(o,A(*dark),ss(.12,.8,-f)*.55); o=mix(o,A(*light),ss(.1,.7,f)*.55)
        b=border(c,L); o=mix(o,A(*dark),np.exp(-((b-.034)/.0045)**2)*.55*(np.sin((L[:,0]+L[:,1])*260)>-.3)); o=mix(o,A(*dark)*.95,ss(.10,.0,b)*.22)
        for e,u,v,k in patch(c,L):
            m=ss(-.001,.002,e); n=np.tile(A(*k),(len(e),1))*(1+.10*(vn(np.c_[u,v,0*u],(90,14,1),c.seed)-.5))[:,None]; o=mix(o,A(*dark)*.72,ss(-.012,.0,e)*(1-m)*.65); o=mix(o,n,m*.92); o=mix(o,A(104,72,44),np.exp(-((e-.011)/.0035)**2)*(np.sin((u+v)*230)>.0)*.85)
        return o
    def rel(c,L):
        d,_=seam(c,L); r=.012*folds(c,L)+.004*np.exp(-(d/.010)**2)
        for e,u,v,k in patch(c,L): r=r+.0045*ss(-.003,.003,e)
        return r
    return Mat(col,rel,None,0.,.01,(.72,.57,.42),.60)
def chips(base=(214,205,186),light=(248,244,232),dark=(150,134,108),edge=(142,146,104)):
    """trodden gravel of white chips; L[2] = 0 in the middle, 1 at the ragged rim"""
    def cell(P,f,s):
        q=P[:,[0,2]]*f; g=np.floor(q); b1=np.full(len(q),9.);b2=b1.copy(); id_=np.zeros(len(q)); h=lambda a,b,k:np.modf(np.abs(np.sin(a*12.9898+b*78.233+k+s*.37))*43758.5453)[0]
        for i in (-1,0,1):
            for j in (-1,0,1): cx,cy=g[:,0]+i,g[:,1]+j; d=np.hypot(cx+h(cx,cy,1.)-q[:,0],cy+h(cx,cy,5.)-q[:,1]); n=d<b1; b2=np.where(n,b1,np.minimum(b2,d)); id_=np.where(n,h(cx,cy,9.),id_); b1=np.where(n,d,b1)
        return b2-b1,id_
    def col(c):
        e,i=cell(c.P,30.,c.seed); o=mix(np.tile(A(*base),(len(e),1)),A(*light),i); o=mix(o,A(*dark),ss(.16,.02,e)*.62); o=mix(o,A(*dark),ss(.8,.95,i)*.35); k=ss(.62,1.,c.L[:,2]+.45*(i-.5)); return mix(o,A(*edge),k*.75)
    return Mat(col,lambda c,L:.007*ss(.0,.2,cell(c.P if L is c.L else c.P+(L-c.L)[:,[0,2,1]]*[1,0,1],30.,c.seed)[0]),None,0.,.01,(.62,.60,.42),.7)
class MB(SB):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood
        s.m.update(lime=limestone(),raw=limestone(((214,204,184),(205,193,172),(222,213,195)),tool=.75,margin=.0),carved=limestone(((232,225,210),),tool=.18,margin=.0),linen=linen(),chips=chips(),rope=Mat(lambda c:mix(np.tile(A(186,140,84),(len(c.L),1)),A(112,76,40),ss(.1,.8,np.sin(c.L[:,0]*300+np.arctan2(c.L[:,2],c.L[:,1])*2))*.65),None,None,0.,.01,(.55,.42,.3),.8),
            log=M.log((140,92,54),(88,52,28),(188,136,86)),crane=M.worn(W((134,80,38),(84,46,20),(212,146,82)),k=.40),cboard=M.worn(W((168,112,58),(116,70,32),(226,172,104)),k=.35),mane=limestone(((226,211,184),(219,203,175),(231,217,191)),(253,247,230),(150,124,90),tool=.25,margin=.0),nose2=limestone(((142,120,98),),(190,168,142),(96,78,62),tool=0.,margin=0.))
        for k in ('crane','cboard'): s.m[k].st=.86; s.m[k].cav=M.A(.56,.42,.33)
    # ---- basics in tiles
    def tb(s,p,q,w,h,mat='crane',**k): return s.beam(V3(p),V3(q),w*U,h*U,mat=mat,**{'mid':False,'group':'timber',**k})
    def pole(s,p,q,r=.075,n=7,bow=.02,**k): return s.log(V3(p),V3(q),r*U,n,bow*U,bev=.2,**{'group':'pole2',**k})
    def cable(s,pts,r=.026,n=5,mat='rope',**k):
        Q=np.array([V3(p) for p in pts]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; T=np.zeros_like(Q); T[1:-1]=N(Q[2:]-Q[:-2]); T[0]=N(Q[1]-Q[0]); T[-1]=N(Q[-1]-Q[-2]); f=frame(T[0]); F=[]
        for t in T: x=N(f[1]-t*(f[1]@t)); f=np.array([t,x,np.cross(t,x)]); F.append(f)
        F=np.array(F); ip=lambda x,a:np.stack([np.interp(x,L,a[:,j]) for j in range(3)],-1); w=lambda V:ip(V[...,0],Q)+ip(V[...,0],F[:,1])*V[...,1:2]+ip(V[...,0],F[:,2])*V[...,2:3]
        m=len(L); return s.add(loft(s.mat(mat),(0,0,0),np.eye(3),[(x,ngon(n,r*U)) for x in L],0.,round=True,cap=(False,False),warp=w,thin=tuple(i for i in range(1,m-1) if i%2),**{'group':'rope','dens':.6,**k}))
    def knot(s,p,r=.05): s.lathe(V3(p)-Y*r*U,Y,[(0,r*U*.5),(r*U*.5,r*U),(r*U*1.4,r*U*.95),(r*U*2,r*U*.4)],6,'rope',group='knot',cap=(True,True),dens=.6)
    def collar_(s,p,r=.13): s.lathe(V3(p),Y,[(0,r*U*.9),(.02*U,r*U),(.05*U,r*U*1.02),(.07*U,r*U*.92),(.09*U,r*U*.98),(.12*U,r*U*.9),(.14*U,r*U*.6)],9,'rope',group='knot',dens=.6)
    def peg(s,p,away): p=np.asarray(p,float); a=N(np.asarray(away)*[1,0,1])*.05; s.tb(p-a*1.2-[0,.09,0],p+a+[0,.15,0],.075,.075,'cboard',capch=.006,group='peg')
    def blob(s,c,R,r,n=8,m=5,mat='carved',**k):
        """ellipsoid: c in tiles, R rows side, up, forward; r = radii along them; axis = forward"""
        c=V3(c); Rr=np.array([R[2],R[0],R[1]]); r=np.asarray(r)*U; t=np.linspace(-np.pi/2,np.pi/2,m+1); t[0]+=.25; t[-1]-=.25; return s.add(loft(s.mat(mat),c,Rr,[(np.sin(a)*r[2],ngon(n,1.,np.pi/n)*[r[0]*np.cos(a),r[1]*np.cos(a)]) for a in t],round=True,**{'group':'lion',**k}))
    def block(s,c,size,yaw=0.,mat='lime',ch=.030,jit=.0,tilt=None,**k):
        """stone block, c = middle of its foot"""
        c=np.asarray(c,float); R=rotY(yaw); return s.box(V3(c+[0,size[1]/2,0]),np.asarray(size)*U,mat,R=R,ch=ch*U,puff=.10,jit=jit*U,**{'group':'block',**k})
    def rawblock(s,c,size,yaw=0.,**k): return s.block(c,size,yaw,'raw',ch=.055,jit=.035,**k)
    def scatter(s,pts,r=(.035,.07)):
        for x,z in pts:
            q=s.u(*r)*U; a=s.u(0,6); g=ngon(5,1.,a)*(1+(s.rng.random((5,1))-.5)*.7); s.add(loft(s.mat('raw'),V3(x,0,z)-Y*.004,frame(N([s.r(.25),1,s.r(.25)])),[(0,g*q),(q*s.u(.7,1.1),g*q*.55+[s.r(q*.2),s.r(q*.2)])],0.,cap=(False,True),puff=.2,group='chip',lod2=False,dens=.8))
    def gravel(s,c,rx,rz,yaw=0.,n=22,flecks=26):
        """thin patch with a ragged rim, single flat chips around it"""
        c=np.asarray(c,float); R=rotY(yaw); p=Part(s.mat('chips'),group='gravel',dens=.62); a=np.arange(n)*2*np.pi/n+(s.rng.random(n)-.5)*.2; k=np.where(np.arange(n)%2,1.,.86)*(1+(s.rng.random(n)-.5)*.34); up=np.array([0,1.,0]); pt=lambda i,f,y:V3(np.clip(c+R[0]*np.cos(a[i%n])*rx*k[i%n]*f+R[2]*np.sin(a[i%n])*rz*k[i%n]*f,-1.36,1.36)+[0,y,0]); v=lambda P,w:(P,up,np.array([P[0],P[2],w]),P[[2,0]]); m=V3(c+[0,.022,0])
        for d in (0,1):
            for i in range(n):
                p.quad(d,[v(pt(i+1,1,.004),1.),v(pt(i,1,.004),1.),v(pt(i,.6,.018),.5),v(pt(i+1,.6,.018),.5)],0) if d==0 else p.fan(d,[v(m,0),v(pt(i,1,.004),1.),v(pt(i+1,1,.004),1.)][::-1],0)
                if d==0: p.fan(d,[v(m,0),v(pt(i+1,.6,.018),.5),v(pt(i,.6,.018),.5)],0)
        s.add(p)
        for i in range(flecks):
            t=s.u(0,6.28); f=s.u(.86,1.28); q=c+R[0]*np.cos(t)*rx*f+R[2]*np.sin(t)*rz*f; q=np.clip(q,-1.32,1.32); r=s.u(.022,.05)*U; g=ngon(4,1.,s.u(0,3))*(1+(s.rng.random((4,1))-.5)*.8); s.add(loft(s.mat('raw'),V3(q),frame(N([s.r(.2),1,s.r(.2)])),[(-.004,g*r),(.010,g*r*.8)],0.,cap=(False,True),group='fleck',lod2=False,lod1=False,dens=.5))
    # ---- sails
    def sail(s,C,pull=(.12,.12,.12,.12),esag=(.10,.10,.10,.10),masts=(),sag=.6,n=(12,12),n1=(7,7),pan=.42,patches=(),hem=.030,dens=.8,folds=8,seed=None,corner=.30):
        """C = corners (x,y,z): back left, back right, front right, front left. pull / esag = how far the edges back, right, front, left curve inwards / hang down.
        masts = [(x,z,y)] push the cloth up. Returns the height function of points on the grid and the edge lines"""
        C=np.array(C,float); m=33; t=np.linspace(0,1,m); q=4*t*(1-t); cen=C.mean(0)
        def edge(a,b,p,e): d=(C[b]-C[a]); i=np.array([-d[2],0,d[0]]); i=N(i); i=i if i@(cen-C[a])>0 else -i; return C[a]+d*t[:,None]+i*q[:,None]*p-Y*q[:,None]*e
        Eb,Er,Ef,El=edge(0,1,pull[0],esag[0]),edge(1,2,pull[1],esag[1]),edge(3,2,pull[2],esag[2]),edge(0,3,pull[3],esag[3]); u=t[None,:,None]; v=t[:,None,None]
        Q=(1-v)*Eb[None]+v*Ef[None]+(1-u)*El[:,None]+u*Er[:,None]-((1-u)*(1-v)*C[0]+u*(1-v)*C[1]+u*v*C[2]+(1-u)*v*C[3])   # Q[v,u]
        H=Q[...,1].copy(); fx=np.zeros((m,m),bool); fx[[0,-1]]=True; fx[:,[0,-1]]=True; foc=[]
        for x,z,y in masts: d=np.hypot(Q[...,0]-x,Q[...,2]-z); k=d<=np.sort(d.ravel())[4]; H[k]=y; fx|=k; k2=(d<=np.sort(d.ravel())[36])&~k; H[k2]=y-.10-.55*(d[k2]-d[k].max()); fx|=k2; foc.append(np.unravel_index(d.argmin(),d.shape))
        for _ in range(2500): h=(np.roll(H,1,0)+np.roll(H,-1,0)+np.roll(H,1,1)+np.roll(H,-1,1))/4-sag/m/m; H=np.where(fx,H,h)
        Q[...,1]=H; W_,H_t=[np.linalg.norm(np.diff(a,axis=0),axis=1).sum()*U for a in (Q[m//2],Q[:,m//2])]
        nn=np.cross(np.gradient(Q,axis=0),np.gradient(Q,axis=1)); nn=N(nn); p=Part(s.mat('linen'),group='sail',dens=dens); g=lambda F,a,b:(lambda y,x,i,j:F[i,j]*(1-y)*(1-x)+F[i+1,j]*y*(1-x)+F[i,j+1]*(1-y)*x+F[i+1,j+1]*y*x)(b*(m-1)-min(int(b*(m-1)),m-2),a*(m-1)-min(int(a*(m-1)),m-2),min(int(b*(m-1)),m-2),min(int(a*(m-1)),m-2))
        # one grid line runs through every mast, so the peak stays sharp
        def lines(k,ax):
            l=np.linspace(0,1,k+1)
            for f in foc: x=f[1-ax]/(m-1); i=1+int(np.argmin(np.abs(l[1:-1]-x))); l[i]=x
            return l
        for d,(a,b) in ((0,n),(1,n1)):
            A_,B_=lines(a,0),lines(b,1); vt=lambda i,j:(V3(g(Q,A_[i],B_[j])),N(g(nn,A_[i],B_[j])),np.array([A_[i]*W_,B_[j]*H_t,0]),np.array([B_[j]*H_t,A_[i]*W_]))
            for j in range(b):
                for i in range(a):
                    f=[vt(i,j),vt(i,j+1),vt(i+1,j+1),vt(i+1,j)]
                    p.quad(d,f if (i<a/2)!=(j<b/2) else f[1:]+f[:1],0)
        fo=[(f[1]/(m-1)*W_,f[0]/(m-1)*H_t,.16,folds) for f in foc]+[(x*W_,y*H_t,corner*U,16) for x in (0,1) for y in (0,1)]; p.info=dict(W=W_,H=H_t,focus=fo,pan=pan*U,patches=[(a*W_,b*H_t,w*U,h*U,r,c) for a,b,w,h,r,c in patches]); s.add(p)
        for e in (Q[0],Q[:,-1],Q[-1],Q[:,0]): i=np.linspace(0,m-1,9).round().astype(int); s.cable(e[i],hem,4,group='hem')
        for c in C: s.knot(c,.055)
        return Q
    # ---- lion
    def locks(s,O,R,ang,r0,r1,w,t,z=0.,curl=.25,lift=.03,mat='carved',back=.10,k=1.,flat=False,**o):
        """one carved lock with a ridge: grows from O in direction ang (in the plane of R[0],R[1]), its tip swings by curl and sinks back"""
        d=R[0]*np.cos(ang)+R[1]*np.sin(ang); e=np.cross(R[2],d); L=(r1-r0)*k*U; o0=V3(np.asarray(O)+(d*r0+R[2]*z)*k); q=lambda f,h:np.array([[-w*f/2,0],[0,-t*.45],[w*f/2,0],[w*.10*f,t*h],[-w*.10*f,t*h]])*k*U
        def warp(V): x=np.clip((V-o0)@d/L,0,1); return V+e*(curl*L*x*x)[...,None]+R[2]*(lift*k*U*np.sin(x*np.pi)-back*k*U*x*x)[...,None]
        pr=((0,.85,.9),(.62,1.08,1.),(1.,.42,.45)) if flat else ((0,.80,.8),(.36,1.08,1.),(.76,.98,.92),(1.,.40,.42)); return s.add(loft(s.mat(mat),o0,np.array([d,e,np.cross(d,e)]),[(x*L,q(f,h)) for x,f,h in pr],0.,cap=(False,True),warp=warp,thin=() if flat else (1,),**{'group':'lion','dens':.9,**o}))
    def face(s,O,R,k=1.,stage=2):
        """head as one sculpted relief: brow ridge, lidded eyes, cheeks, broad muzzle, chin. a,b = half width and height"""
        a,b=.265,.295; seg=lambda X,Y,P:np.min([np.hypot(X-p[0]-(tt:=np.clip(((X-p[0])*(q[0]-p[0])+(Y-p[1])*(q[1]-p[1]))/((q[0]-p[0])**2+(q[1]-p[1])**2),0,1))*(q[0]-p[0]),Y-p[1]-tt*(q[1]-p[1])) for p,q in zip(P[:-1],P[1:])],0); c1=stage==1
        def h(X,Y):
            x=np.abs(X); r2=np.clip(X*X+Y*Y,0,1); f=.17*(1-r2)**.55; f=f+.120*ss(.60,.40,x)*ss(-.76,-.52,Y)*ss(.02,-.14,Y)+.070*ss(.30,.15,x)*ss(-.24,-.06,Y)*ss(.60,.20,Y)+.075*ss(.40,.22,x)*ss(-.94,-.82,Y)*ss(-.52,-.66,Y)
            f=f+.050*np.exp(-((x-.68)/.20)**2-((Y+.14)/.28)**2)+(.050 if c1 else .052)*np.exp(-(seg(x,Y,[(.16,.33),(.42,.43),(.68,.39)])/.12)**2)
            if c1: return f
            f=f+.024*np.exp(-((x-.24)/.17)**2-((Y+.42)/.12)**2)-.040*np.exp(-((x-.40)/.22)**2-((Y-.11)/.16)**2)+.034*np.exp(-((x-.40)/.15)**2-((Y-.12)/.10)**2)-.014*np.exp(-(X/.05)**2)*ss(.3,.5,Y); return f
        key='face%d'%stage; base=s.m['raw' if c1 else 'carved']; coal=A(92,78,68) if c1 else A(118,98,80)
        def feat(c,L): return L[:,0]/(a*k*U),L[:,1]/(b*k*U)
        def almond(X,Y): x=np.abs(X)-.40; y=Y-.12-.10*x; return .125*(1-np.clip(x/.225,-1,1)**2)-np.abs(y),x,y
        def col(c):
            X,Y=feat(c,c.L); o=base.col(c); x=np.abs(X); e,ex,ey=almond(X,Y); n=.012*(vn(c.P,40,3)-.5); m=np.minimum(seg(x,Y,[(0,-.34),(0,-.555)]),seg(x,Y,[(0,-.555),(.18,-.62),(.36,-.60),(.46,-.54)]))+n
            if c1:                                                         # a few charcoal guide lines
                g=np.minimum.reduce([m,seg(x,Y,[(.20,.12),(.38,.20),(.56,.15)]),seg(x,Y,[(.20,.12),(.38,.05),(.56,.15)]),np.where(np.abs(Y-.62)<.24,np.abs(X),9.)]); return mix(o,coal,ss(.046,.020,g)*.85*ss(.1,.4,vn(c.P,30,5)))
            o=mix(o,A(146,124,100),np.exp(-((x-.40)/.27)**2-((Y-.13)/.19)**2)*.50); o=mix(o,A(248,243,230),ss(0,.02,e)*.9); o=mix(o,coal,ss(.108,.088,np.hypot(ex+.005,(ey-.015)*.95))*ss(0,.012,e)*.85); o=mix(o,A(250,246,236),ss(.036,.022,np.hypot(ex-.03,ey-.06))*.9)
            o=mix(o,A(96,76,58),ss(.034,.008,np.abs(e))*(.60+.35*(ey>0))*(np.abs(ex)<.24)); o=mix(o,A(104,84,66),ss(.040,.014,m)*.9); o=mix(o,A(150,128,104),ss(.030,.012,seg(x,Y,[(.15,-.28),(.30,.02),(.24,.16)]))*.40)
            for i in range(3):
                for j in range(2): o=mix(o,A(150,128,106),ss(.024,.012,np.hypot(x-.24-.09*i,Y+.36+.09*j-.02*i))*.6)
            return mix(o,A(150,130,106),ss(.80,1.0,np.hypot(X,Y))*.5)
        def rel(c,L):
            r=base.rel(c,L)
            if c1: return r
            X,Y=feat(c,L); x=np.abs(X); e,ex,ey=almond(X,Y); m=np.minimum(seg(x,Y,[(0,-.34),(0,-.555)]),seg(x,Y,[(0,-.555),(.18,-.62),(.36,-.60),(.46,-.54)])); return r-.008*ss(.04,.0,m)-.006*ss(.03,0,np.abs(e))*(np.abs(ex)<.24)
        s.m[key]=Mat(col,rel,None,0.,.01,base.cav/255. if base.cav.max()>1 else base.cav,.70); p=Part(s.mat(key),group='lion',dens=1.7 if c1 else 2.1); W=lambda X,Y:V3(np.asarray(O)+(R[0]*X*a+R[1]*Y*b+R[2]*(h(np.array([X]),np.array([Y]))[0]-.03))*k)
        def nrm(X,Y): d=.02; X,Y=X*.985,Y*.985; return N(np.cross(W(X+d,Y)-W(X-d,Y),W(X,Y+d)-W(X,Y-d)))
        for d,(m,n) in ((0,(8,22) if c1 else (15,40)),(1,(4,12) if c1 else (6,18))):
            rr=np.linspace(0,1,m+1)**.92; v={}
            def vt(i,j):
                j%=n
                if (i,j) not in v: q=2*np.pi*(j+.5)/n; X,Y=rr[i]*np.cos(q),rr[i]*np.sin(q); l=np.array([X*a,Y*b])*k*U; v[i,j]=(W(X,Y),nrm(X,Y),np.array([l[0],l[1],0]),l)
                return v[i,j]
            fl=lambda T:[(q[0],N(np.cross(T[1][0]-T[0][0],T[2][0]-T[0][0]))*.55+q[1]*.45,q[2],q[3]) for q in T] if c1 else T
            for j in range(n):
                p.fan(d,fl([vt(0,0),vt(1,j),vt(1,j+1)]),0)
                for i in range(1,m): Q=[vt(i,j),vt(i+1,j),vt(i+1,j+1),vt(i,j+1)]; p.fan(d,fl([Q[0],Q[1],Q[2]]),0); p.fan(d,fl([Q[0],Q[2],Q[3]]),0)
        s.add(p); q=np.array([[-.27,-.035],[-.20,-.17],[-.07,-.33],[.07,-.33],[.20,-.17],[.27,-.035],[.12,.03],[-.12,.03]])*[a,b]*k*U
        s.add(loft(s.mat('raw' if c1 else 'nose2'),V3(np.asarray(O)+R[2]*.20*k),np.array([R[2],R[0],R[1]]),[(0,q),(.098*k*U,q),(.125*k*U,q*[.80,.72]+[0,-.012*k*U])],0.,capch=(0,.006*k),cap=(False,True),puff=.25,group='lion',dens=1.4))
    def lion(s,c,yaw,k=1.,stage=2):
        """stage 1: head and mane only roughed out of the block; stage 2: finished to the chest, the back is still raw stone"""
        c=np.asarray(c,float); R=np.array([rotY(yaw)[0],[0,1.,0],D2(yaw)]); P=lambda x,y,z:c+(R[0]*x+R[1]*y+R[2]*z)*k; B=lambda p,r,n=8,m=5,mat='carved',**o:s.blob(P(*p),R,np.array(r)*k,n,m,mat,**o); n2=dict(lod2=False)
        bx=lambda p,z,mat='raw',**o:s.block(P(*p),np.array(z)*k,yaw,mat,**{'group':'lblock','ch':.05,'jit':.02,**o}); hy,hz,t=(.76,.25,.42) if stage==1 else (.90,.21,.50)
        H=np.array([R[0],R[1]*np.cos(t)-R[2]*np.sin(t),R[2]*np.cos(t)+R[1]*np.sin(t)]); O=P(0,hy,hz); L=lambda *q,**o:s.locks(O,H,*q,k=k,**o)
        if stage==1:
            bx((0,-.03,-.16),(.78,.80,.62)); bx((0,0,.30),(.66,.28,.36),ch=.04); n=12
            for i in range(n): L(i*2*np.pi/n+np.pi/2,.14,.535*s.u(.96,1.04),.30,.17,z=-.08,curl=.0,lift=0.,back=.02,mat='raw',flat=True)
            for i in range(10): L((i+.5)*2*np.pi/10+np.pi/2,.14,.405*s.u(.96,1.03),.25,.13,z=.04,curl=.0,lift=0.,back=.03,mat='lime',flat=True)
            s.face(O+H[2]*.09*k,H,k,1)
            for sd in (-1,1): s.blob(O+(H[0]*sd*.24+H[1]*.27+H[2]*.05)*k,H,np.array([.085,.085,.045])*k,6,3,'raw')
            return
        bx((0,-.02,.04),(.92,.17,1.22),'lime',ch=.03,jit=.012); bx((0,.14,-.29),(.74,.60,.42),ch=.07,jit=.03)
        B((0,.48,.0),(.31,.36,.27),12,6); B((0,.48,.17),(.235,.30,.17),10,5); B((0,.72,.08),(.24,.26,.22),8,4,**n2)
        for x,y0,l,w in ((0,.60,.30,.19),(-.13,.60,.24,.17),(.13,.60,.24,.17),(-.22,.62,.19,.15),(.22,.62,.19,.15)): s.locks(P(x,y0,.30-abs(x)*.45),R,-np.pi/2,0.,l,w,.07,curl=x*.5,lift=.03,back=.07,k=k,mat='mane',**n2)       # chest hair
        for sd in (-1,1):
            s.add(loft(s.mat('carved'),V3(P(sd*.21,.225,-.06)),np.array([R[2],R[0],R[1]]),[(q*k*U,ngon(8,1.,np.pi/8)*[u*k*U,v*k*U]+[0,(v-.085)*k*U]) for q,u,v in ((0,.115,.13),(.22,.098,.105),(.46,.085,.085),(.56,.095,.085))],round=True,group='lion',thin=(1,)))
            B((sd*.21,.225,.565),(.120,.088,.105),10,5)
            for i in (-1.5,-.5,.5,1.5): B((sd*.21+i*.054,.195,.635-abs(i)*.012),(.034,.052,.055),6,4,**n2)
        # mane: three layers like a sunburst
        for i in range(16): a=i*2*np.pi/16+np.pi/2; L(a,.16,(.56+.05*(np.sin(a)<-.5))*s.u(.96,1.04),.205,.13,z=-.09,curl=.30*(1 if np.cos(a)<0 else -1),lift=.03,back=.06,mat='mane')
        for i in range(15): a=(i+.5)*2*np.pi/15+np.pi/2; L(a,.17,.475*s.u(.95,1.05),.180,.12,z=.01,curl=.36*(1 if np.cos(a)<0 else -1),lift=.045,back=.05,mat='mane',**n2)
        for i in range(14): a=i*2*np.pi/14+np.pi/2; L(a,.18,.375*s.u(.95,1.05),.145,.09,z=.085,curl=.40*(1 if np.cos(a)<=0 else -1),lift=.035,back=.03,mat='mane',**n2)
        s.face(O+H[2]*.115*k,H,k,2)
        for sd in (-1,1): e=O+(H[0]*sd*.265+H[1]*.285+H[2]*.09)*k; s.blob(e,H,np.array([.085,.085,.045])*k,9,4); s.blob(e+(H[2]*.030-H[1]*.010)*k,H,np.array([.052,.052,.022])*k,7,3,'mane',**n2)
        for x,l in ((0,.17),(-.05,.12),(.05,.12)): s.locks(O+(H[0]*x-H[1]*.245+H[2]*.20)*k,H,-np.pi/2,0.,l,.085,.06,curl=x*4,lift=.02,back=.02,k=k,mat='mane',**n2)                          # chin tuft
        T=[P(-.36,.40,-.30),P(-.425,.28,-.12),P(-.415,.20,.08),P(-.40,.195,.28),P(-.385,.20,.40)]; s.cable(T,.043*k,7,'carved',group='lion',dens=1.)
        s.blob(T[-1]+R[2]*.07*k,R,np.array([.062,.055,.115])*k,7,4,'mane'); s.locks(T[-1]+R[1]*.02,np.array([R[0],R[2],-R[1]])*[[1],[1],[-1]],np.pi/2,0.,.25,.11,.06,curl=.35,lift=.03,back=0.,k=k,mat='mane')
    # ---- tools
    def mallet(s,c,yaw,L=.30,lean=.0):
        """round mason's mallet lying or leaning"""
        c=np.asarray(c,float); d=D2(yaw)*np.cos(lean)+np.array([0,np.sin(lean),0]); s.tb(c,c+d*L,.045,.045,'honey',group='tool'); s.lathe(V3(c-d*.13),d,[(0,.055*U),(.01,.075*U),(.17*U,.095*U),(.18*U,.08*U)],7,'cboard',cap=(True,True),group='tool')
    def chisel(s,c,yaw,L=.26,lean=.0): c=np.asarray(c,float); d=D2(yaw)*np.cos(lean)+np.array([0,np.sin(lean),0]); s.tb(c,c+d*L,.035,.035,'iron',ch=0.,group='tool')
    def sled(s,c,yaw,L=1.0,W=.52,load=None):
        c=np.asarray(c,float); R=rotY(yaw); f=R[2]; r=R[0]
        for sd in (-1,1):
            q=c+r*sd*W/2; s.tb(q-f*L*.5+Y*.06,q+f*L*.36+Y*.06,.10,.12,'crane',capch=.006); s.tb(q+f*L*.34+Y*.055,q+f*L*.56+Y*.24,.10,.11,'crane',up=Y,capch=.012)
        for i in range(4): p=c+f*(-.40+.25*i)*L+Y*.145; s.tb(p-r*(W/2+.07),p+r*(W/2+.07),.17,.055,'cboard',capch=.005)
        s.tb(c+f*L*.53+Y*.20-r*(W/2+.06),c+f*L*.53+Y*.20+r*(W/2+.06),.07,.07,'cboard',capch=.006)
        if load:
            w,h,d=load; o=c-f*.06*L+Y*.17; s.rawblock(o,(w,h,d),yaw)
            for z in (-.16,.16): e=o+f*z*d*1.4; s.cable([e-r*(W/2+.03)-Y*.04,e-r*(w/2+.02)+Y*h*.9,e-r*(w/2-.05)+Y*(h+.022),e+r*(w/2-.05)+Y*(h+.022),e+r*(w/2+.02)+Y*h*.9,e+r*(W/2+.03)-Y*.04],.026,5)
    # ---- column and piers
    def column(s,c,r=.23,drums=(.40,.38),top=.36,raw=True):
        """fluted drums on a base, the last one still rough"""
        c=np.asarray(c,float); s.block(c-[0,.03,0],(r*2.9,.17,r*2.9),.0,'lime',ch=.03,group='column'); y=.14; s.lathe(V3(c+[0,y,0]),Y,[(0,r*1.24*U),(.035*U,r*1.36*U),(.075*U,r*1.36*U),(.11*U,r*1.18*U),(.13*U,r*1.1*U)],14,'carved',group='column'); y+=.12; n=11
        for h in drums:
            a=np.arange(n*2)*np.pi/n; q=np.stack([np.cos(a),np.sin(a)],1)*np.where(np.arange(n*2)%2,.86,1.)[:,None]*r*U; s.add(loft(s.mat('carved'),V3(c+[s.r(.008),y,s.r(.008)]),frame(Y),[(0,q),(h*U,q*.985)],0.,capch=(.006,.006),group='column',puff=.05)); y+=h
        if raw: s.log_like(c+[.02,y,.0],r*1.20,top); y+=top
        return y
    def log_like(s,c,r,h,n=9,ax=None,mat='raw'):
        """rough stone drum standing on c, or lying along ax"""
        a=Y if ax is None else N(ax); j=1+(s.rng.random((n,1))-.5)*.08; q=ngon(n,r*U,.3)*j; return s.add(loft(s.mat(mat),V3(c),frame(a),[(0,q),(h*U,q*s.u(.97,1.02))],0.,capch=(.020*U*1.4,.020*U*1.4),puff=.12,group='column'))
    def pier(s,x,z,H,a=.36,n=5,yaw=0.):
        """stout pier of single blocks with a wider foot and head"""
        s.block((x,-.1,z),(a*1.35,.28,a*1.35),yaw+s.r(.04),ch=.035,group='pier'); y=.18; h=(H-.18-.16)/n
        for i in range(n): k=a*(1-.03*i)*s.u(.96,1.05); s.block((x+s.r(.012),y+.004,z+s.r(.012)),(k,h-.008,k*s.u(.97,1.04)),yaw+s.r(.05),ch=.030,jit=.006,group='pier'); y+=h
        s.block((x,y+.003,z),(a*1.28,.155,a*1.28),yaw+s.r(.03),ch=.035,group='pier'); return y+.16
    # ---- crane
    def treadwheel(s,c,ax,r=.68,w=.46,n=14):
        c=np.asarray(c,float); F=frame(ax); P=lambda q,l:[l*U*np.cos(q),l*U*np.sin(q)]; t=.055
        for sd in (-1,1):
            o=V3(c+F[0]*sd*w/2-F[0]*t/2)
            for i in range(n): a,b=(i+.02)*2*np.pi/n,(i+.98)*2*np.pi/n; j=s.r(.008); s.add(loft(s.mat('crane' if i%2 else 'cboard'),o,F,[(0,np.array([P(a,r-.13),P(a,r+j),P(b,r+j),P(b,r-.13)])),(t*U,np.array([P(a,r-.13),P(a,r+j),P(b,r+j),P(b,r-.13)]))],0.,capch=(.005,.005),group='wheel',dens=.8))
            for i in range(4):
                a=np.pi*(i+.25)/4; d=F[1]*np.cos(a)+F[2]*np.sin(a); s.tb(c+F[0]*sd*(w/2+.005*(i%2))-d*(r-.08),c+F[0]*sd*(w/2+.005*(i%2))+d*(r-.08),.085,.06,'crane',up=F[0],group='wheel',ch=0.)
        m=n*2
        for i in range(m): a=(i+.5)*2*np.pi/m; d=F[1]*np.cos(a)+F[2]*np.sin(a); s.tb(c+d*(r-.085)-F[0]*(w/2-.02),c+d*(r-.085)+F[0]*(w/2-.02),2*np.pi*r/m*.78,.04,'cboard',up=d,ch=0.,group='tread',dens=.7).tone*=s.u(.86,1.1)
