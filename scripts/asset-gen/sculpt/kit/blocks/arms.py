"""arms and hands. All arms are built for his right side (x<0) in the resting pose and mirrored; a hand can also be built for one side."""
from .mats import *
from engine.figure import Part
class Arm:
    """upper = shoulder -> elbow, fore = elbow -> wrist as rows (|x|,row,z,radius) of the arm (with sleeve for upper), read off the sheet"""
    def __init__(s,upper=((134,425,-68,67),(172,452,-78,73),(214,500,-90,74),(250,560,-98,72)),fore=((250,562,-98,59),(266,590,-98,62),(292,632,-90,55),(322,690,-66,40)),axis=None):
        s.up,s.fo=np.array(upper,float),np.array(fore,float); s.U,s.Fo=spline(s.up,6),spline(s.fo,6); s.C=s.up[-1,:3]; s.AX=N(axis if axis is not None else s.fo[-1,:3]-s.up[-1,:3]); s.EX=N(np.cross([0,0,-1.],s.AX)); s.EZ=np.cross(s.EX,s.AX)
    def joints(s): return dict(shoulder=tuple(s.up[0,:3]),elbow=tuple((s.up[-1,:3]+s.fo[0,:3])/2),wrist=tuple(s.fo[-1,:3]))
    def loc(s,x,y,z):
        """t along the forearm from the elbow, u outwards, w to the front"""
        p=np.stack([np.abs(x)-s.C[0],y-s.C[1],z-s.C[2]],-1); return p@s.AX,p@s.EX,p@s.EZ
    def fore_d(s,x,y,z): return chain(np.abs(x),y,z,s.Fo)[0]
    def up_d(s,x,y,z): return chain(np.abs(x),y,z,s.U)[0]
    def uv(s,x,y,z): t,u,w=s.loc(x,y,z); return np.arctan2(w,u)*72,t
    # -------- short sleeve, rolled up above the elbow
    def rolled(s,r=(77,87),cut=-18,rolls=((-25,16,1,.05),(6,18,6,-.03)),inner=(64,74),fold=1.):
        """r = half axes of the roll, rolls = (t, half height, thickness, slope), cut = where the sleeve ends"""
        def f(x,y,z):
            d=s.up_d(x,y,z); t,u,w=s.loc(x,y,z); d=smax(d,t-cut,10); R=(r[0]+r[1])/2-10; g=np.arctan2(w,u)*R; d=d-fold*7*(wr(lambda g:folds(t+.45*g,g-.3*t,.030,.011,11),w,u,R)-.5)*ss(-135,-75,t)*ss(cut-4,cut-22,t); q=ell2(u,w,r[0],r[1],2.0)-3.5*fold*(wr(lambda g:folds(g,t+.2*g,.022,.02,17),w,u,R)-.5); c=None
            for a,h,k,m in rolls: b=a+u*m; e=smax(np.abs(t-b)-h,q+(((t-b)/h)**2)*4-k,16); c=e if c is None else smin(c,e,4)
            d=smin(d,c,5); return smax(d,-smax(ell2(u,w,inner[0],inner[1],2.0),8-t,4),8)
        return f
    def long(s,end=130,r1=46,fold=1.,cuff=None,flare=0.):
        """sleeve down to t=end along the forearm; radius r1 at the end, flare widens it"""
        L=np.linalg.norm(s.fo[-1,:3]-s.C)
        def f(x,y,z):
            t,u,w=s.loc(x,y,z); a=chain(np.abs(x),y,z,s.U)[0]; q=np.sqrt(u*u+w*w); R=np.interp(t,[-20,40,end],[s.up[-1,3],s.up[-1,3]*.93,r1+flare]); b=smax((q-R)*.96,np.maximum(-30-t,t-end),8); d=smin(a,b,26); d=smax(d,t-end,5)
            d=d-fold*7*(wr(lambda g:folds(t+.5*g,g-.3*t,.028,.010,11),w,u,66)-.5)*ss(-110,-40,t)*ss(end-6,40,t)-fold*4*(wr(lambda g:folds(t+.2*g,g,.05,.012,13),w,u,60)-.5)*ss(30,60,t)*ss(end-4,end-20,t); return smax(d,-smax(q-(r1+flare-9),end-26-t,4),5)
        return f
    def cut_body(s,f,torso,deep=62): return lambda P:torso.s(*P.T)>-deep
    def sleeve(s,f,torso=None,mat=None,name='sleeves',elbow=(-22,18,.10),deep=62,cape=None,**k):
        """cape = Cape over the shoulders: what it covers well is left out"""
        return Part(name,f,mat or linen(),s.uv,('arm',elbow),mirror=True,tri=k.pop('tri',820),dens=k.pop('dens',1.1),vox=1.3,keep=(lambda P:(torso.s(*P.T)>-deep if torso else True)&(~cape.covers(P) if cape else True)) if torso or cape else None,**k)
    def forearm(s,color=SKIN,name='forearms',red=(236,116,80),**k):
        a,b=s.fo[0,1]+25,s.fo[-1,1]-25; return Part(name,s.fore_d,skinmat(color),bind='forearm',mirror=True,tri=k.pop('tri',150),dens=.9,vox=1.4,color=lambda c,P:mix(c,A(red),ss(a,b,P[:,1])*.5),**k)
    def band(s,t0,t1,r0,r1,th=5,edge=2.,name='bracers',mat=None,ovals=1.,**k):
        """leather bracer / cuff around the forearm from t0 to t1, radii r0 -> r1"""
        ctr=lambda t:np.array([np.interp(t,s._T(),s.fo[:,i]) for i in range(3)])
        def f(x,y,z): t,_,_=s.loc(x,y,z); a=np.abs(x); c=ctr(t); q=np.sqrt((a-c[0])**2+(y-c[1])**2+(z-c[2])**2); m=np.maximum(t0-t,t-t1); return smax(np.abs(q-np.interp(t,[t0,t1],[r0,r1]))-th-edge*np.exp(-((m+4)/3)**2),m,4)
        return Part(name,f,mat or leather(s=9),s.uv,'forearm',mirror=True,tri=k.pop('tri',420),dens=1.1,vox=1.1,**k)
    def _T(s): return ((s.fo[:,:3]-s.C)@s.AX)
class Hand:
    """hand in its own system: origin wrist, a = towards the fingers, b = thumb side, c = palm side. k = size (1 = smith, about 0.8 for a woman),
    curl = 0 open .. 1 fist (one value or four), thumb = 0 spread .. 1 laid over the fingers, grip = radius of a tool: fingers close around it.
    wrist, along, palm: place and directions for the LEFT hand (x>0) in the resting pose; the right one is the mirror image."""
    PH=((46,27,20),(50,30,21),(47,28,20),(38,23,17)); OF=(31,10,-11,-30); KN=(74,79,75,66); R0=(17.5,18,17,15)
    def __init__(s,wrist=(330,706,-60),along=(.10,.98,.14),palm=(-.95,.1,.05),k=1.,curl=.12,thumb=.15,grip=None,spread=.06,slim=1.,name='hands',tcurl=None):
        s.w=np.array(wrist,float); s.k=k; s.ea=N(along); p=np.array(palm,float); s.ec=N(p-s.ea*(p@s.ea)); s.eb=np.cross(s.ec,s.ea); s.name=name
        if s.eb[2]<0 and False: s.eb=-s.eb
        s.eb=s.eb if s.eb[2]>0 else -s.eb                                       # the thumb side looks forward
        s.grip=grip; c=np.broadcast_to(np.array(curl,float),(4,)); s.slim=slim; s.F=[]
        for i in range(4):
            a,b=s.KN[i],s.OF[i]; L=s.PH[i]; q=[(8,b*.45,0,s.R0[i]*1.05),(a*.55,b*.8,-2,s.R0[i]*1.05),(a,b,-3,s.R0[i])]; g=c[i]; A_=np.radians([74*g+4,96*g+6,62*g+4]) ; an=0; P=np.array([a,b,-3.])
            for j in range(3): an+=A_[j]; P=P+L[j]*np.array([np.cos(an),spread*(1.5-i)*np.cos(an),np.sin(an)]); q.append((*P,s.R0[i]*(.95,.88,.78)[j]))
            s.F.append(np.array(q))
        t=thumb; k_=lambda a,b:tuple(np.array(a)*(1-t)+np.array(b)*t); s.T=np.array([(14,20,4,21),k_((38,42,12,20),(40,34,22,20)),k_((64,60,18,18),(66,34,44,18)),k_((88,68,22,15),(80,8,52,16))])
        rr=s.slim; [q.__setitem__((slice(None),3),q[:,3]*rr) for q in s.F]; s.T[:,3]*=rr
        if grip:                                                                 # grip axis along b: wrap the finger chains around a circle
            R=grip+s.R0[1]*rr*.9; cc=np.array([s.KN[1]-4,R+2.])
            for i in range(4):
                f=s.F[i]; b=s.OF[i]*.98; an=np.radians([-100,-35,35,105,160]); f[2:6]=0; pts=[(cc[0]+R*np.cos(v),b,cc[1]+R*np.sin(v)) for v in np.radians([-88,-15,62,140])]; f[2:6,:3]=pts; f[2:6,3]=s.R0[i]*rr*np.array([1,.97,.9,.8])
            s.T=np.array([(14,20,4,21*rr),(38,40,18,20*rr),(cc[0]-R*.75,s.OF[0]+13,cc[1]+R*.62,17.5*rr),(cc[0]+R*.45,s.OF[0]-2,cc[1]+R*1.0,15*rr)])
            s.c0=np.array([cc[0],0,cc[1]])
        else: s.c0=np.array([s.KN[1]-4,0,40.])
        s.Fs=[spline(q,4) for q in s.F]; s.Ts=spline(s.T,4)
    def grip_point(s): return s.w+s.k*(s.ea*s.c0[0]+s.eb*s.c0[1]+s.ec*s.c0[2])
    def grip_axis(s): return s.eb
    def loc(s,x,y,z): p=np.stack([np.abs(x)-s.w[0],y-s.w[1],z-s.w[2]],-1)/s.k; return p@s.ea,p@s.eb,p@s.ec
    def pt(s,q): return s.w+s.k*(s.ea*q[0]+s.eb*q[1]+s.ec*q[2])
    def f(s,x,y,z):
        a,b,c=s.loc(x,y,z); m=s.slim; w,_=chain(a,b*.86,c,[(-40,0,0,33*m),(6,0,0,31*m)]); d=smin(w,smax(ell(a,b,c,(44,1,1),(54,43*(m+1)/2,25)),-a-30,6),20); fd=None
        for q in s.Fs: g,_=chain(a,b,c,q); fd=g if fd is None else smin(fd,g,4)
        d=smin(d,fd,9); d=smin(d,ell(a,b,c,(30,22,13),(34,20,19)),12); t,_=chain(a,b,c,s.Ts); return smin(d,t,10)*s.k
    def nails(s):
        L=[]
        for q in s.F+[s.T]: e=q[-1,:3]; v=N(q[-1,:3]-q[-2,:3]); n=np.cross(v,[0,1.,0]) if q is not s.T else np.array([.2,.9,-.4]); n=N(n-v*(n@v)); n=n if n[2]<.3 or q is s.T else -n; L.append((e+n*q[-1,3]*.92+v*q[-1,3]*.15,q[-1,3]))
        return L
    def chains(s):
        """for the skeleton, his left hand, figure units: 4 fingers and the thumb (knuckle, joints, tip)"""
        P=lambda q:np.array([s.pt(r[:3]) for r in q]); return dict(fingers=[P(q[2:]) for q in s.F],thumb=P(s.T),curl=(s.eb,))
    def part(s,color=SKIN,red=(246,126,92),mat=None,bind='hand',mirror=True,**k):
        nl=s.nails()
        def col(c,P):
            a,b,q=s.loc(*P.T); tip=np.zeros(len(P))
            for f in s.F+[s.T]: tip=np.maximum(tip,np.exp(-((np.sqrt((a-f[-1,0])**2+(b-f[-1,1])**2+(q-f[-1,2])**2)/22)**2)))
            c=mix(c,A(red),tip*.5)
            for e,r in nl: m=np.sqrt((a-e[0])**2+(b-e[1])**2+(q-e[2])**2); c=mix(c,A((255,206,180)),ss(r*.72,r*.5,m)*.8)
            return c
        return Part(k.pop('name',s.name),s.f,mat or skinmat(color),bind=bind,mirror=mirror,tri=k.pop('tri',900),dens=1.2,vox=.9,color=col if mat is None else None,**k)
