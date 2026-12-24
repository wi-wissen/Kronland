"""Clay pit parts: open polar surfaces (pit wall, terraces, spoil, turf), ragged rims, round-pole hoists, plank ramps, baskets, barrow,
treadwheel, shingle hoods. PB = LB with these methods."""
import numpy as np
from .lab import *
from . import mats as M
from .mats import A,vn,fbm,ss,mix,Mat
R_=np.array([.766,0,-.643]); T_=np.array([.643,0,.766])                                     # screen right / towards the viewer at yaw 40
def S(a,b,y=0.): return R_*a+T_*b+Y*y
# ---------------------------------------------------------------- materials
def clay(depth=.4,cells=True,humus=True,base=(206,114,48),dark=(142,70,27),light=(238,162,88),wetc=(96,42,16),wet0=.36,wet1=.92,su=.092,sv=.150):
    """dug clay: long spade cuts on the walls, trodden terraces, wet and shiny towards the bottom, thin dark topsoil under the turf"""
    def cell(c,L):
        k=L[:,0]/su+1.1*(vn(L*[1,0,0],(6.5,1,1),c.seed+2)-.5)+.75*(vn(L,(9,10,1),c.seed)-.5); i=np.floor(k); x=k-i-.5; H=lambda a,b:np.modf(np.abs(np.sin((i+7)*a+(b+3)*78.233+c.seed*.37))*437.5)[0]
        w=L[:,1]/sv*(.65+.9*H(12.9898,0))+H(39.35,1)*3+.16*(2*x)**2+.35*(vn(L,(16,5,1),c.seed+4)-.5); j=np.floor(w); return x,w-j,H(17.13,j),H(29.7,j+5)
    def col(c):
        q=c.P; n=len(q); d=-q[:,1]/(depth or 1.); fl=ss(.62,.90,c.N[:,1]); no=fbm(q,(9,9,9),41); w=ss(wet0,wet1,d+.26*(no-.5)) if depth else np.zeros(n)
        o=np.tile(A(*base),(n,1)); st=vn(np.stack([q[:,0]*2,q[:,1]*24+1.6*vn(q,(3,1,3),5),q[:,2]*2],1),1.,9); o=mix(o,A(*light),ss(.55,.78,st)*.62*(1-fl)); o=mix(o,A(*dark),ss(.48,.24,st)*.66*(1-fl))
        o=mix(o,A(*dark),ss(.50,.82,fbm(q,(6,6,6),13))*.34); o=mix(o,A(*light),ss(.52,.8,fbm(q,(8,8,8),57))*.30); g=np.zeros(n); k=(1-fl)
        if cells:
            x,y,r,r2=cell(c,c.L); vis=ss(.30,.55,fbm(q,(6,6,6),23)); k=k*(.15+.85*vis); o=o*(1+k*(.20*(r-.5)-.26*x+.12*(y-.5)))[:,None]; e=np.minimum((.5-np.abs(x)),(1-y)*1.7); o=mix(o,A(*dark)*.80,ss(.10,.0,e)*k*(.12+.50*r2)); g=np.exp(-((y-.07)/.045)**2)*k*ss(.3,.7,r)+np.exp(-((x+.36)/.05)**2)*k*ss(.55,.8,r2)*.7; o=mix(o,A(*light),np.clip(g,0,1)*.60)
        tr=np.stack([c.L[:,0]*7,c.L[:,1]*26,0*c.L[:,0]],1); o=mix(o,A(*light),fl*(.22+.36*ss(.35,.8,vn(tr,1.,3)))*(1-w)); o=mix(o,A(*dark),fl*(ss(.60,.85,fbm(q,(22,1,22),8))*.38+ss(.80,.86,vn(q,(48,1,48),12))*.35))
        o=mix(o,A(*wetc)*(1+.30*(fbm(q,(12,12,12),4)-.5))[:,None],w*.84); s2=ss(.48,.72,fbm(q,(8,8,8),22)); s1=vn(np.stack([c.L[:,0]*11,c.L[:,1]*30,0*c.L[:,0]],1),1.,21); up=ss(-.2,.9,c.N@A(.35,.62,.70)); s3=vn(np.stack([c.L[:,0]*9,c.L[:,1]*21,0*c.L[:,0]],1),1.,31)+.35*(vn(q,(30,30,30),32)-.5); o=mix(o,A(214,128,74),w*s2*up*.45); o=mix(o,A(240,170,112),w*ss(.66,.72,s3)*ss(.25,.6,s2+.3*up)*(.25+.75*up)*.55); gl=ss(.60,.84,s1)*s2*up; o=mix(o,A(236,162,106),w*np.clip(gl*.50+np.clip(g,0,1)*.45*s2,0,.7))
        if humus: t=-q[:,1]-.026-.030*vn(q,(15,2,15),6); m=ss(.012,-.006,t)*(1-fl*.4); o=mix(o,A(94,62,32)*(1+.5*(vn(q,(60,60,60),7)-.5))[:,None],m*.92); o=mix(o,A(176,128,76),m*ss(.80,.88,vn(q,(75,16,75),17))*.8)
        return o
    def rel(c,L):
        z=.007*(fbm(L,(22,22,1),c.seed)-.5)+.004*(vn(L,(60,60,1),c.seed+3)-.5)
        if cells: x,y,r,r2=cell(c,L); fl=ss(.62,.90,c.N[:,1]); z=z+(1-fl)*(.016*np.abs(2*x)**1.8+.010*y+.005*r)
        return z
    return Mat(col,rel,None,0.,.01,(.64,.42,.24),.80)
def spoil(base=(206,112,54),dark=(146,72,32),light=(236,158,92),rim=(134,92,48)):
    """spilled clay round the rim: crumbly, browner towards the ragged outside (L[2] = 0 inside .. 1 outside)"""
    def col(c):
        q=c.P; o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.46,.74,fbm(q,(15,1,15),2))*.6); o=mix(o,A(*light),ss(.56,.78,vn(q,(30,1,30),3))*.55); o=mix(o,A(*dark)*.8,ss(.76,.86,vn(q,(48,1,48),5))*.6); return mix(o,A(*rim),ss(.45,1.,c.L[:,2]+.4*(vn(q,(24,1,24),6)-.5))*.75)
    return Mat(col,lambda c,L:.010*(fbm(L,(30,30,1),2)-.5)+.006*vn(L,(60,60,1),4),None,0.,.01,(.62,.40,.24),.8)
def turf(base=(108,148,52),dark=(66,102,30),light=(156,186,78),earth=(98,64,34)):
    """sod hanging over the edge: L[2] = 0 on the meadow .. 1 at the torn lower end"""
    def col(c):
        q=c.P; b=vn(np.stack([c.L[:,0]*95,c.L[:,1]*13],1)@np.eye(2,3),1.,3); o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.45,.75,b)*.7); o=mix(o,A(*light),ss(.55,.85,vn(q,(34,20,34),8))*.6); return mix(o,A(*earth),ss(.74,.98,c.L[:,2]+.30*(b-.5)))
    return Mat(col,lambda c,L:.007*(vn(np.stack([L[:,0]*95,L[:,1]*13,0*L[:,0]],1),1.,3)-.5),None,0.,.01,(.5,.52,.3),.7)
def puddle(deep=(62,32,16),mid=(112,58,26),shine=(244,214,168)):
    """brown water: dark, sky light as one soft field at the far side, thin glints and a wet bright shore"""
    def col(c):
        q=c.P; r=c.L[:,2]; no=vn(q,(16,1,16),2); o=mix(np.tile(A(*deep),(len(q),1)),A(*mid),ss(.55,1.,r+.2*(no-.5))); a=(q-c.info['c'])@R_/c.info['r']; b=(q-c.info['c'])@T_/c.info['r']
        f=ss(-.02,-.62,b+.35*a*a+.16*np.sin(a*3.1+1))*ss(.98,.80,r); o=mix(o,A(*shine),f*.52); l=np.exp(-((b-.22-.10*np.sin(a*5))/.035)**2)*ss(.55,.2,np.abs(a+.12))+np.exp(-((b-.38-.08*np.sin(a*6+1))/.028)**2)*ss(.30,.1,np.abs(a-.22)); o=mix(o,A(*shine),np.clip(l,0,1)*.28); return mix(o,A(226,158,98),np.exp(-((r-.93-.04*(no-.5))/.028)**2)*.55)
    return Mat(col,None,None,0.,.01,(.7,.5,.35),.25)
def wicker(base=(190,142,78),dark=(104,66,30),light=(232,192,122)):
    def col(c): q=c.L; th=np.arctan2(q[:,2],q[:,1]); h=c.P[:,1]*85; j=np.floor(h); w=np.sin(th*9+np.pi*j); f=h-j; o=mix(np.tile(A(*base),(len(q),1)),A(*light),ss(.2,.9,w)*.55); o=mix(o,A(*dark),ss(-.2,-.9,w)*.65); return mix(o,A(*dark),ss(.30,.05,np.minimum(f,1-f))*.7)
    return Mat(col,None,A(*light),.4,.005,(.5,.38,.26),.8)
def silver(base=((166,152,130),(148,134,114),(180,166,142),(134,120,100),(158,140,114)),light=(214,200,172),dark=(98,86,74)):
    """weathered wooden shingle: grey with a warm tint, grain up the slope"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*base[int(r.integers(len(base)))])*(1+.10*(r.random()-.5)); q=c.L; o=np.tile(b,(len(q),1)); a=vn(q,(8,75,5),c.seed+1); o=mix(o,A(*dark),ss(.54,.82,a)*.55); o=mix(o,A(*light),ss(.55,.85,vn(q,(8,52,4),c.seed+2))*.45); v=ss(0,1,(q[:,2]-c.info['v0'])/max(c.info['v1']-c.info['v0'],1e-6)); o=mix(o,A(*light),(1-v)**2*.25); o=mix(o,A(*dark),ss(.42,1.,v)*.50); return mix(o,A(134,112,74),ss(.55,.8,fbm(c.P,(7,7,7),5))*.30)
    return Mat(col,lambda c,L:.005*(vn(L,(8,75,5),c.seed+1)-.5)*-1,A(*light),.85,.009,(.60,.50,.40),.62)
# ---------------------------------------------------------------- outline
def outline(ctrl,n,c0,seed=1,amp=(.020,.012)):
    """closed smooth curve through control points (x,z), sampled at n equal angles round c0, with torn bites"""
    P=np.array(ctrl,float); m=len(P); t=np.linspace(0,1,24,endpoint=False)[:,None]; C=np.concatenate([.5*(2*P[i]+(P[(i+1)%m]-P[i-1])*t+(2*P[i-1]-5*P[i]+4*P[(i+1)%m]-P[(i+2)%m])*t*t+(3*P[i]-P[i-1]-3*P[(i+1)%m]+P[(i+2)%m])*t**3) for i in range(m)])
    d=C-c0; a=np.arctan2(d[:,1],d[:,0]); r=np.hypot(d[:,0],d[:,1]); o=np.argsort(a); a,r=a[o],r[o]; g=np.random.default_rng(seed); th=np.arange(n)*2*np.pi/n; rr=np.interp(th,np.r_[a-2*np.pi,a,a+2*np.pi],np.r_[r,r,r]); 
    k=np.arange(n); s1=np.interp(k/2.7,np.arange(n),g.random(n)*2-1); s2=g.random(n)*2-1; w=np.minimum(1,np.minimum(k,n-k)/3.); rr=rr+amp[0]*s1*w+amp[1]*s2
    return th,np.asarray(c0)+np.stack([np.cos(th),np.sin(th)],1)*rr[:,None]
class PB(LB):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood
        s.m.update(clay=clay(cells=False,humus=False,depth=0),spoil=spoil(),turf=turf(),wicker=wicker(),silver=silver(),
            log=M.log((142,90,50),(88,50,24),(196,140,84)),ridgewood=s.m['ridge'],rope=M.wood((206,164,100),(140,98,50),(240,206,142),wear=.4),tar=W((92,58,34),(58,34,18),(146,98,58)),
            block=clay(0,False,False,(198,104,50),(140,68,32),(236,156,94)),wetc=clay(1e-3,False,False,wet0=-9,wet1=-8))
        s.m['log'].st=.8; s.m['block'].light=A(244,178,116); s.m['block'].wear=.8; s.m['block'].w=.008
    # ---- open surfaces
    def grid(s,V,L3,mat,bands,closed=True,sect=1,group='pit',crease=.55,step1=2,drop1=(),planar=(),**k):
        """V n*m*3, rows along the rim, columns outside -> inside, seen from above. bands = [(j0,j1)] share a chart (planar = numbers of flat bands).
        The coarse level uses every step1-th row and leaves out the columns drop1"""
        p=s.add(Part(s.mat(mat),group=group,clean=True,**k)); n,m=V.shape[:2]; I0=np.arange(n); per=n if closed else n-1; arc=np.r_[np.zeros((1,m)),np.cumsum(np.linalg.norm(np.roll(V,-1,0)-V,axis=2),0)]; prof=np.c_[np.zeros(n),np.cumsum(np.linalg.norm(np.diff(V,axis=1),axis=2),1)]
        mid=[int((a+b)//2) for a,b in bands]
        for d in (0,1):
            rows=[i for i in range(0,per+1,1 if d==0 else step1)]; 
            if rows[-1]!=per: rows.append(per)
            cols=[j for j in range(m) if d==0 or j not in drop1]; F=[]
            for a,b in zip(rows[:-1],rows[1:]):
                for u,v in zip(cols[:-1],cols[1:]):
                    q=((a,u),(a,v),(b,v),(b,u)); F+=[(q[0],q[1],q[2],u,a),(q[0],q[2],q[3],u,a)]
            pt=lambda i:V[i[0]%n,i[1]]; fn=[]; ar=[]
            for f in F: c=np.cross(pt(f[1])-pt(f[0]),pt(f[2])-pt(f[0])); l=np.linalg.norm(c); fn.append(c/(l+1e-12)); ar.append(l)
            by={}
            for t,f in enumerate(F):
                if ar[t]<1e-7: continue
                for i in range(3): by.setdefault(tuple(np.round(pt(f[i]),6)),[]).append(t)
            for t,f in enumerate(F):
                if ar[t]<1e-7: s_=None; continue
                b=next(x for x,(u,v) in enumerate(bands) if u<=f[3]<v); se=int(f[4]*sect/per) if b not in planar else 0; out=[]
                for i in range(3):
                    x=pt(f[i]); nn=N(sum(fn[g]*ar[g] for g in by[tuple(np.round(x,6))] if fn[g]@fn[t]>crease)); a,j=f[i]; U=np.array([x[0],x[2]]) if b in planar else np.array([arc[a,mid[b]],prof[a%n,j]]); out.append((x,nn,np.array([arc[a,mid[b]],prof[a%n,j],L3[a%n,j]]),U))
                p.tri[d].append((out[0],out[1],out[2],10+b*16+se))
        return p
    def pit(s,th,O,c0,rings,depth,water=None,seed=1,drop1=(),jit=.012,wetmat=None,bands=None,planar=(),sect=5):
        """O = rim polygon; rings = [(f, y, centre xz, jitter share, tilt)] from the rim to the bottom; last ring closes at its centre"""
        g=np.random.default_rng(seed); n=len(O); c0=np.asarray(c0,float); ext=O+N(O-c0)*.055; V=[np.c_[ext[:,0],np.full(n,-.014),ext[:,1]],np.c_[O[:,0],np.full(n,-.002),O[:,1]]]
        for f,y,c,j,tl in rings:
            sm=np.convolve(np.r_[g.random(n),0,0,0,0]*0+np.r_[(q:=g.random(n)*2-1),q[:4]],[.25,.5,.25],'same')[:n]; P=np.asarray(c)+(O-c0)*f; P=P+N(P-c)*(jit*j*(.7*q+.6*sm))[:,None]; V.append(np.c_[P[:,0],y+.35*jit*j*sm+(P-c)@np.asarray(tl,float),P[:,1]])
        c=np.asarray(rings[-1][2]); V.append(np.tile([c[0],rings[-1][1],c[1]],(n,1))); V=np.stack(V,1); m=V.shape[1]; s.V=V
        return s.grid(V,np.zeros((n,m)),clay(depth) if wetmat is None else wetmat,bands or [(0,m-1)],sect=sect,drop1=drop1,planar=planar)
    def at(s,t,j,d=0.):
        """point of the pit surface: turn t, ring j, moved outwards by d"""
        V=s.V; n=len(V); x=(t%1)*n; i=int(x); f=x-i; p=V[i%n,j]*(1-f)+V[(i+1)%n,j]*f; o=p-V[:,j].mean(0); o[1]=0; return p+N(o)*d
    def rimat(s,O,t):
        """point on the rim polygon, t in turns (0..1), and its outward normal"""
        n=len(O); x=(t%1)*n; i=int(x); f=x-i; p=O[i%n]*(1-f)+O[(i+1)%n]*f; d=O[(i+2)%n]-O[i-1]; return p,N([d[1],-d[0]])
    def ring_t(s,O,c0,a,b):
        """turn number of the rim point that lies from c0 in the direction (a right, b towards the viewer)"""
        v=S(a,b); return (np.arctan2(v[2],v[0])/2/np.pi)%1
    def apron(s,O,t0,t1,w,h=.026,seg=.045,mat='spoil',inn=.014,**k):
        """ragged tongue of spilled clay from turn t0 to t1, width w"""
        L=np.linalg.norm(np.roll(O,-1,0)-O,axis=1).sum()*(t1-t0); m=max(5,int(L/seg)); V=[]; Q=[]; nz=np.interp(np.arange(m+1)/2.3,np.arange(m+2),s.rng.random(m+2)); n2=s.rng.random(m+1)
        for i in range(m+1):
            t=i/m; p,o=s.rimat(O,t0+(t1-t0)*t); e=np.sin(np.pi*np.clip(t,.04,.96))**.6; z=w*e*(.30+.80*nz[i]+.42*(n2[i]-.4))+.012; hh=h*e*s.u(.7,1.2); c=lambda d,y:np.array([p[0]+o[0]*d,y,p[1]+o[1]*d])
            V.append([c(z,-.003),c(z*.55,hh*.62),c(.016,hh),c(-inn*e,-.002),c(.010,-.060)]); Q.append([1.,.62,.2,0.,0.])
        V=np.array(V)[:]; return s.grid(V,np.array(Q),mat,[(0,4)],closed=False,group='apron',crease=.2,step1=2,drop1=(1,),**k)
    def sod(s,O,t0,t1,drop=.05,over=.018,seg=.030,**k):
        """turf that has lost its ground and hangs over the edge, torn into tufts"""
        L=np.linalg.norm(np.roll(O,-1,0)-O,axis=1).sum()*(t1-t0); m=max(4,int(L/seg)); V=[]; Q=[]
        for i in range(m+1):
            t=i/m; p,o=s.rimat(O,t0+(t1-t0)*t); e=np.sin(np.pi*np.clip(t,.06,.94))**.5; c=lambda d,y:np.array([p[0]+o[0]*d,y,p[1]+o[1]*d]); V.append([c(.040*e*s.u(.6,1.4),-.003),c(.008*e,.013*e),c(-over*e,.003),c(-over*e*(1.2 if i%2 else .85),-.012-drop*e*(s.u(.9,1.3) if i%2 else s.u(.2,.45)))]); Q.append([0,.2,.55,1.])
        return s.grid(np.array(V),np.array(Q),'turf',[(0,3)],closed=False,group='turf',crease=.2,step1=2,drop1=(1,),**k)
    def clod(s,c,r=.018,mat='spoil',sq=.75,n=5,**k):
        c=np.asarray(c,float); q=ngon(n,r,s.u(0,6))*(1+(s.rng.random((n,1))-.5)*.5); p=s.add(loft(s.mat(mat),c-Y*.004,frame(Y),[(0,q),(r*sq*1.0+.004,q*.62+[s.r(r*.15),s.r(r*.15)])],0.,round=True,puff=.25,cap=(False,True),group='clod',clean=True,**k)); return p
    def lump(s,c,r=.05,h=.05,mat='clay',n=8,**k):
        """rounded heap of clay"""
        c=np.asarray(c,float); k.setdefault('thin',(1,)); q=ngon(n,1.,s.u(0,6))*(1+(s.rng.random((n,1))-.5)*.28); return s.add(loft(s.mat(mat),c,frame(Y),[(0,q*r),(h*.55,q*r*.80),(h,q*r*.34)],0.,round=True,puff=.25,cap=(False,True),group='lump',clean=True,**k))
    def pud(s,c,r,mat=None,n=16,sq=(1.15,.85)):
        c=np.asarray(c,float); th=np.arange(n)*2*np.pi/n; nn_=s.rng.random(n); rr=r*(1+(nn_+np.roll(nn_,1)+np.roll(nn_,2)-1.5)*.16); V=np.stack([np.stack([c+R_*(np.cos(-t)*q*f*sq[0])+T_*(np.sin(-t)*q*f*sq[1])*-1 for f in (1.,.55,0.)]) for t,q in zip(th,rr)]); V=V[::-1] if np.cross(V[0,1]-V[0,0],V[1,0]-V[0,0])[1]<0 else V
        p=s.grid(V,np.tile([1.,.55,0.],(n,1)),puddle(),[(0,2)],planar=(0,),group='pud',step1=2,drop1=(1,)); p.info=dict(c=c,r=r); return p
    # ---- timber
    def pole(s,a,b,r=.028,n=7,mat='log',mid=True,**k): return s.log(a,b,r,n,mat=None,mid=mid,**k) if 0 else s.log(a,b,r,n,.010,mid=mid,bev=.2,**{'group':'pole2',**k})
    def lash(s,c,ax,r,w=.05,n=8,turns=3):
        """rope wound round crossing poles"""
        c=np.asarray(c,float); ax=N(ax); d=w/turns; pr=[]
        for i in range(turns): x=-w/2+i*d; pr+=[(x+.001,r*.93),(x+d*.5,r*1.06)]
        s.lathe(c,ax,[(-w/2,r*.7)]+pr+[(w/2,r*.7)],n,'rope',group='lash',thin=tuple(range(1,len(pr)+1,2)))
    def cord(s,a,b,r=.0075,n=5,**k):
        a,b=np.asarray(a,float),np.asarray(b,float); return s.add(loft(s.mat('rope'),a,frame(b-a),[(0,ngon(n,r)),(np.linalg.norm(b-a),ngon(n,r))],0.,round=True,cap=(False,False),group='cord',**k))
    def bucket(s,c,r=.052,H=.085,load=True,handle=True,lean=None,dens=1.2):
        """stave bucket with hoops, clay heaped in it; c = middle of the bottom; returns the top of the handle"""
        c=np.asarray(c,float); s.lathe(c,Y,[(0,r*.4),(.002,r*.80),(H,r),(H,r*.86),(H*.62,r*.80)],9,'board',group='tub',round=False,dens=dens)
        for y,k in ((.18,.845),(.76,.965)): s.lathe(c+Y*H*y,Y,[(0,r*(k+.01)),(.0,r*(k+.075)),(H*.13,r*(k+.10)),(H*.13,r*k)],9,'iron',group='band',lod2=False)
        if load: s.lump(c+Y*H*.72,r*.86,H*.62,n=7)
        t=c+Y*(H+r*1.25)
        if handle:
            for sd in (-1,1): s.beam(c+Y*H*.86+R_*sd*r*.98,t+R_*sd*r*.10,.012,.012,up=T_,mat='iron',ch=0.,mid=False,group='tub')
            s.lathe(t-Y*.004,T_,[(-.012,.004),(-.012,.014),(.012,.014),(.012,.004)],6,'iron',group='band',lod2=False)
        return t
    def basket(s,c,r=.060,H=.075,load=.055,n=9,**k):
        c=np.asarray(c,float); s.lathe(c,Y,[(0,r*.80),(H*.55,r*.98),(H,r*1.0),(H+.008,r*.94),(H*.7,r*.80)],n,'wicker',group='basket',thin=(1,4),**k); s.lathe(c+Y*(H-.006),Y,[(-.004,r*.98),(.004,r*1.10),(.012,r*1.02),(.010,r*.86)],n,'rope',group='basket2',lod2=False)
        if load: s.lump(c+Y*H*.62,r*.84,load+H*.38,n=7)
    def spade(s,tip,d,L=.26,side=None):
        """spade stuck in the ground: tip, direction of the handle"""
        tip=np.asarray(tip,float); d=N(d); side=N(np.cross(d,[.3,0,.9])) if side is None else N(side-d*(side@d)); n=np.cross(side,d); q=np.array([[0,-.034],[.075,-.036],[.09,-.012],[.09,.012],[.075,.036],[0,.034],[-.0,0]]); F=np.array([n,d,side]); s.add(loft(s.mat('steel'),tip-n*.005,F,[(0,q[:6]),(.010,q[:6])],0.,capch=(.003,.003),group='tool',dens=1.3))
        s.beam(tip+d*.055,tip+d*L,.019,.017,up=side,mat='honey',capch=.003,mid=False,group='tool'); s.beam(tip+d*L-side*.034,tip+d*L+side*.034,.020,.020,up=d,mat='honey',capch=.004,mid=False,group='tool')
    def ladder(s,a,b,w=.115,rungs=5,t=.024,side=None):
        a,b=np.asarray(a,float),np.asarray(b,float); d=N(b-a); side=N(np.cross(d,Y)) if side is None else N(side-d*(side@d)); n=np.cross(side,d)
        for sd in (-1,1): s.beam(a+side*sd*w*.52,b+side*sd*w*(.44+s.r(.03))+d*s.r(.02),t,t,up=n,mat='honey',capch=.004,group='ladder')
        L=np.linalg.norm(b-a)
        for i in range(rungs): x=L*(i+.6)/rungs; c=a+d*x; k=side*w*.62; s.beam(c-k+d*s.r(.006)+n*.008,c+k+d*s.r(.006)+n*.008,.020,.018,up=n,mat='board',ch=.003,mid=False,group='ladder')
    def ramp(s,a,b,w=.17,n=None,t=.018,cleats=True,ends=True):
        """gangway: long planks side by side on cross bearers, cleats to tread on"""
        a,b=np.asarray(a,float),np.asarray(b,float); d=N(b-a); sd=N(np.cross(d,Y)); u=np.cross(sd,d); L=np.linalg.norm(b-a); m=n or 3; pw=w/m
        for i in range(m): o=sd*(i-(m-1)/2)*pw; s.beam(a+o+d*s.r(.022)-d*.01,b+o+d*s.r(.022)+d*.01,pw*.93,t,up=u,mat='sawn' if i%2 else 'honey',ch=.004,capch=.003,group='ramp')
        for f in (.14,.86): s.beam(a+d*L*f-sd*w*.60-u*(t*1.3),a+d*L*f+sd*w*.60-u*(t*1.3),.040,.034,up=u,mat='beam',mid=False,group='ramp')
        if cleats:
            k=max(2,int(L/.10))
            for i in range(k): c=a+d*L*(i+.5)/k+u*(t*.5+.005); s.beam(c-sd*w*.43,c+sd*w*.43,.014,.012,up=u,mat='board',ch=0.,mid=False,group='cleat',lod2=False)
    def barrow(s,c,yaw=0.,load=True,k=1.):
        """wooden wheelbarrow, wheel in front (direction yaw from +x)"""
        c=np.asarray(c,float); R=rotY(yaw); P=lambda x,y,z:c+(R[0]*x+Y*y+R[2]*z)*k
        s.wheel(P(.155,.062,0),R[2],.062*k,.026*k,.018*k,8,2,hub=.016*k)
        for sd in (-1,1): s.beam(P(.175,.064,sd*.030),P(-.215,.120,sd*.082),.022*k,.022*k,mat='beam',capch=.004,mid=False,group='barrow'); s.beam(P(-.075,-.002,sd*.070),P(-.055,.100,sd*.060),.022*k,.022*k,up=R[0],mat='beam',mid=False,group='barrow')
        q=lambda x0,x1,w0,w1:np.array([[-w0,x0],[w0,x0],[w1,x1],[-w1,x1]])*k                       # tray, wider at the top
        s.add(loft(s.mat('board'),P(0,.092,0),np.array([Y,R[2],R[0]]),[(0,q(-.085,.075,.055,.040)),(.075*k,q(-.120,.115,.088,.070))],.006,capch=(0,.004),group='barrow'))
        if load: s.lump(P(-.005,.155,0),.080*k,.062*k,n=8)
    def treadwheel(s,c,ax,r=.30,w=.17,n=14,rim=.036,spokes=3,treads=True):
        """big walking wheel: two felloe rings, spokes, tread boards between them"""
        c=np.asarray(c,float); F=frame(ax)
        for sd in (-1,1):
            o=c+F[0]*sd*(w/2)
            for i in range(n):
                a,b=(i+.015)*2*np.pi/n,(i+.985)*2*np.pi/n; P=lambda q,l:[l*np.cos(q),l*np.sin(q)]; j=s.r(.003); q=np.array([P(a,r-rim),P(a,r+j),P(b,r+j),P(b,r-rim)]); s.add(loft(s.mat('board' if i%2 else 'honey'),o-F[0]*.015,F,[(0,q),(.030,q)],0.,capch=(.004,.004),group='wheel'))
            for i in range(spokes): a=np.pi*(i+.5)/spokes; d=F[1]*np.cos(a)+F[2]*np.sin(a); s.beam(o-d*(r-rim*.6),o+d*(r-rim*.6),.036,.026,up=F[0],mat='beam',mid=False,group='wheel')
        if treads:
            for i in range(n): a=(i+.5)*2*np.pi/n; d=F[1]*np.cos(a)+F[2]*np.sin(a); t=np.cross(F[0],d); p=c+d*(r-rim*.55); s.beam(p-F[0]*(w/2-.012),p+F[0]*(w/2-.012),.082,.014,up=d,mat='plank',ch=0.,mid=False,group='tread')
    def hood(s,c,along,L,half,tan,rows=3,tw=.095,over=.0,mat='silver',th=.016,wild=1.6,knob=.062):
        """small saddle roof of split shingles: c = middle of the ridge, along = ridge direction, half = half width"""
        c=np.asarray(c,float); a=N(along); o=np.cross(a,Y); co=1/np.hypot(1,tan); si=tan*co; tl=half/co
        for sd in (-1,1):
            up=N(-o*sd*co+Y*si); O=c+o*sd*half-Y*half*tan; St=N(np.cross(up,N(o*sd*si+Y*co))); s.tiles(O,St,up,t1=tl-.004,rows=rows,s0=-L/2,s1=L/2,tw=tw,th=th,mat=mat,wild=wild,over=over,lap=1.28,gap=.004)
            s.hoods=getattr(s,'hoods',[])+[(O,St,up,L,tl,th)]
            nn=np.cross(St,up); s.add(loft(s.mat('tar'),O-nn*.014,np.array([nn,St,up]),[(0,np.array([[-L/2+.012,.006],[L/2-.012,.006],[L/2-.012,tl],[-L/2+.012,tl]])),(.012,np.array([[-L/2+.012,.006],[L/2-.012,.006],[L/2-.012,tl],[-L/2+.012,tl]]))],0.,group='deckw'))
        s.beam(c-a*(L/2+.02)+Y*.012,c+a*(L/2+.02)+Y*.012,knob*.8,knob*.6,mat='ridgewood',capch=.008,group='ridge2')
    def bricks_(s,c,yaw,nx=3,ny=3,nz=1,size=(.070,.036,.046),miss=0,mat='block',jit=.05):
        """stack of raw clay blocks"""
        c=np.asarray(c,float); a,h,d=size
        for y in range(ny):
            for x in range(nx-(y%2 if miss>1 else 0)):
                for z in range(nz):
                    if y==ny-1 and x>=nx-miss: continue
                    R=rotY(yaw+s.r(jit)); B=rotY(yaw); s.box(c+B[0]*((x-(nx-1)/2)*(a+.007)+(y%2)*.012)+B[2]*((z-(nz-1)/2)*(d+.007))+Y*(h*(y+.5)),(a,h-.003,d),mat,R=np.array([R[0],Y,R[2]]),ch=.0,capch=(0,.006),puff=.16,jit=.003,group='block')
