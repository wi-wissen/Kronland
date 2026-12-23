import sys,os,subprocess; sys.path.insert(0,os.environ['BWORK'])
from comp import *
from PIL import ImageDraw
from scipy import ndimage as ndi
S=os.environ['BWORK']+'/'; REPO=os.getcwd()+'/'
class M:
    """one level of one building in world space; tex shared from the original for lod1 without own texture"""
    def __init__(s,n,lv,base=None):
        s.n=n; s.lv=lv; k=S+'d/'+n+lv; s.v=np.fromfile(k+'.v','f4').reshape(-1,8).astype(float); s.f=np.fromfile(k+'.i','u4').reshape(-1,3).astype(int)
        s.c=np.fromfile(k+'.c','f4').reshape(-1,4).astype(float) if os.path.exists(k+'.c') else None
        s.own=os.path.exists(k+'.tex'); s.base=base; s.dirty=False; s.nd=False
        s.im=np.array(Image.open(k+'.tex').convert('RGB')) if s.own else (base.im if base is not None and s.c is None else None)
        s.nm=np.array(Image.open(k+'.nrm').convert('RGB')) if os.path.exists(k+'.nrm') else None
        s.log=[]
    p=property(lambda s:s.v[:,:3])
    ct=property(lambda s:s.v[s.f][:,:,:3].mean(1))
    def nrm(s): t=s.v[s.f][:,:,:3]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    def mag(s):
        if s.im is not None: return mag(s.v,s.f,s.orig_im if hasattr(s,'orig_im') else s.im)
        x=s.c[s.f][:,:,:3].mean(1); return mw(255*np.clip(x,0,1)**(1/2.2))
    def lab(s): return comps(s.p,s.f)[0]
    def box(s,lo,hi): c=s.ct; return ((c>=lo)&(c<=hi)).all(1)
    def rm(s,k): s.log.append('rm %d'%k.sum()); s.f=s.f[~k]
    def move(s,k,d):
        s.log.append('mv %d'%k.sum()); i=np.unique(s.f[k]); r=np.full(len(s.v),-1); r[i]=len(s.v)+np.arange(len(i)); nv=s.v[i].copy(); nv[:,:3]+=d; s.v=np.r_[s.v,nv]
        if s.c is not None: s.c=np.r_[s.c,s.c[i]]
        s.f=s.f.copy(); s.f[k]=r[s.f[k]]
    def add(s,v,f,col=None):
        s.f=np.r_[s.f,np.asarray(f)+len(s.v)]; s.v=np.r_[s.v,v]
        if s.c is not None: s.c=np.r_[s.c,np.tile(np.r_[col,1.],(len(v),1))] if np.ndim(col)==1 else np.r_[s.c,col]
    def cover(s,k,pad=0):
        H,W=s.im.shape[:2]; I=Image.new('L',(W,H)); d=ImageDraw.Draw(I); uv=s.v[s.f[k]][:,:,6:8]*[W,H]-.5
        for t in uv: d.polygon([tuple(x) for x in t],fill=1,outline=1)
        a=np.array(I)>0; return ndi.binary_dilation(a,iterations=pad) if pad else a
    def write(s):
        k=S+'o/'+s.n+s.lv
        for e in ('.v','.i','.c','.tex.png','.nrm.png'):
            if os.path.exists(k+e): os.remove(k+e)
        used=np.unique(s.f); r=np.full(len(s.v),-1); r[used]=np.arange(len(used)); s.v[used].astype('f4').tofile(k+'.v'); r[s.f].astype('u4').tofile(k+'.i')
        if s.c is not None: s.c[used].astype('f4').tofile(k+'.c')
        if s.own and s.dirty: Image.fromarray(s.im).save(k+'.tex.png')
        if s.nm is not None and s.nd: Image.fromarray(s.nm).save(k+'.nrm.png')
        a=REPO+'public/models/buildings/'+s.n+s.lv+'.glb'; return [a,k,REPO+'review/sculpt/buildings/'+s.n+s.lv+'.glb']
def lum(x): return np.asarray(x,float)@[.3,.59,.11]
def recol(m,k,mask,ramp,pad=2):
    """recolour texels (mask(im)->bool) of triangles k: luminance kept, colours from ramp(lum 0..255)"""
    if m.c is not None:
        i=np.unique(m.f[k]); x=255*np.clip(m.c[i,:3],0,1)**(1/2.2); q=mask(x); m.c[i[q],:3]=(np.clip(ramp(lum(x[q])),0,255)/255)**2.2; m.log.append('vc %d'%q.sum()); return
    if not m.own: return
    a=m.cover(k,pad)&~m.cover(~k,0) if k.sum()<len(m.f) else m.cover(k,pad)
    x=m.im; q=a&mask(x.astype(float)); m.im=x.copy(); m.im[q]=np.clip(ramp(lum(x[q])),0,255).astype('u1'); m.dirty=True; m.log.append('tx %d'%q.sum())
wood=lambda L:np.stack([L*1.38,L*.88,L*.48],-1)
grey=lambda L:np.stack([L*1.0,L*1.0,L*1.04],-1)
earth=lambda L:np.stack([L*1.4,L*.88,L*.55],-1)
def stray(m,keep,ramp=wood):
    """magenta that is not on the flag: neutral colour. Affects texels only used by other triangles"""
    k=~keep
    if m.c is not None or m.own: recol(m,k,lambda x:mw(x)>.02,ramp)
MAG=np.array([214,16,176.])
def patch(m,w,h):
    """free rectangle in the atlas (w x h texels, shrunk until it fits); lod1 shares the original's"""
    if not m.own: return m.base.rect
    H,W=m.im.shape[:2]; occ=m.cover(np.ones(len(m.f),bool),1)
    for sc in (1,.85,.7,.6,.5,.42,.35,.28,.22,.18):
        a,b=max(5,round(w*sc)),max(5,round(h*sc)); I=np.pad(np.cumsum(np.cumsum(occ,0),1),((1,0),(1,0))); q=I[b:,a:]-I[:-b,a:]-I[b:,:-a]+I[:-b,:-a]; z=np.argwhere(q==0)
        if len(z): y,x=z[0]; m.log.append('patch %dx%d'%(a,b)); return (x/W,y/H,a/W,b/H,a,b,x,y)
    # atlas is full: append a strip below and squeeze v
    b=max(16,H//8); a=min(W,round(b*w/h)); m.im=np.concatenate([m.im,np.repeat(m.im[-1:],b,0)]); m.v[:,7]*=H/(H+b); m.log.append('strip %dx%d'%(a,b))
    if m.nm is not None: h=m.nm.shape[0]; m.nm=np.concatenate([m.nm,np.repeat(m.nm[-1:],round(b*h/H),0)]); m.nd=True
    return (0,H/(H+b),a/W,b/(H+b),a,b,0,H)
def paint(m,woodrgb=(150,98,52)):
    """cloth (left 3/4) and pole wood (right 1/4) into the patch"""
    if m.c is not None: m.rect=None; return
    m.rect=patch(m,112,72)
    if not m.own: return
    a,b,x,y=m.rect[4:]; u=np.linspace(0,1,a)[None].repeat(b,0); t=np.linspace(0,1,b)[:,None].repeat(a,1); img=np.zeros((b,a,3)); cl=u<.72
    uu=u/.72; fold=.90+.13*np.cos(uu*2*np.pi*1.6+t*.9)-.10*np.clip((np.abs(t-.5)-.42)/.08,0,1)-.08*np.clip((uu-.93)/.07,0,1); fold*=1-.06*t
    img[:]=MAG*fold[...,None]*1.03
    g=np.random.default_rng(3); st=ndi.gaussian_filter1d(g.normal(size=a),max(.5,a/90))[None]; st=st/np.abs(st).max(); w=np.array(woodrgb)*(1+.18*st[...,None]-.12*(t[...,None]>.9)); img[~cl]=np.broadcast_to(w,img.shape)[~cl]
    m.im=m.im.copy(); m.im[y:y+b,x:x+a]=np.clip(img,0,255); m.dirty=True
    if m.nm is not None: H,W=m.nm.shape[:2]; h2,w2=m.im.shape[:2]; m.nm=m.nm.copy(); m.nm[y*H//h2:(y+b)*H//h2,x*W//w2:(x+a)*W//w2]=[128,128,255]; m.nd=True
def uvp(m,u,t,cloth):
    if m.rect is None: return np.zeros((len(u),2))
    x,y,w,h,a,b=m.rect[:6]; e=1.2; 
    u=np.where(cloth,(e+u*(.72*a-2*e))/a,(.72*a+e+u*(.28*a-2*e))/a); t=(e+t*(b-2*e))/b; return np.stack([x+u*w,y+t*h],1)
def cloth(m,top,d,w,h,amp=.022,nx=None,sag=.25):
    """waving cloth from the pole at `top` (upper corner), direction d (xz), w x h"""
    nx=nx or {'':10,'.lod1':7,'.lod2':4}[m.lv]; ny={'':3,'.lod1':2,'.lod2':1}[m.lv]; d=np.array(d,float); d/=np.linalg.norm(d); D=np.array([d[0],0,d[1]]); N=np.array([-d[1],0,d[0]])
    u,t=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1)); u,t=u.ravel(),t.ravel(); s=np.sin(u*2*np.pi*.95+t*.5)*amp*np.sqrt(u)*1.5; ds=np.cos(u*2*np.pi*.95+t*.5)*amp*2*np.pi*.95*1.5*np.sqrt(u)/w
    P=np.array(top)+D*(u*w*(1-.03*np.cos(t*3)))[:,None]+N*s[:,None]; P[:,1]-=t*h*(1-.06*u)+sag*h*u**1.6*.9-.02*h*np.sin(u*6)
    n=N-D*ds[:,None]; n/=np.linalg.norm(n,axis=1,keepdims=True); f=[]
    for j in range(ny):
        for i in range(nx): a=j*(nx+1)+i; f+=[[a,a+nx+1,a+1],[a+1,a+nx+1,a+nx+2]]
    fold=(.90+.13*np.cos(u*2*np.pi*1.6)); col=np.c_[((MAG*fold[:,None]/255).clip(0,1))**2.2,np.ones(len(u))]
    m.add(np.c_[P,n,uvp(m,u,t,True)],f,col); m.log.append('cloth')
def pole(m,b,top,r=.017,knob=True):
    """tapered pole with two rings and a knob from b up to y=top"""
    k={'':8,'.lod1':6,'.lod2':5}[m.lv]; H=top-b[1]; pr=[(0,r*1.15),(H-.012,r*.85)]
    if m.lv!='.lod2': pr=[(0,r*1.15),(H*.52,r),(H*.52,r*1.4),(H*.52+.012,r*1.4),(H*.52+.012,r*.95),(H-.022,r*.85)]+([(H-.022,r*1.35),(H-.004,r*1.3)] if knob else [])
    pr.append((H,r*.4)); V=[];F=[]; a=np.linspace(0,2*np.pi,k+1)
    for i,(y,rr) in enumerate(pr): V.append(np.c_[b[0]+rr*np.cos(a),np.full(k+1,b[1]+y),b[2]+rr*np.sin(a),np.cos(a),np.zeros(k+1),np.sin(a),uvp(m,np.abs(a/np.pi-1),np.full(k+1,1-y/H),False)])
    for i in range(len(pr)-1):
        for j in range(k): q=i*(k+1)+j; F+=[[q,q+k+1,q+1],[q+1,q+k+1,q+k+2]]
    m.add(np.concatenate(V),F,(np.array([150,98,52])/255)**2.2); m.log.append('pole')
def rays(m,O):
    import trimesh
    T=trimesh.Trimesh(m.p,m.f,process=False); L,r,t=T.ray.intersects_location(O,np.tile([0,-1.,0],(len(O),1)),multiple_hits=True); b=np.full(len(O),-1); h=np.full(len(O),-9.)
    for l,i,j in zip(L,r,t):
        if l[1]>h[i]: h[i]=l[1]; b[i]=j
    return h,b
def uvat(m,O,h,b):
    import trimesh
    P=np.c_[O[:,0],h,O[:,2]]; w=trimesh.triangles.points_to_barycentric(m.p[m.f[b]],P); return (m.v[m.f[b]][:,:,6:8]*w[:,:,None]).sum(1)
def window(m,lo,hi,w,d,k=5,seed=1):
    """x/z window (w x d) on a roof where the texture runs on without a seam: centre and affine (x,z)->uv"""
    if m.c is not None: return None
    g=np.random.default_rng(seed); best=(9,); a=np.linspace(-.5,.5,k); X,Z=np.meshgrid(a*w,a*d); 
    C=g.uniform(lo,hi,(700,2)); O=np.concatenate([np.c_[c[0]+X.ravel(),np.full(k*k,3.),c[1]+Z.ravel()] for c in C]); H,B=rays(m,O)
    for i,c in enumerate(C):
        q=slice(i*k*k,(i+1)*k*k); 
        if (B[q]<0).any(): continue
        uv=uvat(m,O[q],H[q],B[q]); A=np.c_[O[q][:,[0,2]]-c,np.ones(k*k)]; s_,*_=np.linalg.lstsq(A,uv,rcond=None); r=np.abs(A@s_-uv).max()+(.05 if np.ptp(uv,0).max()<.004 else 0)
        if r<best[0]: best=(r,c,s_)
    m.log.append('win %.4f'%best[0]); return best+(w,d)
def tile(m,c,w,d,plane,W,nx=1,nz=1):
    """tile sheet (w x d around c in x/z) on plane(x,z)->y with the texture of window W"""
    a=np.linspace(-.5,.5,nx+1); b=np.linspace(-.5,.5,nz+1); X,Z=[t.ravel() for t in np.meshgrid(a*w,b*d)]; P=np.c_[X+c[0],plane(X+c[0],Z+c[1]),Z+c[1]]
    f=[]; 
    for j in range(nz):
        for i in range(nx): q=j*(nx+1)+i; f+=[[q,q+nx+1,q+1],[q+1,q+nx+1,q+nx+2]]
    e1=P[1]-P[0]; e2=P[nx+1]-P[0]; n=np.cross(e2,e1); n/=np.linalg.norm(n); 
    uv=np.c_[X*W[3],Z*W[4],np.ones(len(X))]@W[2]; m.add(np.c_[P,np.tile(n,(len(P),1)),uv],f); m.log.append('tile')
def shingle(m,x0,x1,z0,z1,plane,W,up=.018):
    """one roof tile: tucked in at the top edge, standing `up` proud at the lower edge, with side faces"""
    P=np.array([[x0,plane(x0,z0)-.004,z0],[x1,plane(x1,z0)-.004,z0],[x1,plane(x1,z1)+up,z1],[x0,plane(x0,z1)+up,z1]]); D=P-[0,.05,0]
    u=np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])*.96
    def quad(p,uu):
        n=np.cross(p[2]-p[0],p[1]-p[0]); n/=np.linalg.norm(n); n=n if n@(p.mean(0)-(P.mean(0)-[0,.1,0]))>0 else -n
        uv=np.c_[uu[:,0]*W[3],uu[:,1]*W[4],np.ones(4)]@W[2]; g=np.cross(p[1]-p[0],p[2]-p[0]); m.add(np.c_[p,np.tile(n,(4,1)),uv],[[0,1,2],[0,2,3]] if g@n>0 else [[0,2,1],[0,3,2]])
    quad(P,u)
    for a,b in ((3,2),(0,3),(2,1)): quad(np.array([P[a],P[b],D[b],D[a]]),np.array([u[a],u[b],u[b]*.93,u[a]*.93]))
    m.log.append('shingle')
def run(jobs):
    A=[]
    for n,fn in jobs.items():
        base=None
        for lv in ('','.lod1','.lod2'):
            if not os.path.exists(S+'d/'+n+lv+'.v'): continue
            m=M(n,lv,base); m.orig_im=m.im; fn(m); A+=m.write(); print(n+lv,'; '.join(m.log))
            if lv=='': base=m
    subprocess.run(['node',S+'save.mjs']+A,check=True,stdout=subprocess.DEVNULL)
