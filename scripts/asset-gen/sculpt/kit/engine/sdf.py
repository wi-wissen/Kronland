"""Signed distance primitives (negative inside), 2D masks, curves, noise, meshing. Units: sheet pixels (x right as seen = his left, y sheet row, z front)."""
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
def smin(a,b,k):
    h=np.clip(k-np.abs(a-b),0,None)/k; return np.minimum(a,b)-h*h*h*k/6
def smax(a,b,k): return -smin(-a,-b,k)
def ss(e0,e1,x):
    t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def ell(x,v,z,c,r):
    a=(x-c[0])/r[0];b=(v-c[1])/r[1];d=(z-c[2])/r[2]
    k0=np.sqrt(a*a+b*b+d*d)+1e-6
    k1=np.sqrt((a/r[0])**2+(b/r[1])**2+(d/r[2])**2)+1e-9
    return k0*(k0-1)/k1
def ell2(a,b,ra,rb,n=2.0):
    p=(np.abs(a)/ra)**n+(np.abs(b)/rb)**n+1e-9; rho=p**(1/n)
    ga=(np.abs(a)/ra)**(n-1)/ra; gb=(np.abs(b)/rb)**(n-1)/rb
    g=np.sqrt(ga*ga+gb*gb)*p**(1/n-1)+1e-9
    return np.maximum((rho-1)/g,-np.minimum(ra,rb))
def chain(x,v,z,P,k=0):
    """round cone chain, P rows (x,v,z,r); returns d and param"""
    P=np.asarray(P,float); d=np.full(x.shape,1e9); T=np.zeros(x.shape)
    for i in range(len(P)-1):
        a,b=P[i],P[i+1]; ab=b[:3]-a[:3]; L=ab@ab
        t=np.clip(((x-a[0])*ab[0]+(v-a[1])*ab[1]+(z-a[2])*ab[2])/L,0,1)
        q=np.sqrt((x-a[0]-t*ab[0])**2+(v-a[1]-t*ab[1])**2+(z-a[2]-t*ab[2])**2)-(a[3]+t*(b[3]-a[3]))
        T=np.where(q<d,i+t,T); d=smin(d,q,k) if (k and i) else np.minimum(d,q)
    return d,T
def spline(P,n=12,closed=False):
    """Catmull-Rom resample of control rows"""
    P=np.asarray(P,float); N=len(P); out=[]
    rng=range(N) if closed else range(N-1)
    for i in rng:
        g=(lambda j:P[j%N]) if closed else (lambda j:P[min(max(j,0),N-1)])
        p0,p1,p2,p3=g(i-1),g(i),g(i+1),g(i+2)
        for t in np.linspace(0,1,n,endpoint=False):
            out.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    if not closed: out.append(P[-1])
    return np.array(out)
class Mask:
    """2D signed distance (neg inside) of a polygon"""
    def __init__(s,pts,smooth=True,n=10,pad=300,res=1.0,blur=0):
        p=spline(pts,n,True) if smooth else np.asarray(pts,float)
        s.o=p.min(0)-pad; s.res=res; sz=((p.max(0)+pad-s.o)/res).astype(int)+2
        im=np.zeros((sz[1],sz[0]),np.uint8); cv2.fillPoly(im,[np.round((p-s.o)/res*16).astype(np.int32)],1,shift=4)
        s.d=(distance_transform_edt(im==0)-distance_transform_edt(im)).astype(np.float32)*res
        s.d=cv2.GaussianBlur(s.d,(0,0),(blur or min(1.0,2*res))/res)
    def __call__(s,a,b): return samp(s.d,(a-s.o[0])/s.res,(b-s.o[1])/s.res)
def samp(im,a,b):
    h,w=im.shape; a=np.clip(a,0,w-1.001);b=np.clip(b,0,h-1.001); i=a.astype(np.int32);j=b.astype(np.int32);fa=a-i;fb=b-j
    return (im[j,i]*(1-fa)+im[j,i+1]*fa)*(1-fb)+(im[j+1,i]*(1-fa)+im[j+1,i+1]*fa)*fb
def curve(xs,ys):
    f=PchipInterpolator(xs,ys,extrapolate=False)
    lo,hi=xs[0],xs[-1]
    return lambda v: f(np.clip(v,lo,hi))
def mesh(f,lo,hi,vox,B=8,margin=2.0):
    lo=np.array(lo,float);hi=np.array(hi,float); n=np.ceil((hi-lo)/vox/B).astype(int)
    g=[lo[i]+(np.arange(n[i])+.5)*B*vox for i in range(3)]
    X,V,Z=np.meshgrid(*g,indexing='ij'); d=np.asarray(f(X.ravel(),V.ravel(),Z.ravel())).reshape(X.shape)
    keep=np.abs(d)<margin*B*vox*.87+vox
    vol=np.where(np.repeat(np.repeat(np.repeat(d,B,0),B,1),B,2)>0,vox*20.,-vox*20.).astype(np.float32)
    idx=np.argwhere(keep); off=np.stack(np.meshgrid(*[np.arange(B)]*3,indexing='ij'),-1).reshape(-1,3)
    for s in range(0,len(idx),2000):
        I=(idx[s:s+2000,None]*B+off[None]).reshape(-1,3); P=lo+(I+.5)*vox
        vol[I[:,0],I[:,1],I[:,2]]=np.clip(f(P[:,0],P[:,1],P[:,2])+.0137,-vox*20,vox*20)
    vol=np.pad(vol,1,constant_values=vox*20)
    V_,F,_,_=marching_cubes(vol,0.0)
    return lo+(V_-1+.5)*vox, F[:,::-1]
_R={}
def _tab(s):
    if s not in _R: _R[s]=np.random.RandomState(s).rand(256,256).astype(np.float32)
    return _R[s]
def vnoise(x,y,seed=0,z=None):
    """smooth value noise 2D"""
    r=_tab(seed)
    i=np.floor(x).astype(int);j=np.floor(y).astype(int);fx=x-i;fy=y-j;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
    g=lambda a,b:r[a%256,b%256]
    return (g(i,j)*(1-fx)+g(i+1,j)*fx)*(1-fy)+(g(i,j+1)*(1-fx)+g(i+1,j+1)*fx)*fy
def lin(c):
    c=np.asarray(c,float)/255; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def mix(a,b,t): t=np.asarray(t)[...,None]; return a*(1-t)+b*t

def billow(n): return np.abs(2*n-1)
def warp(a,b,f,s_): return a+.6*(vnoise(a*f+7,b*f+3,s_)-.5)/f, b+.6*(vnoise(a*f+31,b*f+17,s_+1)-.5)/f
def folds(a,b,fa,fb,sd):
    """cloth folds: broad ridges with tight valleys, 0..1 (1 = ridge); long along the axis with the lower frequency"""
    a,b=warp(a,b,min(fa,fb),sd+50)
    n=.68*vnoise(a*fa+13,b*fb+29,sd)+.32*vnoise(a*fa*1.9+3,b*fb*1.9+41,sd+1)
    return np.clip(billow(np.clip((n-.5)*1.7+.5,0,1)),0,1)**.8

def wr(F,s,c,R):
    """evaluate F(arc length) around an axis without a seam: two charts, blended"""
    w=ss(-.45,.45,c/(np.sqrt(s*s+c*c)+1e-6)); return F(np.arctan2(s,c)*R)*w+F(np.arctan2(-s,-c)*R+977)*(1-w)

N=lambda v:np.array(v,float)/np.linalg.norm(v)
def loft(x,z,w,f,b,n=2.25):
    """horizontal section: half width w, front depth f, back depth b, n = squareness"""
    return ell2(x,z,w,np.where(z>0,f,b),n)
def box(x,y,z,c,h,r=4):
    a,b,d=np.abs(x-c[0])-h[0]+r,np.abs(y-c[1])-h[1]+r,np.abs(z-c[2])-h[2]+r
    return np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2+np.maximum(d,0)**2)+np.minimum(np.maximum(np.maximum(a,b),d),0)-r
def shell(d,t): return np.abs(d)-t
def fbm(x,y,f,s):
    x,y=.83*x+.55*y,-.55*x+.83*y; x=x+14*np.sin(y*.031+s)+5*np.sin(y*.083); y=y+14*np.sin(x*.027+2*s)
    return (vnoise(x*f+31,y*f+57,s)+.5*vnoise(x*f*2.1+11,y*f*2.1+7,s+1)+.25*vnoise(x*f*4.3,y*f*4.3+3,s+2))/1.75
def T(c,n): return np.tile(np.array(c,float),(n,1))
def gauss(d,w): return np.exp(-(d/w)**2)
def surf(f,p,d,far=400.,n=36):
    """walk from p along d to the outermost inside->outside crossing of f; returns point and outward normal"""
    p,d=np.array(p,float),N(d); t=np.linspace(0,far,200); q=p+t[:,None]*d; v=f(*q.T); i=np.where(v<0)[0]
    if not len(i): i=[int(np.argmin(v))]
    a,b=t[i[-1]],t[min(i[-1]+1,199)]
    for _ in range(n):
        m=(a+b)/2; a,b=(m,b) if f(*[np.array([k]) for k in p+m*d])[0]<0 else (a,m)
    q=p+a*d; e=1.5; g=np.array([f(*[np.array([v]) for v in q+e*k])[0]-f(*[np.array([v]) for v in q-e*k])[0] for k in np.eye(3)]); return q,N(g)
class Frame:
    """local system of a reused block: figure point = o + s * R @ local. y keeps pointing down. rot = degrees (tilt forward, turn, roll)"""
    def __init__(s,o=(0,0,0),k=1.,rot=(0,0,0)):
        from scipy.spatial.transform import Rotation
        s.o=np.array(o,float); s.k=float(k); s.R=Rotation.from_euler('xyz',rot,degrees=True).as_matrix(); s.id=np.allclose(s.R,np.eye(3))
    def loc(s,x,y,z):
        x,y,z=(x-s.o[0])/s.k,(y-s.o[1])/s.k,(z-s.o[2])/s.k
        if s.id: return x,y,z
        R=s.R; return R[0,0]*x+R[1,0]*y+R[2,0]*z, R[0,1]*x+R[1,1]*y+R[2,1]*z, R[0,2]*x+R[1,2]*y+R[2,2]*z
    def sdf(s,f): return lambda x,y,z:f(*s.loc(x,y,z))*s.k
    def val(s,f): return lambda x,y,z:f(*s.loc(x,y,z))
    def col(s,c): return lambda P:c(np.stack(s.loc(*P.T),1))
    def pt(s,p): return s.o+s.k*(s.R@np.asarray(p,float))
def bounds(f,lo=(-640,-140,-560),hi=(640,1290,560),h=16.):
    """box around the surface, found on a coarse grid"""
    g=[np.arange(lo[i],hi[i]+h,h) for i in range(3)]; X,Y,Z=np.meshgrid(*g,indexing='ij'); d=np.asarray(f(X.ravel(),Y.ravel(),Z.ravel())).reshape(X.shape); k=np.argwhere(d<h*1.05)
    if not len(k): raise ValueError('empty shape')
    a=np.array(lo)+k.min(0)*h-h; b=np.array(lo)+k.max(0)*h+h; return a,b
