"""longer hair: a combed volume (parting -> nape), single tapered locks, braids, pony tail, bun. Colours: HAIR, BLOND ... from head.py"""
from .head import *
class Locks:
    """tapered chains, each a list of (x,row,z,radius); flat = how much flatter towards the head (centre c)"""
    def __init__(s,L,n=6,flat=.6,c=(0,240,-20)):
        s.C=[]; s.flat=flat; c=np.array(c,float)
        for l in L:
            p=spline(np.array(l,float),n); t=np.gradient(p[:,:3],axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; o=p[:,:3]-c; o-=t*(o*t).sum(1,keepdims=True); o/=np.linalg.norm(o,axis=1,keepdims=True)+1e-9; s.C.append((p,o,np.cross(t,o),np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1))]))
    def __call__(s,x,y,z,full=False,k=2.):
        P=np.stack([x,y,z],1); D=np.full(len(P),40.); A_=np.zeros(len(P)); L_=np.zeros(len(P)); I=np.zeros(len(P),int)
        for i,(p,o,b,l) in enumerate(s.C):
            r=p[:,3].max()+14; w=np.where(((P>p[:,:3].min(0)-r)&(P<p[:,:3].max(0)+r)).all(1))[0] if not full else np.arange(len(P))
            if not len(w): continue
            Q=P[w]; best=np.full(len(w),1e9); at=np.zeros(len(w)); le=np.zeros(len(w))
            for j in range(len(p)-1):
                a,ab=p[j,:3],p[j+1,:3]-p[j,:3]; q=Q-a; t=np.clip(q@ab/(ab@ab),0,1); q=q-t[:,None]*ab; oo=o[j]*(1-t[:,None])+o[j+1]*t[:,None]; bb=b[j]*(1-t[:,None])+b[j+1]*t[:,None]; u=(q*bb).sum(1); v=(q*oo).sum(1); g=np.sqrt(np.maximum((q*q).sum(1)-u*u-v*v,0)); rr=p[j,3]*(1-t)+p[j+1,3]*t; f=s.flat; d=(np.sqrt(u*u+(v/f)**2+g*g)-rr)*(f+(1-f)*.5); m=d<best; best[m]=d[m]; at[m]=np.arctan2(v[m]/f,u[m]); le[m]=l[j]+t[m]*(l[j+1]-l[j])
            best=best+min(1.1,p[:,3].max()*.08)*np.exp(-((((at/np.pi*3+.3*np.sin(le*.05+i))%1)-.5)/.16)**2)*ss(-6,-1,best+4)*.8
            m=best<D[w]; c=w[m]; A_[c]=at[m]*max(p[:,3].max(),4.); L_[c]=le[m]; I[c]=i; D[w]=smin(D[w],best,k)
        return (D,A_,L_,I) if full else D
def lockmat(L,color,dim=1.,hi=.45,gloss=.42):
    """strands along the locks"""
    q=lambda P:L(*P.T,full=True)
    def col(P,u,v): _,a,l,i=q(P); f=a+i*17.3+200; return tone(color,vnoise(f*.10+20,l*.010,5),vnoise(f*.26+20,l*.010,6),vnoise(f*.5+20,l*.014,7),dim,hi,.6)
    def rel(P,u,v): _,a,l,i=q(P); f=a+i*17.3+200; return 1.3*(vnoise(f*.28+20,l*.010,25)-.5)+.7*(vnoise(f*.55+20,l*.012,26)-.5)
    return Mat(col,rel,(gloss,.1),0,.4,.5,(.62,.42,.30),.5)
def locks(L,color=BLOND,name='locks',bind='head',flat=.6,c=(0,240,-20),n=6,**k):
    q=L if isinstance(L,Locks) else Locks(L,n,flat,c); return Part(name,q,lockmat(q,color),bind=bind,tri=k.pop('tri',900),dens=1.1,vox=k.pop('vox',.9),loose=k.pop('loose',True),**k)
class Combed:
    """hair combed from the parting to the nape. W,F,B: rows -> half width, front, back depth of the hair volume; face = opening in the front view (mask points), ear = (row, z) limit in front of which hair ends below that row;
    start/end = where the strands come from and run together; clumps = number of large strands around; part = x of the parting (None: none)"""
    def __init__(s,W,F,B,face,low=(345,-45),ear=(248,-8),start=(5,112,88),end=(0,330,-135),clumps=15,part=(5,7.),groove=4.5,n=2.1,top=82,k=1.,color=BLOND,dim=1.,earhole=None,temple=None):
        s.te=curve(*temple) if temple else None; s.te0=temple[0][0] if temple else 0
        s.earhole=earhole; s.W,s.F,s.B=curve(*W),curve(*F),curve(*B); s.M=Mask(face,n=6,pad=120,res=.5,blur=1.5); s.low,s.ear=low,ear; s.a=np.array(start,float); s.b=np.array(end,float); s.ax=N(s.b-s.a); s.L=np.linalg.norm(s.b-s.a); s.e1=np.array([1.,0,0]); s.e1=N(s.e1-s.ax*(s.e1@s.ax)); s.e2=np.cross(s.ax,s.e1); s.e2=s.e2 if s.e2[1]<0 else -s.e2; s.cl,s.part,s.gr,s.n,s.top,s.k,s.color,s.dim=clumps,part,groove,n,top,k,color,dim
    def comb(s,x,y,z):
        """angle around the way of the strands (0 = parting on top) and share of the way"""
        p=np.stack([x-s.a[0],y-s.a[1],z-s.a[2]],-1); t=p@s.ax/s.L; return np.arctan2(p@s.e1,p@s.e2),t
    def hull(s,x,y,z): d=loft(x,z,s.W(y),s.F(y),s.B(y),s.n)*.9; d=smax(d,(s.top-y)*.8,30); r,b=s.low; return smax(d,(y-r-(-z+b)*.12)*.9,20)
    def clump(s,g,t,x):
        q=g/(2*np.pi)*s.cl+.35*np.sin(t*4+g*2)+.8*(vnoise(np.cos(g)*2.2+9,np.sin(g)*2.2+t*.8+9,3)-.5); c=q-np.floor(q); return q,(4*c*(1-c))**.5
    def f(s,x,y,z):
        d=s.hull(x,y,z); g,t=s.comb(x,y,z); q,c=s.clump(g,t,x); d=d+s.gr*(1-c)**1.3*1.25-.8*s.gr*.4+1.2*(vnoise(np.cos(g)*22+40,np.sin(g)*22+t*1.2+40,4)-.5)
        if s.part: px,pd=s.part; d=d+pd*np.exp(-((x-px-(z-60)*.0)/4.5)**2)*(y<s.a[1]+60)*ss(-90,-30,z)
        m=s.M(x,y); er,ez=s.ear; op=np.minimum(-m,z*1.2)                                        # face: open in front
        d=smax(d,op,5); low=np.minimum(y-er,z-ez); d=smax(d,np.where(y>s.te0,z-s.te(y),-60.),6) if s.te else d; d=smax(d,low,9); return smax(d,-ell(np.abs(x),y,z,*s.earhole),7) if s.earhole else d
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
