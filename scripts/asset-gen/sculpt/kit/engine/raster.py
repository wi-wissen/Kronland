"""Small software renderer (numba): orthographic, shadow map, key + fill + sky light like the concept sheets, GGX gloss, normal and
roughness maps. Renders a 28k triangle figure in well under a second. Input always in metres, glTF axes (y up, z front)."""
import numpy as np, numba as nb
from . import *
def lin(c): c=np.asarray(c,np.float32)/255; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).astype(np.float32)
def srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
@nb.njit(cache=True,parallel=True,fastmath=True)
def zbuf(P,F,W,H,nt):
    """P screen x,y,depth (bigger = nearer)"""
    Z=np.full((H,W),-1e9,np.float32); I=np.full((H,W),-1,np.int32)
    for b in nb.prange(nt):
        y0b=b*H//nt; y1b=(b+1)*H//nt
        for f in range(len(F)):
            a,c,d=P[F[f,0]],P[F[f,1]],P[F[f,2]]
            ymn=min(a[1],c[1],d[1]); ymx=max(a[1],c[1],d[1])
            if ymx<y0b or ymn>y1b: continue
            den=(c[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(c[1]-a[1])
            if abs(den)<1e-9: continue
            x0=max(0,int(np.ceil(min(a[0],c[0],d[0])-.5))); x1=min(W-1,int(np.floor(max(a[0],c[0],d[0])-.5))); y0=max(y0b,int(np.ceil(ymn-.5))); y1=min(y1b-1,int(np.floor(ymx-.5)))
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    px=x+.5;py=y+.5; w1=((px-a[0])*(d[1]-a[1])-(d[0]-a[0])*(py-a[1]))/den; w2=((c[0]-a[0])*(py-a[1])-(px-a[0])*(c[1]-a[1]))/den; w0=1-w1-w2
                    if w0<-1e-6 or w1<-1e-6 or w2<-1e-6: continue
                    z=w0*a[2]+w1*c[2]+w2*d[2]
                    if z>Z[y,x]: Z[y,x]=z; I[y,x]=f
    return Z,I
@nb.njit(cache=True,fastmath=True)
def _tex(t,u,v,o):
    h,w,_=t.shape; a=min(max(u*w-.5,0.),w-1.001); b=min(max(v*h-.5,0.),h-1.001); i=int(a);j=int(b);p=a-i;q=b-j
    for k in range(3): o[k]=(t[j,i,k]*(1-p)+t[j,i+1,k]*p)*(1-q)+(t[j+1,i,k]*(1-p)+t[j+1,i+1,k]*p)*q
@nb.njit(cache=True,parallel=True,fastmath=True)
def shade(P,F,I,N,Tn,UV,C,tc,tn,tr,mode,V,L1,c1,L2,c2,SZ,SP,sres,bias,bg,rough,sky):
    H,W=I.shape; out=np.empty((H,W,3),np.float32)
    for y in nb.prange(H):
        k0=np.empty(3,np.float32);k1=np.empty(3,np.float32);k2=np.empty(3,np.float32)
        for x in range(W):
            f=I[y,x]
            if f<0:
                for k in range(3): out[y,x,k]=bg[k]
                continue
            i0,i1,i2=F[f,0],F[f,1],F[f,2]; a,c,d=P[i0],P[i1],P[i2]; px=x+.5;py=y+.5; den=(c[0]-a[0])*(d[1]-a[1])-(d[0]-a[0])*(c[1]-a[1]); w1=((px-a[0])*(d[1]-a[1])-(d[0]-a[0])*(py-a[1]))/den; w2=((c[0]-a[0])*(py-a[1])-(px-a[0])*(c[1]-a[1]))/den; w0=1-w1-w2
            n=w0*N[i0]+w1*N[i1]+w2*N[i2]; n=n/(np.sqrt((n*n).sum())+1e-9); ng=n.copy(); al=np.empty(3,np.float32); ro=rough; me=np.float32(0.)
            if mode==1:
                u=w0*UV[i0,0]+w1*UV[i1,0]+w2*UV[i2,0]; v=w0*UV[i0,1]+w1*UV[i1,1]+w2*UV[i2,1]; _tex(tc,u,v,k0); _tex(tn,u,v,k1); _tex(tr,u,v,k2)
                t=w0*Tn[i0,:3]+w1*Tn[i1,:3]+w2*Tn[i2,:3]; t=t-n*(t*n).sum(); t=t/(np.sqrt((t*t).sum())+1e-9); b=np.cross(n,t)*Tn[i0,3]; q0,q1,q2=k1[0]*2-1,k1[1]*2-1,k1[2]*2-1; n=t*q0+b*q1+n*q2; n=n/(np.sqrt((n*n).sum())+1e-9); al[:]=k0; ro=k2[1]; me=k2[2]
            else: al[:]=w0*C[i0]+w1*C[i1]+w2*C[i2]
            nv=(n*V).sum()
            if (ng*V).sum()<0: n=-n; nv=-nv; ng=-ng
            nv=max(nv,.05); s0,s1,s2=w0*SP[i0]+w1*SP[i1]+w2*SP[i2]; sh=0.
            for oy in(-1,0,1):
                for ox in(-1,0,1):
                    sx=int(s0+ox*1.3);sy=int(s1+oy*1.3)
                    if sx<0 or sy<0 or sx>=sres or sy>=sres or SZ[sy,sx]<s2+bias: sh+=1/9.
            a2=max(ro*ro,.02)**2; col=np.zeros(3,np.float32); f0=.04*(1-me)
            for li in(0,1):
                L=L1 if li==0 else L2; e=c1 if li==0 else c2; nl=(n*L).sum(); s_=sh if li==0 else 1.
                nd=max(nl,0.); wrap=max((nl+.25)/1.25,0.)*.35+nd*.65
                if wrap<=0: continue
                h=L+V; h=h/np.sqrt((h*h).sum()); nh=max((n*h).sum(),0.); D=a2/(3.14159*((nh*nh)*(a2-1)+1)**2); k=(ro+1)**2/8; G=1/((nd*(1-k)+k)*(nv*(1-k)+k)*4+1e-6); fr=(1-max((V*h).sum(),0.))**5
                for q in range(3): F0=f0+al[q]*me; col[q]+=e[q]*s_*(al[q]*(1-me)/3.14159*wrap+min(D*G,30.)*(F0+(1-F0)*fr*(1-ro))*nd)
            up=.5+.5*n[1]; fre=f0+(1-ro)*.25*(1-nv)**4
            for q in range(3): am=sky[q]*(.62+.38*up); out[y,x,q]=col[q]+am*(al[q]*(1-me*.6)+fre*(1-ro*.6))
    return out
_M={}
def mips(t,k):
    key=(id(t),k)
    if key not in _M:
        a=t
        for _ in range(k): a=(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4
        _M[key]=np.ascontiguousarray(a.astype(np.float32))
    return _M[key]
E0=np.zeros((2,2,3),np.float32); BG=(.90,.84,.79)
def render(p,n,f,yaw,center,scale,res,t=None,uv=None,tex=None,color=None,pitch=0.,ss=2,rough=.7,ground=False,bg=BG,light=1.):
    """yaw 0 front, -90 camera at -x, 180 back. center metres, scale = metres over the image height. tex=(colour linear, normal 0..1, orm). returns uint8 image"""
    W,H=res[0]*ss,res[1]*ss; y=np.radians(yaw); q=np.radians(pitch); R=np.array([[np.cos(y),0,-np.sin(y)],[0,1,0],[np.sin(y),0,np.cos(y)]]); X=np.array([[1,0,0],[0,np.cos(q),-np.sin(q)],[0,np.sin(q),np.cos(q)]]); R=X@R      # rows: right, up, to the camera
    k=H/scale; f4=lambda a:np.ascontiguousarray(a,dtype=np.float32); P=(p-np.asarray(center))@R.T; S=f4(np.stack([W/2+P[:,0]*k,H/2-P[:,1]*k,P[:,2]],1)); F=np.ascontiguousarray(f,dtype=np.int32); Nn=f4(n@R.T); nt=nb.get_num_threads()*2
    Z,I=zbuf(S,F,W,H,nt)
    if ground:                                                                 # floor as a plane y=0 seen from the side: everything below the line is floor
        pass
    L1=np.array([.45,.75,.75]);L1/=np.linalg.norm(L1);L2=np.array([-.9,.35,-.35]);L2/=np.linalg.norm(L2)
    a=np.cross([0,1.,0],L1);a/=np.linalg.norm(a);b=np.cross(L1,a); sr=1400; ks=sr/max(np.ptp(P@a),np.ptp(P@b),.1)*.96; m=lambda d:(P@d-(P@d).min())*ks+20; SP=f4(np.stack([m(a),m(b),P@L1],1)); SZ,_=zbuf(SP,F,sr,sr,nt)
    if tex is not None:
        lv=int(np.clip(np.floor(np.log2(max(tex[0].shape[0]/2.9/max(k*1.,1)/.75,1))),0,4)); tc,tn,tr=(mips(x,lv) for x in tex); mode=1
    else: tc=tn=tr=E0; mode=0
    C=f4(color) if color is not None else np.zeros((1,3),np.float32); T_=f4(np.c_[t[:,:3]@R.T,t[:,3]]) if t is not None else np.zeros((1,4),np.float32); U=f4(uv) if uv is not None else np.zeros((1,2),np.float32)
    o=shade(S,F,I,Nn,T_,U,C,tc,tn,tr,mode,f4([0,0,1]),f4(L1),f4(np.array([2.6,2.47,2.29])*light),f4(L2),f4(np.array([1.2,1.3,1.6])*light),SZ,SP,sr,.010,f4(bg),np.float32(rough),f4(np.array([.60,.56,.53])*light))
    if ground and pitch==0:
        gy=int(H/2+center[1]*k)
        if gy<H: o[gy:gy+ss]=np.array([.45,.38,.33],np.float32)
    o=o.reshape(res[1],ss,res[0],ss,3).mean((1,3)); return (srgb(o)*255+.5).astype(np.uint8)
