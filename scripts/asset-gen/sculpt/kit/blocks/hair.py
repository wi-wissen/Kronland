"""longer hair: a combed volume (parting -> nape), single tapered locks, braids, pony tail, bun. Colours: HAIR, BLOND ... from head.py"""
import numba
from .head import *
class Locks:
    """tapered chains, each a list of (x,row,z,radius); flat = how much flatter towards the head (centre c)"""
    def __init__(s,L,n=6,flat=.6,c=(0,240,-20)):
        s.C=[]; s.flat=flat; c=np.array(c,float)
        for l in L:
            p=spline(np.array(l,float),n); t=np.gradient(p[:,:3],axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; o=p[:,:3]-c; o-=t*(o*t).sum(1,keepdims=True); o/=np.linalg.norm(o,axis=1,keepdims=True)+1e-9; s.C.append((p,o,np.cross(t,o),np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1))]))
    def __call__(s,x,y,z,full=False,k=2.):
        if not hasattr(s,'pk'):
            s.pk=(np.vstack([np.c_[p,o,b,l] for p,o,b,l in s.C]),np.cumsum([0]+[len(c[0]) for c in s.C]))
        sh=np.shape(x); D,A_,L_,I=_locks(np.ravel(x).astype(float),np.ravel(y).astype(float),np.ravel(z).astype(float),*s.pk,s.flat,k,full); return (D,A_,L_,I) if full else D.reshape(sh)
@numba.njit(cache=False,nogil=True)
def _locks(X,Y,Z,T,st,f,k,full):
    n=len(X); m=len(st)-1; D=np.full(n,40.); A_=np.zeros(n); L_=np.zeros(n); I=np.zeros(n,np.int64); bb=np.zeros((m,7))
    for i in range(m):
        t=T[st[i]:st[i+1]]; R=t[:,3].max(); bb[i,6]=R
        for c in range(3): bb[i,c]=t[:,c].min()-R-14; bb[i,3+c]=t[:,c].max()+R+14
    for q in range(n):
        x,y,z=X[q],Y[q],Z[q]
        for i in range(m):
            if not full and (x<bb[i,0] or y<bb[i,1] or z<bb[i,2] or x>bb[i,3] or y>bb[i,4] or z>bb[i,5]): continue
            best=1e9; ba=0.; bl=0.
            for j in range(st[i],st[i+1]-1):
                a=T[j]; e=T[j+1]; ux,uy,uz=e[0]-a[0],e[1]-a[1],e[2]-a[2]; dx,dy,dz=x-a[0],y-a[1],z-a[2]; t=(dx*ux+dy*uy+dz*uz)/(ux*ux+uy*uy+uz*uz+1e-12); t=min(max(t,0.),1.); dx-=t*ux; dy-=t*uy; dz-=t*uz; w=1-t
                v=dx*(a[4]*w+e[4]*t)+dy*(a[5]*w+e[5]*t)+dz*(a[6]*w+e[6]*t); u=dx*(a[7]*w+e[7]*t)+dy*(a[8]*w+e[8]*t)+dz*(a[9]*w+e[9]*t); g=max(dx*dx+dy*dy+dz*dz-u*u-v*v,0.)
                d=(np.sqrt(u*u+(v/f)**2+g)-(a[3]*w+e[3]*t))*(f+(1-f)*.5)
                if d<best: best=d; ba=np.arctan2(v/f,u); bl=a[10]*w+e[10]*t
            if best<D[q]: A_[q]=ba*max(bb[i,6],4.); L_[q]=bl; I[q]=i
            h=max(k-abs(D[q]-best),0.)/k; D[q]=min(D[q],best)-h*h*h*k/6
    return D,A_,L_,I
def lockmat(L,color,dim=1.,hi=.5,gloss=.48,vary=.14):
    """strands along the locks; every lock a little lighter or darker (vary), darker towards its edges"""
    q=lambda P:L(*P.T,full=True); sh=np.random.RandomState(3).rand(400); wd=np.array([p[:,3].max() for p,*_ in L.C])
    def col(P,u,v):
        _,a,l,i=q(P); f=a+i*17.3+200; w=wd[i]; g=a/np.maximum(w,4.); e=np.minimum(np.abs(g),np.pi-np.abs(g)); c=tone(color,vnoise(f*.06+20,l*.007,5),vnoise(f*.15+20,l*.007,6),vnoise(f*.3+20,l*.010,7),dim,hi,.35)
        c=mix(c,A(color[1]),(ss(.6,.05,e)*.34+(g<0)*.15)*(w>6)); return c*(1-vary/2+vary*sh[i%400])[:,None]
    def rel(P,u,v): _,a,l,i=q(P); f=a+i*17.3+200; return 1.0*(vnoise(f*.16+20,l*.007,25)-.5)+.35*(vnoise(f*.4+20,l*.010,26)-.5)
    return Mat(col,rel,(gloss,.1),0,.4,.5,(.62,.42,.30),.5)
def locks(L,color=BLOND,name='locks',bind='head',flat=.6,c=(0,240,-20),n=6,**k):
    q=L if isinstance(L,Locks) else Locks(L,n,flat,c); return Part(name,q,lockmat(q,color),bind=bind,tri=k.pop('tri',900),dens=1.1,vox=k.pop('vox',.9),loose=k.pop('loose',True),**k)
class Combed:
    """hair combed from the parting to the nape. W,F,B: rows -> half width, front, back depth of the hair volume; face = opening in the front view (mask points), ear = (row, z[, slope]) limit in front of which hair ends below that row, slope = how much it runs back further down;
    start/end = where the strands come from and run together; clumps = number of large strands around; part = x of the parting (None: none)"""
    def __init__(s,W,F,B,face,low=(345,-45),ear=(248,-8),start=(5,112,88),end=(0,330,-135),clumps=15,part=(5,7.),groove=4.5,n=2.1,top=82,k=1.,color=BLOND,dim=1.,earhole=None,temple=None):
        s.te=curve(*temple) if temple else None; s.te0=temple[0][0] if temple else 0
        s.earhole=earhole; s.W,s.F,s.B=curve(*W),curve(*F),curve(*B); s.M=Mask(face,n=6,pad=120,res=.5,blur=1.5); s.low,s.ear=low,ear; s.es=ear[2] if len(ear)>2 else 0.; s.a=np.array(start,float); s.b=np.array(end,float); s.ax=N(s.b-s.a); s.L=np.linalg.norm(s.b-s.a); s.e1=np.array([1.,0,0]); s.e1=N(s.e1-s.ax*(s.e1@s.ax)); s.e2=np.cross(s.ax,s.e1); s.e2=s.e2 if s.e2[1]<0 else -s.e2; s.cl,s.part,s.gr,s.n,s.top,s.k,s.color,s.dim=clumps,part,groove,n,top,k,color,dim
    def comb(s,x,y,z):
        """angle around the way of the strands (0 = parting on top) and share of the way"""
        p=np.stack([x-s.a[0],y-s.a[1],z-s.a[2]],-1); t=p@s.ax/s.L; return np.arctan2(p@s.e1,p@s.e2),t
    def hull(s,x,y,z): d=loft(x,z,s.W(y),s.F(y),s.B(y),s.n)*.9; d=smax(d,(s.top-y)*.8,30); r,b=s.low; return smax(d,(y-r-(-z+b)*.12)*.9,20)
    def at(s,deg,y,out=0.,r=8.):
        """point (x,row,z,r) on the hair volume: deg around the head (0 front, 90 his left, 180 nape), row, distance outside. For locks laid over the hair"""
        a=np.radians(deg); sa,ca=np.sin(a),np.cos(a); D=s.F(y) if ca>0 else s.B(y); q=(abs(sa/s.W(y))**s.n+abs(ca/D)**s.n)**(-1/s.n)+out; return (sa*q,y,ca*q,r)
    def clump(s,g,t,x):
        q=g/(2*np.pi)*s.cl+.35*np.sin(t*4+g*2)+.8*(vnoise(np.cos(g)*2.2+9,np.sin(g)*2.2+t*.8+9,3)-.5); c=q-np.floor(q); return q,(4*c*(1-c))**.5
    def f(s,x,y,z):
        d=s.hull(x,y,z); g,t=s.comb(x,y,z); q,c=s.clump(g,t,x); d=d+s.gr*(1-c)**1.3*1.25-.8*s.gr*.4+1.2*(vnoise(np.cos(g)*22+40,np.sin(g)*22+t*1.2+40,4)-.5)
        if s.part: px,pd=s.part; d=d+pd*np.exp(-((x-px-(z-60)*.0)/4.5)**2)*(y<s.a[1]+60)*ss(-90,-30,z)
        m=s.M(x,y); er,ez=s.ear[:2]; op=np.minimum(-m,z*1.2)                                        # face: open in front
        d=smax(d,op,5); low=np.minimum(y-er,z-ez+(y-er)*s.es); d=smax(d,np.where(y>s.te0,z-s.te(y),-60.),6) if s.te else d; d=smax(d,low,9); return smax(d,-ell(np.abs(x),y,z,*s.earhole),7) if s.earhole else d
    def col(s,P,u,v): g,t=s.comb(*P.T); a,b=np.cos(g),np.sin(g); q=g/(2*np.pi); w=lambda f,e:vnoise(a*f+50,b*f+t*e+50,int(f)); c=tone(s.color,.5*w(5,.8)+.5*s.clump(g,t,P[:,0])[1],w(16,1.),w(36,1.4),s.dim,.6,.75); return c
    def rel(s,P,u,v): g,t=s.comb(*P.T); a,b=np.cos(g),np.sin(g); w=lambda f,e:vnoise(a*f+50,b*f+t*e+50,int(f))-.5; return 1.2*w(24,1.)+.8*w(55,1.5)
    def part_(s,name='hair',**k): return Part(name,s.f,Mat(s.col,s.rel,(.42,.1),0,.4,.55,(.62,.42,.30),.5),bind='head',tri=k.pop('tri',2600),dens=1.25,vox=1.2,**k)
class Braid:
    """plait along points (x,row,z,half width); depth = thickness against width; turns = number of full turns of a strand; tie = share of the length of the ribbon, tail behind it.
    Give the same line to cloth.Strand(name, braid.line()) and bind='cloth:<name>'"""
    def __init__(s,pts,turns=2.,depth=.62,tie=.78,tail=26,tiecol=(140,40,44),color=BLOND,phase=0.,tier=None,sway=0.):
        s.p=spline(np.array(pts,float),10); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.p[:,:3],axis=0),axis=1))]; s.len=L[-1]; s.L=L; s.tie=tie; s.color=color; s.tc=tiecol; at=lambda q:np.stack([np.interp(np.asarray(q)*s.len,L,s.p[:,k]) for k in range(4)],-1); s.at=at; t=np.linspace(0,tie,int(26*turns)+2); c=at(t); d=np.gradient(c[:,:3],axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); X=np.array([1.,0,0])-d*d[:,:1]; X/=np.linalg.norm(X,axis=1,keepdims=True); Z=np.cross(X,d); s.S=[]
        for k in range(3):
            th=2*np.pi*(turns*t/tie+k/3.+phase); w=c[:,3]; s.S.append(np.c_[c[:,:3]+X*(np.sin(th)*w*.52)[:,None]+Z*(np.sin(2*th)*w*depth*.42)[:,None],w*.55])
        e=at(tie); q=at(np.linspace(tie,1,7)); r=np.array([.62,1.,1.12,1.05,.8,.42,.06])*(tail if tail else 1); s.tail=np.c_[q[:,:3],r]; s.K=Locks([a for a in s.S]+([s.tail] if tail else []),n=2,flat=.85,c=(0,300,0)); s.tp=e; s.td=N(at(min(tie+.03,1))[:3]-at(tie-.03)[:3]); s.tr=tier or e[3]*.80
    def line(s): return [tuple(q[:3]) for q in s.at(np.linspace(0,1,9))]
    def f(s,x,y,z): return s.K(x,y,z,k=1.5)
    def band(s,x,y,z): p=np.stack([x-s.tp[0],y-s.tp[1],z-s.tp[2]],1); t=p@s.td; r=np.sqrt(np.maximum((p*p).sum(1)-t*t,0)); return smax(np.abs(r-s.tr)-5,np.abs(t)-11,4)-.0+1.3*np.exp(-((np.abs(t)-3.6)/1.2)**2)
    def parts(s,bind='cloth:braid',name='braid',tri=1500): return [Part(name,s.f,lockmat(s.K,s.color),bind=bind,tri=tri,dens=1.15,vox=1.,loose=True),Part(name+'tie',s.band,cloth(s.tc,.15),lambda x,y,z:(np.arctan2(x-s.tp[0],z-s.tp[2])*s.tr,y),bind=bind,tri=130,vox=1.,loose=True)]
def bun(c=(0,150,-120),r=48,color=BLOND,name='bun',turns=2.2,**k):
    """knot of wound hair at c"""
    a=np.linspace(0,1,14); L=[[(c[0]+np.cos(2*np.pi*turns*t+e)*r*.6*(1-t*.75),c[1]+np.sin(2*np.pi*turns*t+e)*r*.6*(1-t*.75),c[2]-r*.75*t+r*.2,r*(.42-.12*t)) for t in a] for e in(0,np.pi)]; return locks(L+[[(c[0],c[1],c[2]+r*.6,r*.8),(c[0],c[1],c[2]-r*.2,r*.6)]],color,name,flat=.9,c=(0,c[1],0),**k)
