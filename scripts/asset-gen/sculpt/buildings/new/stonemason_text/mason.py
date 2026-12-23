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
            log=M.log((140,92,54),(88,52,28),(188,136,86)),crane=M.worn(W((134,80,38),(84,46,20),(212,146,82)),k=.40),cboard=M.worn(W((168,112,58),(116,70,32),(226,172,104)),k=.35),nose=M.flat((132,112,96)))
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
    def lion(s,c,yaw,k=1.,stage=2):
        c=np.asarray(c,float); R=np.array([rotY(yaw)[0],[0,1.,0],D2(yaw)]); P=lambda x,y,z:c+(R[0]*x+R[1]*y+R[2]*z)*k; n2=dict(lod2=False); B=lambda p,r,n=8,m=5,mat='carved',**o:s.blob(P(*p),R,np.array(r)*k,n,m,mat,**o)
        bx=lambda p,z,mat='raw',**o:s.block(P(*p),np.array(z)*k,yaw,mat,**{'group':'lblock','ch':.05,'jit':.02,**o})
        hy,hz=(.76,.26) if stage==2 else (.72,.30)
        def tuft(a,r0,r1,z,w,mat,t=.13,**o):
            d=R[0]*np.cos(a)+R[1]*np.sin(a); e=np.cross(R[2],d); o=V3(P(0,hy,z)); q=lambda f:np.array([[-w*f/2,-t/2],[w*f/2,-t/2],[w*f*.42,t/2],[-w*f*.42,t/2]])*U*k; return s.add(loft(s.mat(mat),o,np.array([d,e,np.cross(d,e)]),[(r0*k*U,q(.95)),((r0*.35+r1*.65)*k*U,q(1.12)),(r1*k*U,q(.30))],0.,capch=(0,.008),puff=.15,cap=(False,True),group='lion',**{'lod2':z<hz}))
        if stage==1:
            bx((0,-.03,-.14),(.78,.84,.66)); bx((0,0,.34),(.70,.30,.34),ch=.04)
            for i in range(9): tuft(i*2*np.pi/9+np.pi/2,.10,.48,hz-.02,.30,'raw',.22)
            bx((0,hy-.21,hz+.14),(.40,.40,.24),'lime',ch=.06,jit=.012); bx((0,hy-.20,hz+.27),(.28,.18,.18),'lime',ch=.04,jit=.01)
            for sd in (-1,1): bx((sd*.19,hy+.14,hz+.08),(.13,.13,.12),'lime',ch=.03,jit=.01); s.lathe(V3(P(sd*.105,hy+.015,hz+.262)),R[2],[(0,.040*U*k),(.012*U,.036*U*k),(.015*U,.002)],6,'nose',group='lion',round=False); s.cable([P(sd*.05,hy+.075,hz+.285),P(sd*.11,hy+.095,hz+.285),P(sd*.165,hy+.065,hz+.272)],.016,4,'nose',group='lion',lod2=False)
            bx((0,hy-.115,hz+.355),(.13,.09,.05),'nose',ch=.02,jit=0)
            return
        bx((0,-.02,.07),(.78,.17,1.28),'lime',ch=.03,jit=.012); bx((0,.14,-.32),(.76,.78,.50),ch=.07,jit=.03)
        B((0,.50,-.02),(.33,.34,.30),10,5); B((0,.42,.16),(.25,.27,.20),8,4)
        for sd in (-1,1):
            s.beam(V3(P(sd*.20,.245,-.04)),V3(P(sd*.20,.225,.52)),.17*k*U,.17*k*U,up=R[1],mat='carved',ch=.05*k*U,mid=False,wob=.3,capch=.02*U,group='lion'); 
            for i in (-1,0,1): B((sd*.20+i*.064,.195,.605),(.046,.058,.070),6,4,**n2)
            B((sd*.20,.235,.55),(.105,.088,.095),7,4)
        for i in range(11): tuft(i*2*np.pi/11+np.pi/2,.12,.45,hz-.07,.27,'carved',.16)
        for i in range(9): tuft(i*2*np.pi/9+np.pi/2+.2,.10,.345,hz+.045,.24,'carved',.12)
        B((0,hy,hz+.09),(.235,.225,.17),10,5); B((0,hy-.085,hz+.235),(.075,.055,.06),6,3) if 0 else None
        for sd in (-1,1):
            B((sd*.068,hy-.075,hz+.235),(.088,.070,.075),7,4); B((sd*.215,hy+.225,hz+.06),(.090,.090,.055),7,4); B((sd*.095,hy+.055,hz+.236),(.031,.041,.022),6,4,'nose'); B((sd*.095,hy+.125,hz+.205),(.060,.028,.040),6,3,**n2)
            s.cable([P(0,hy-.120,hz+.292),P(sd*.035,hy-.146,hz+.294),P(sd*.085,hy-.146,hz+.286),P(sd*.135,hy-.112,hz+.258)],.010*k,4,'nose',group='lion',lod2=False)
        B((0,hy-.012,hz+.295),(.058,.040,.034),6,3,'nose'); B((0,hy-.165,hz+.205),(.085,.050,.065),7,3,**n2)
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
