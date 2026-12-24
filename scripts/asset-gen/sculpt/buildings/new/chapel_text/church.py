"""Church parts, everything in TILES (1 = one map tile). Older kit parts are made inside 'with b.kit():' in model units (U per tile) and
scaled up afterwards; export() scales the finished building down for the bake, so that grain, wear and shading fit, and writes tiles again."""
import numpy as np
from .forge import *
from . import mats as M, far as FAR, bake as K
U=.58; k_=lambda x:np.asarray(x,float)*U
def rescale(parts,f):
    seen=set()
    for p in parts:
        p.edges=p.edges*f if len(p.edges) else p.edges
        for d in (0,1): p.tri[d]=[tuple((np.asarray(v[0])*f,v[1],np.asarray(v[2])*f,np.asarray(v[3])*f) for v in t[:3])+(t[3],) for t in p.tri[d]]
        if id(p.info) in seen: continue
        seen.add(id(p.info))
        for q in ('len','x0','x1','w','h','cy','cz','v0','v1','r','H','h0'):
            if q in p.info: p.info[q]=p.info[q]*f
class _Kit:
    def __init__(s,b): s.b=b
    def __enter__(s): s.i=len(s.b.parts)
    def __exit__(s,*a): rescale(s.b.parts[s.i:],1/U)
def stained(amber=((255,214,92),(248,178,52)),green=((150,196,74),(88,150,58)),red=((222,84,40),(190,54,30)),lead=(58,46,40),pane=.062,mix_=(.62,.80)):
    """leaded glass: diamond panes, mostly amber, some green and red, brighter towards the middle"""
    pal=[A(*c) for c in (*amber,*green,*red)]
    def cell(L): a=(L[:,1]+L[:,2]*.8)/pane; b=(L[:,1]-L[:,2]*.8)/pane; e=np.minimum(np.abs(a-np.round(a)),np.abs(b-np.round(b))); return np.floor(a),np.floor(b),e
    def col(c):
        i,j,e=cell(c.L); h=np.modf(np.abs(np.sin(i*12.99+j*78.23+c.seed*.7))*43758.5)[0]; g=np.modf(h*37.7)[0]; q=np.where(h<mix_[0],0,np.where(h<mix_[1],2,4))+(g>.5); o=np.array(pal)[q.astype(int)]
        r=np.hypot((c.L[:,1]-c.info['cy'])/max(c.info['w'],1e-6)*1.3,(c.L[:,2]-c.info['cz'])/max(c.info['h'],1e-6)); o=o*(1.12-.35*M.ss(.1,.75,r))[:,None]; return mix(o,A(*lead),M.ss(.13,.06,e)*.8)
    return M.Mat(col,None,None,0.,.01,(.80,.62,.42),.35)
from .mats import A,mix
def rosette(n=8):
    """round window: golden sun in the middle, petals in amber and red, green rim"""
    def col(c):
        x,y=c.L[:,1]-c.info['cy'],c.L[:,2]-c.info['cz']; r=np.hypot(x,y)/max(c.info['w'],1e-6)*2; t=(np.arctan2(y,x)/2/np.pi*n)%1; i=np.floor(np.arctan2(y,x)/2/np.pi*n)%2; w=np.abs(t-.5)*2
        o=np.where((i>0)[:,None],A(250,172,44),A(204,58,24)); o=np.where((w>1.02-.9*np.clip((r-.30)/.42,0,1)*np.clip((.80-r)/.12+.25,0,1))[:,None]&(r>.30)[:,None],A(255,204,84),o); o=np.where((r>.76)[:,None],np.where((w>.5)[:,None],A(84,146,46),A(240,156,40)),o); o=np.where((r<.30)[:,None],A(255,220,96),o)
        l=np.exp(-((r-.30)/.03)**2)+np.exp(-((r-.76)/.03)**2)+np.exp(-((1-w)*np.maximum(r,.2)/.10)**2)*(r>.3); return mix(o*(1.08-.18*r)[:,None],A(62,48,40),np.clip(l,0,1)*.75)
    return M.Mat(col,None,None,0.,.01,(.80,.62,.42),.3)
STONE=((188,174,150),(172,157,134),(202,187,161),(180,164,139)); SL,SD=(232,218,190),(112,97,80)
class CB(SB):
    def __init__(s,seed=1):
        super().__init__(seed); s.px=None; W=M.wood
        g=M.rubble(rh=.20*U,sw=.37*U,base=STONE,light=SL,dark=SD,joint=(122,104,84),j=.22,jw=.0046); g.st=.66; g.light=A(*SL); g.wear=.4; g.w=.010
        sl=M.slate(tones=((152,159,160),(138,146,149),(168,174,173),(126,134,138),(146,152,153),(160,162,156)),light=(218,222,217),dark=(88,96,102),brown=(150,145,116)); sl.cav=A(.52,.54,.58); sl.st=.62; sl.wear=1.
        s.m.update(mas=g,stone=M.stone(STONE,SL,SD),trim=M.stone(((214,200,174),(202,187,160),(224,211,186)),(244,234,210),(140,122,98)),field=M.stone(((160,145,126),(144,130,113),(174,158,136),(150,140,126)),(212,196,170),(94,80,68)),slate=sl,tile=sl,deck=M.flat((128,133,136)),
            lead=M.flat((150,155,157),.15),stained=stained(),stainedr=stained(mix_=(.40,.55)),stainedg=stained(mix_=(.42,.82)),rose=rosette(),gold=M.bronze((230,164,48),(156,96,26),(255,226,126)),plaster=M.plaster((240,224,190),(206,174,126),(251,240,212)),night=M.flat((52,42,38)),soil=M.flat((96,64,40)),wax=M.flat((248,238,206),.06,(.75,.65,.5)),
            page=M.flat((248,240,216),.06,(.7,.6,.5)),cloth2=M.cloth((206,72,40),(150,42,24)))
        for q,v in (('stone',.7),('trim',.62),('field',.74)): s.m[q].st=v
    def kit(s): return _Kit(s)
    def proxy(s,*a,**k):                                                      # far level: plain box
        s.px.box(*a,**{**dict(ch=0.),**k})
    def pbox(s,x0,x1,y0,y1,z0,z1,g=.03): s.px.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0+2*g,y1-y0,z1-z0+2*g),'stone',ch=0.)
    # ---- walls
    def face(s,w,poly,mat='mas',d=0.,t=.03,**k): return s.slab(w,poly,d-t,d,mat,**{**dict(group='wall'),**k})
    def walls(s,x0,x1,z0,z1,y0,y1,mat='mas',gab={},skip='',px=True):
        """four painted walls; gab = {'S': ridge height} makes a gable. Returns the planes; u runs left to right seen from outside"""
        W=dict(S=Wall((x0,0,z1),(1,0,0)),E=Wall((x1,0,z1),(0,0,-1)),N=Wall((x1,0,z0),(-1,0,0)),W=Wall((x0,0,z0),(0,0,1))); s.W=W
        for n,w in W.items():
            L=(x1-x0) if n in 'SN' else (z1-z0); g=gab.get(n)
            if n in skip: continue
            q=[[0,y0],[L,y0],[L,y1]]+([[L/2,g]] if g else [])+[[0,y1]]; s.face(w,q,mat)
            if px: s.px.slab(w,q,-.02,.035,'stone')
        return W
    def blocks(s,w,u0,u1,v0,v1,size=.36,proud=.04,mat='stone',gap=.014,d0=-.02,cc=.018,skip=(),**k):
        """one course of real blocks on a wall; skip = [(u0,u1)] left free"""
        fr=[(u0,u1)]
        for a,b in skip: fr=[q for x,y in fr for q in ((x,min(y,a)),(max(x,b),y)) if q[1]-q[0]>.06]
        for a,b in fr:
            n=max(1,round((b-a)/size)); ws=np.array([s.u(.75,1.25) for _ in range(n)]); ws*=(b-a)/ws.sum(); x=a
            for e in ws: j=lambda:s.r(.008); s.slab(w,[[x+gap/2+j(),v0+gap/2],[x+e-gap/2+j(),v0+gap/2],[x+e-gap/2+j(),v1-gap/2+j()],[x+gap/2+j(),v1-gap/2+j()]],d0,proud+s.r(.010),mat,capch=cc,puff=.15,**{**dict(group='stone'),**k}); x+=e
    def quoins(s,x,z,sx,sz,y0,y1,h=.20,every=1,mat='stone',big=.35,small=.20,proud=.035,ph=0,cx=9.,cc=.018):
        """corner blocks; sx, sz = outward signs"""
        n=round((y1-y0)/h); h=(y1-y0)/n
        for r in range(0,n,every):
            a,d=(big,small) if (r//every+ph)%2 else (small,big); a*=s.u(.92,1.08); d*=s.u(.92,1.08); a=min(a,cx); p=proud+s.u(0,.012)
            s.box((x+sx*(p-a/2),y0+h*(r+.5),z+sz*(p-d/2)),(a,h-.012,d),mat,ch=.022,capch=cc,puff=.13,jit=.004,group='stone')
    def scatter(s,w,pts,mat='stone',proud=.03):
        """single blocks standing out of the painted courses: (u,v,width)"""
        for u,v,a in pts: s.slab(w,[[u-a/2,v+.007],[u+a/2,v+.007],[u+a/2,v+.193],[u-a/2,v+.193]],-.02,proud+s.r(.006),mat,capch=.018,puff=.15,group='stone')
    def band(s,x0,x1,z0,z1,y,h=.10,out=.06,mat='trim',skip=''):
        """moulding round a square shaft"""
        for n,a,b in (('S',(x0-out,z1),(x1+out,z1)),('E',(x1,z1+out),(x1,z0-out)),('N',(x1+out,z0),(x0-out,z0)),('W',(x0,z0-out),(x0,z1+out))):
            if n in skip: continue
            a,b=H_(a[0],y,a[1]),H_(b[0],y,b[1]); o=np.cross(N(b-a),Y); t=out+.05; s.beam(a+o*(out-t/2),b+o*(out-t/2),t,h,mat=mat,ch=.022,mid=False,wob=.4,group='band')
    # ---- windows and doors
    def pointed(s,u,v0,a,h,m=3,r=0.):
        """outline of a pointed opening (grown by r), counter-clockwise from the lower left; returns points and springing height"""
        vs=v0+h-.866*a; t=np.linspace(0,np.pi/3,m+1); R=a+r; mx=np.arccos(np.clip((a/2)/R,-1,1)); t=t/(np.pi/3)*mx; P=np.stack([u-a/2+R*np.cos(t),vs+R*np.sin(t)],1); return np.r_[[[u-a/2-r,v0],[u+a/2+r,v0]],P,(P[:-1]*[-1,1]+[2*u,0])[::-1]],vs
    def frame_(s,w,u,v0,a,h,fr=.10,proud=.055,d0=-.02,j=2,m=2,mat='trim',cc=.014,**k):
        """pointed stone frame: j jamb blocks and m arch stones on each side"""
        q,vs=s.pointed(u,v0,a,h,m); o,_=s.pointed(u,v0,a,h,m,fr); n=len(q); g=.006
        for sd in (1,-1):
            f=lambda p:[u+sd*(p[0]-u),p[1]]; I=[q[2+i] for i in range(m+1)]; O=[o[2+i] for i in range(m+1)]
            for i in range(m): s.slab(w,[f(I[i]+[0,g*(i==0)]),f(O[i]+[0,g*(i==0)]),f(O[i+1]),f(I[i+1])],d0,proud+s.r(.006),mat,capch=cc,puff=.12,**{**dict(group='frame'),**k})
            for i in range(j):
                y0,y1=v0+(vs-v0)*i/j,v0+(vs-v0)*(i+1)/j; e=fr*s.u(.95,1.25); s.slab(w,[f([u+a/2,y0+g]),f([u+a/2+e,y0+g]),f([u+a/2+e,y1-g]),f([u+a/2,y1-g])],d0,proud+s.r(.006),mat,capch=cc,puff=.12,**{**dict(group='frame'),**k})
        return q
    def lancet(s,w,u,v0,a=.35,h=.85,glass='stained',fr=.095,j=2,m=2,proud=.055,bar=True,sill=True,cc=.014):
        q=s.frame_(w,u,v0,a,h,fr,proud,j=j,m=m,cc=cc); s.slab(w,s.pointed(u,v0,a,h,2,.01)[0],-.01,.010,glass,group='win',dens=1.5)
        if bar: s.strip(w,(u,v0),(u,v0+h-.03),.028,.028,.03,'trim',ch=0.,mid=False,group='bar')
        if sill: s.strip(w,(u-a/2-fr-.03,v0-.035),(u+a/2+fr+.03,v0-.035),.075,proud+.045,.12,'trim',ch=.014,mid=False,group='sill')
    def louvre(s,w,u,v0,a,h,n=4,fr=.09,proud=.06,cc=.014):
        """sound opening of a belfry"""
        s.frame_(w,u,v0,a,h,fr,proud,j=1,m=2,cc=cc); s.slab(w,s.pointed(u,v0,a,h,2,.01)[0],-.01,.008,'night',group='win',dens=.6)
        for i in range(n):
            v=v0+(h-.10)*(i+.45)/n; vs=v0+h-.866*a; e=a/2 if v<vs else max(np.sqrt(max(a*a-(v-vs)**2,0))-a/2,.02); s.beam(w.at(u-e+.01,v,.025),w.at(u+e-.01,v,.025),.085,.022,up=N(Y+w.N*.9),mat='grey',ch=0.,mid=False,group='bar')
    def door(s,w,u,v0,a=.5,h=1.0,planks=4,double=False,d=.012):
        q,vs=s.pointed(u,v0,a,h,3); s.slab(w,q,-.03,d-.016,'night',group='wall',dens=.5)
        for i in range(planks): p=clip(clip(q,(-1,0),-(u-a/2+a*i/planks+.006)),(1,0),u-a/2+a*(i+1)/planks-.006); s.slab(w,p,-.02,d+s.r(.003),'board',capch=.009,grain='v',group='door')
        for t in (.16,.56):
            for a0,a1 in (((-.46,-.06),(.06,.46)) if double else ((-.46,.34),)): s.strip(w,(u+a*a0,v0+h*t),(u+a*a1,v0+h*t),.045,d+.016,.03,'iron',ch=0.,mid=False,group='bar')
        s.lathe(w.at(u+(.10 if double else .30)*a,v0+h*.42,d),w.N,[(0,.035),(.02,.035),(.03,.012)],6,'gold',group='bar')
    def rosewin(s,w,u,v,r,n=8,t=.12,proud=.075,spokes=True,ring=12):
        """round window with a ring of real stones and stone tracery"""
        a=np.arange(16)*2*np.pi/16; s.slab(w,np.stack([u+(r+.01)*np.cos(a),v+(r+.01)*np.sin(a)],1),-.01,.012,'rose',group='win',dens=2.)
        for i in range(ring): x,y=(i+.03)*2*np.pi/ring,(i+.97)*2*np.pi/ring; f=lambda q,l:[u+l*np.cos(q),v+l*np.sin(q)]; e=t*s.u(.92,1.08); s.slab(w,[f(x,r),f(x,r+e),f(y,r+e),f(y,r)],-.02,proud+s.r(.008),'trim',capch=.014,puff=.12,group='frame')
        if spokes:
            for i in range(n): x=(i)*2*np.pi/n; f=lambda l:(u+l*np.cos(x),v+l*np.sin(x)); s.strip(w,f(r*.30),f(r),.024,.030,.03,'iron',ch=0.,mid=False,group='bar')
            s.lathe(w.at(u,v,.012),w.N,[(0,r*.36),(.022,r*.34),(.022,r*.25)],8,'gold',group='bar')
    # ---- emblem and metal
    def sun(s,c,n,r=.12,rays=8,t=.03,up=Y):
        """sun disc: gold boss with pointed rays"""
        c=np.asarray(c,float); F=frame(n,up); s.lathe(c-F[0]*t*.5,F[0],[(-.004,r*.50),(0,r*.56),(t,r*.52),(t*1.5,.004)],10,'gold',group='gold'); s.lathe(c+F[0]*t*.5,-F[0],[(0,r*.56),(t*.5,.004)],10,'gold',group='gold')
        for i in range(rays): a=(i)*2*np.pi/rays; d=F[1]*np.sin(a)+F[2]*np.cos(a); e=np.cross(F[0],d); w=r*.19; l=r*(1.08 if i%2==0 else .92); s.add(loft(s.mat('gold'),c-F[0]*t*.4,np.array([F[0],d,e]),[(0,np.array([[r*.52,-w],[l,0],[r*.52,w]])),(t*.8,np.array([[r*.52,-w],[l,0],[r*.52,w]]))],0.,group='gold'))
    def bell(s,c,r=.16,yoke=(1,0,0)):
        """bronze bell hanging from c, on a wooden yoke"""
        c=np.asarray(c,float); h=r*1.9; s.lathe(c-Y*h,Y,[(.02,r*.80),(0,r*.98),(.035,r*1.0),(h*.30,r*.74),(h*.66,r*.58),(h*.88,r*.46),(h,.01)],10,'gold',group='bell',thin=(3,)); s.lathe(c-Y*(h+.05),Y,[(0,.01),(.03,.035),(.07,.03)],6,'iron',group='bar'); a=N(yoke); s.beam(c-a*r*1.5+Y*.03,c+a*r*1.5+Y*.03,.075,.085,mat='board',ch=.012,mid=False,group='beam')
    def pole(s,c,H=.45,to=(.62,0,-.78)):
        with s.kit(): s.flag(k_(c),H*U,to,size=(.38*U,.24*U),r=.0115)
    # ---- roofs
    def slates(s,O,S,T,t1,s0,s1,tw=.43,vis=.25,over=0.,cuts=(),wild=1.7,yaw=.035,strips=4,deck=True):
        """slope of light slates; also makes the plain plane of the far level"""
        with s.kit():
            c=[(n,d*U) for n,d in cuts]; s.tiles(k_(O),S,T,t1=t1*U,rows=max(2,round((t1+over)/vis)),tw=tw*U,s0=s0*U,s1=s1*U,over=over*U,cuts=c,th=.026,wild=wild,yaw=yaw,mat='slate',lap=1.22,gap=.005)
            q=np.array([[s0+.02,.02-over],[s1-.02,.02-over],[s1-.02,t1],[s0+.02,t1]])*U; pq=np.array([[s0,-over],[s1,-over],[s1,t1],[s0,t1]])
            for n,d in cuts: q=clip(q,n,d*U); pq=clip(pq,n,d)
            if deck: s.deck(k_(O),S,T,q,strips,d=.03)
        R=np.array([np.cross(N(S),N(T)),N(S),N(T)]); lo,hi=pq[:,0].min(),pq[:,0].max()
        for i in range(strips): 
            q=clip(clip(pq,(-1,0),-(lo+(hi-lo)*i/strips)),(1,0),lo+(hi-lo)*(i+1)/strips)
            if len(q)>2: s.px.add(loft(s.px.mat('stone'),np.asarray(O,float),R,[(-.03,q),(.05,q)],0.,group='roof'))
    def gable_roof(s,xm,hw,z0,z1,E,R,over=.14,tw=.43,vis=.25,ridge=True,sides=(1,-1),wild=1.7,strips=4,top=0.,cut=None,yaw=.035):
        """ridge along z at xm over walls xm-hw..xm+hw (eaves height E, ridge R at the wall planes); z0,z1 = verges. cut = {side: [cuts]}"""
        H=R-E; tl=np.hypot(hw,H); co,si=hw/tl,H/tl
        for d in sides:
            O=H_(xm+d*hw,E,0); S=H_(0,0,-d); T=H_(-d*co,si,0); a,b=sorted((-d*z0,-d*z1)); s.slates(O,S,T,tl-.01-top,a,b,tw,vis,over/co,cuts=(cut or {}).get(d,()),wild=wild,strips=strips,yaw=yaw)
        if ridge: s.ridge_(H_(xm,R+.045,z1+.02),H_(xm,R+.045,z0-.02))
        return co,si
    def ridge_(s,a,b,w=.075,h=.075,seg=.34):
        with s.kit():
            i=len(s.parts); s.ridge(k_(a),k_(b),w=w*U,h=h*U,seg=seg*U,mat='slate',drop=.055*U)
            for p in s.parts[i:]: p.info.update(v0=-.2,v1=.4)
        a,b=np.asarray(a,float),np.asarray(b,float); s.px.beam(a,b,w*2,h*1.8,mat='stone',ch=0.,mid=False,wob=0)
    def spire(s,c,n,prof,vis=.27,tw=.42,ph=None,lift=.045,th=.04,cap=True,lod=True,rnd=True):
        """slated spire on n sides over the point c; prof = [(height, inner radius), ...] from the eaves to the tip"""
        c=np.asarray(c,float); hs,rs=np.array(prof,float).T; tot=np.hypot(np.diff(hs),np.diff(rs)).sum(); m=max(2,round(tot/vis)); l=np.r_[0,np.cumsum(np.hypot(np.diff(hs),np.diff(rs)))]; at=lambda q:(np.interp(q,l,hs),np.interp(q,l,rs)); tn=np.tan(np.pi/n)
        for r in range(m):
            q0,q1=tot*r/m,min(tot*(r+1.28)/m,tot-.02); (y0,r0),(y1,r1)=at(q0),at(q1)
            for i in range(n):
                a=2*np.pi*i/n; o=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a)); O=c+o*r0+Y*y0; T=N(o*(r1-r0)+Y*(y1-y0)); L=np.hypot(r1-r0,y1-y0); nn=np.cross(u,T); hh=nn@o; w0,w1=(r0+(lift+th*.55)*hh)*tn,(r1+th*.55*hh+.004)*tn; k=max(1,round(2*r0*tn/tw)); f=np.linspace(-1,1,k+1)
                if k>1: f[1:-1]+=[s.r(.10)+(.5/k if r%2 else -.5/k)*(1 if k<3 else .8) for _ in range(k-1)]
                for x0,x1 in zip(f[:-1],f[1:]):
                    g=.007; e=s.r(.018); q=np.array([[x0*w0+g*(x0>-1),e],[x1*w0-g*(x1<1),e+s.r(.012)],[x1*w1-g*.5*(x1<1),L],[x0*w1+g*.5*(x0>-1),L]]); 
                    if q[2,0]-q[3,0]<.012: q=np.array([q[0],q[1],[(x0+x1)/2*w1,L]])
                    ll=lift*s.u(.85,1.2); t=s.add(loft(s.mat('slate'),O,np.array([nn,u,T]),[(0,q),(th,q)],0.,capch=(0,.011),puff=.12,cap=(False,True),group='tile',dens0=.5,warp=lambda V,O=O,T=T,L=L,nn=nn,ll=ll:V+nn*(ll*np.clip(1-((V-O)@T)/L,0,1.1))[...,None])); t.info=dict(v0=0.,v1=L*.9)
        fr=1/np.cos(np.pi/n); s.add(loft(s.mat('deck'),c,frame(Y,(1,0,0)),[(h,ngon(n,max(r-.004,.004)*fr,np.pi/2+np.pi/n)) for h,r in zip(hs,rs)],0.,cap=(True,False),group='deck',dens=.2)); s.px.add(loft(s.px.mat('stone'),c,frame(Y,(1,0,0)),[(h,ngon(n,(r+.045)*fr,np.pi/2+np.pi/n)) for h,r in zip(hs,rs)],0.,cap=(False,True),group='roof'))
        if cap: s.lathe(c+Y*(hs[-1]-.20),Y,[(0,.10),(.03,.115),(.06,.085),(.22,.045),(.25,.004)],8,'lead' if cap is True else cap,group='gold')
    def pinnacle(s,c,w=.14,h=.30,H=.34,mat='trim'):
        """small stone turret with a pointed top"""
        c=np.asarray(c,float); s.box(c+Y*h/2,(w,h,w),mat,ch=.018,capch=0.,group='pin'); q=lambda k:rect(w*k,w*k); s.add(loft(s.mat(mat),c+Y*h,frame(Y),[(0,q(1.32)),(.05,q(1.32)),(.075,q(.95)),(H,q(.10))],0.,capch=(0.,0.),group='pin'))
    # ---- buttresses
    def buttress(s,x,z,sd,out,w,y0,H,cap=.30,ax='x',mat='mas',blocks=True):
        """stepped wall buttress on a side wall (x = wall plane, sd = outward sign) with a slated slope"""
        for (o,a,b) in ((out,y0,H*.55),(out*.62,H*.55,H)):
            xa,xb=sorted((x-sd*.02,x+sd*o)); W=dict(E=Wall((x+sd*o,0,z+sd*w/2),(0,0,-sd)),S=Wall((xa,0,z+w/2),(1,0,0)),N=Wall((xb,0,z-w/2),(-1,0,0)))
            for n,w_ in W.items(): s.face(w_,[[0,a],[w if n=='E' else xb-xa,a],[w if n=='E' else xb-xa,b],[0,b]],mat)
            s.px.box((x+sd*o/2,(a+b)/2,z),(o,b-a,w+.02),'stone',ch=0.); up=out*.38 if o==out else out*.62; xo=x+sd*(o+.05); xi=x+sd*(o-up if o==out else 0.); rise=cap*.55 if o==out else cap
            p=H_(xo,b-.01,z); q=H_(xi,b+rise,z); s.beam(p,q,w+.10,.075,mat='slate',ch=.016,capch=.012,mid=False,wob=.5,group='cap').info.update(v0=-.3,v1=.6)
        if blocks:
            for i,y in enumerate(np.arange(max(y0,0.),H-.1,.4)): o=out if y<H*.55-.1 else out*.62; s.box((x+sd*(o+.025-.10),y+.10,z),(.2,.185,w+.05),'stone',ch=.02,capch=.016,puff=.12,jit=.004,group='stone')
    # ---- yard
    def lectern(s,c,yaw=0.,h=.40):
        """wooden desk with an open book; the reader stands on the side the top leans to (yaw)"""
        c=np.asarray(c,float); R=rotY(-yaw); f=H_(np.sin(yaw),0,np.cos(yaw)); u=H_(np.cos(yaw),0,-np.sin(yaw))
        for d in (u,f): s.beam(c-d*.17+Y*.03,c+d*.17+Y*.03,.075,.06,mat='beam',ch=.012,mid=False,capch=.01,group='prop')
        s.beam(c+Y*.03,c+Y*(h-.02),.10,.10,up=f,mat='beam',ch=.02,mid=False,group='prop'); t=N(-f*.88+Y*.47); n=N(np.cross(u,t)); n=n if n[1]>0 else -n; m=c+Y*h
        s.beam(m-t*.16,m+t*.16,.40,.04,up=n,mat='board',ch=.01,capch=.01,mid=False,group='prop'); s.beam(m-t*.15-u*.2+n*.03,m-t*.15+u*.2+n*.03,.03,.04,up=n,mat='beam',ch=0.,mid=False,group='prop')
        s.beam(m-t*.105+n*.030,m+t*.13+n*.030,.35,.025,up=n,mat='cloth2',ch=0.,mid=False,group='prop',dens=1.3)
        for sd in (-1,1): a=N(n+u*sd*.22); s.beam(m-t*.09+u*sd*.082+n*.055,m+t*.115+u*sd*.082+n*.055,.155,.035,up=a,mat='page',ch=0.,mid=False,group='prop',dens=1.3)
    def candles(s,c,r=.17,h=.40,n=5):
        """iron candle stand: tripod foot, round tray, candles burning"""
        c=np.asarray(c,float)
        for i in range(3): a=i*2*np.pi/3+.5; s.beam(c+H_(np.sin(a)*.18,.015,np.cos(a)*.18),c+Y*.14,.045,.04,mat='iron',ch=0.,mid=False,group='prop')
        s.lathe(c+Y*.10,Y,[(0,.03),(h*.35,.035),(h*.40,.06),(h*.45,.035),(h-.10,.03)],7,'iron2',group='prop'); s.lathe(c+Y*h,Y,[(-.05,.05),(0,r),(.035,r*1.04),(.035,r*.93),(.012,r*.90),(.012,.004)],11,'gold',group='prop')
        for i in range(n):
            a=i*2*np.pi/(n-1); q=c+Y*(h+.01)+(H_(np.sin(a),0,np.cos(a))*r*.62 if i<n-1 else 0); H=s.u(.13,.19)+(.10 if i==n-1 else 0); s.lathe(q,Y,[(0,.036),(H,.032),(H+.004,.004)],6,'wax',group='prop'); s.add(loft(s.mat('flame'),q+Y*(H+.002),frame(Y),[(0,ngon(5,.012)),(.03,ngon(5,.027)),(.10,ngon(5,.003))],round=True,cap=(False,False),group='flame',dens=1.2)); 
        s.lights.append((c+Y*(h+.25),.55,(255,176,70)))
    def herbs_bed(s,x0,x1,z0,z1,h=.20,cl=(4,2),t=.13):
        """raised bed: chunky stones round dark soil, clumps of herbs, some in flower"""
        for w,L in ((Wall((x0,0,z1),(1,0,0)),x1-x0),(Wall((x1,0,z1),(0,0,-1)),z1-z0),(Wall((x1,0,z0),(-1,0,0)),x1-x0),(Wall((x0,0,z0),(0,0,1)),z1-z0)):
            n=max(1,round((L-t)/.32)); ws=np.array([s.u(.8,1.2) for _ in range(n)]); ws*=(L-t)/ws.sum(); x=t
            for e in ws: s.box(w.at(x+e/2,h/2-.03,-t/2+s.r(.012)),(e-.012,h+.06+s.r(.02),t),'field',R=np.array([w.U,Y,w.N]),ch=.024,puff=.15,jit=.008,group='prop'); x+=e
        s.box(((x0+x1)/2,h*.62,(z0+z1)/2),(x1-x0-t,.06,z1-z0-t),'soil',ch=0.,group='prop'); st=np.where(np.arange(10)%2,1.25,.70)[:,None]
        for i in range(cl[0]):
            for j in range(cl[1]):
                q=H_(x0+t+(x1-x0-2*t)*(i+.5)/cl[0]+s.r(.02),h*.72,z0+t+(z1-z0-2*t)*(j+.5)/cl[1]+s.r(.02)); r=s.u(.075,.095); H=s.u(.13,.20); a=N(Y+H_(s.r(.25),0,s.r(.25))); s.add(loft(s.mat('leaf' if (i+j)%3 else 'herb'),q,frame(a),[(0,ngon(10,r*.8,i)*st),(H*.5,ngon(10,r*1.15,i)*st),(H,ngon(10,r*.35,i)*st)],round=True,cap=(False,True),group='leaf'))
                if (i+j)%2==0:
                    for v in range(3): b=q+a*H*s.u(.75,1.05)+H_(s.r(.06),0,s.r(.06)); s.add(loft(s.mat('white' if i%2 else 'gold'),b,frame(Y),[(0,ngon(5,.012)),(.02,ngon(5,.026)),(.03,ngon(5,.004))],round=True,cap=(False,False),group='leaf',lod1=False))
def lean(b,parts,f): b.settle(f,parts)
def export(b,G,name,keep,quick=False,**k):
    """centre on the plot, scale to model units, bake, write in tiles"""
    b.G=G; P=np.concatenate([p.arr(0)[0].reshape(-1,3) for p in b.parts]); lo,hi=P.min(0),P.max(0); m=(lo+hi)/2; off=H_(-m[0],0,-m[2]); b.off=off; print(name,'extent',(hi-lo).round(3),'top',hi[1].round(3),'shift',off.round(3))
    b.settle(lambda V:V+off); b.settle(lambda V:V+off,b.px.parts); b.lights=[((np.asarray(p)+off)*U,r*U,c) for p,r,c in b.lights]; rescale(b.parts,U); rescale(b.px.parts,U)
    w0=K.write; 
    def w(out,n,S,uv,TX,**m): return w0(out,n,{**S,'P':S['P']/U},uv,TX,**m)
    K.write=FAR.K.write=w; 
    try: FAR.export(b,G*U,name,name,b.px.parts,keep,quick=quick,low=.0,lights=b.lights,**k)
    finally: K.write=w0
    return off

class CC(CB):
    def apse(s,x,z,R,y0,y1,H,win=(.6,.7,.28),n=8,mat='mas'):
        """half-round choir at the back (looking to -z) with its own pointed roof"""
        hl=R*np.tan(np.pi/n)
        for i in range(n):
            a=2*np.pi*i/n; o=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a))
            if o[2]>.05: continue
            w=Wall(H_(x,0,z)+o*R-u*hl,u); s.face(w,[[0,y0],[2*hl,y0],[2*hl,y1],[0,y1]],mat); s.blocks(w,0,2*hl,y0,.20,size=.4,proud=.05); s.beam(w.at(-.02,y1-.03,.02),w.at(2*hl+.02,y1-.03,.02),.10,.09,mat='trim',ch=.018,mid=False,wob=.3,group='band')
            if win and o[2]<-.5: s.lancet(w,hl,win[0],win[2],win[1],j=1,m=2,fr=.07,sill=True)
        s.spire((x,y1,z),n,[(0,R+.07),(H*.2,R*.74),(H,.03)],vis=.25)
    def flyer(s,z,sd,w=.20,x0=1.07,x1=1.32,xw=.5,H=2.05,rise=.66):
        """pier with a pinnacle and a half arch over to the high wall"""
        a,b=sorted((sd*x0,sd*x1)); W=s.walls(a,b,z-w/2,z+w/2,-.1,H,px=False,skip=''); s.px.box((sd*(x0+x1)/2,H/2,z),(x1-x0,H,w),'stone',ch=0.)
        for y,h,o in ((.0,.26,.05),(1.05,.10,.035)): s.box(((a+b)/2,y+h/2-.03*(y<.1),z),(b-a+2*o,h,w+2*o),'trim' if y else 'stone',ch=.022,puff=.12,group='pier')
        s.pinnacle(((a+b)/2,H,z),.20,.20,.44); f=lambda t:(x0-(x0-xw)*t,H+.02+rise*t,1.52+.86*(1-(1-t)**1.7)); T=np.linspace(0,1,5)
        for t0,t1 in zip(T[:-1],T[1:]):
            xa,ta,ba=f(t0); xb,tb,bb=f(t1); q=np.array([[sd*xa,ba],[sd*xb,bb],[sd*xb,tb],[sd*xa,ta]]); s.slab(Wall((0,0,z),(1,0,0)),q,-w*.42,w*.42,'trim',group='fly',lod2=True).__dict__.update()
            p=s.parts[-1]; r=s.slab(Wall((0,0,z),(-1,0,0)),q*[-1,1],-w*.42,w*.42,'trim',group='fly')
        s.beam((sd*x0,H+.04,z),(sd*xw,H+.04+rise,z),w*1.12,.07,mat='trim',ch=.014,mid=False,group='fly')
    def coping(s,x,hw,z,E,R,over=.10,w=.14,h=.10,mat='trim',foot=True):
        for sd in (-1,1): s.beam((x,R+.11,z),(x+sd*(hw+over),E-(R-E)/hw*over+.11,z),w,h,mat=mat,ch=.018,capch=.01,mid=False,wob=.4,group='band')
