"""Parts -> visible triangles -> one packed atlas -> colour and relief textures -> raw files for save.mjs"""
import numpy as np, numba as nb, trimesh, time, json, os
from PIL import Image
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from .geo import N
from .mats import fbm,vn,ss,mix,A
class Scene:
    def __init__(s,T): s.s=rtcs.EmbreeScene(); s.n=len(T); TriangleMesh(s.s,T.astype(np.float32)); s.T=T
    def hit(s,O,D,far=1e30): return s.s.run(O.astype(np.float32),D.astype(np.float32),dists=np.full(len(O),far,np.float32),query='OCCLUDED')>=0 if 0 else s.s.run(O.astype(np.float32),D.astype(np.float32),dists=np.full(len(O),far,np.float32),query='INTERSECT')>=0
    def first(s,O,D,far=1e30):
        r=s.s.run(O.astype(np.float32),D.astype(np.float32),dists=np.full(len(O),far,np.float32),output=1); return r['primID'],r['u'],r['v'],r['tfar']
def ground(y,r=6.): return np.array([[[-r,y,-r],[-r,y,r],[r,y,r]],[[-r,y,-r],[r,y,r],[r,y,-r]]],float)
def dirs(n,cos=True): k=np.arange(n); a=k*2.399963; z=np.sqrt(1-(k+.5)/n) if cos else 1-(k+.5)/n; r=np.sqrt(1-z*z); return np.stack([r*np.cos(a),r*np.sin(a),z],1)
def basis(n): u=np.where(np.abs(n[:,1:2])<.9,[[0,1.,0]],[[1.,0,0]]); t=N(np.cross(u,n)); return t,np.cross(n,t)
def soup(parts,d,sel=lambda p:True):
    """all triangles of a detail level: dict of arrays"""
    K=[p for p in parts if sel(p)]; a=[p.arr(d) for p in K]; return dict(P=np.concatenate([x[0] for x in a]),N=np.concatenate([x[1] for x in a]),L=np.concatenate([x[2] for x in a]),U=np.concatenate([x[3] for x in a]),C=np.concatenate([x[4] for x in a]),I=np.concatenate([np.full(len(x[4]),p.id) for p,x in zip(K,a)]))
def visible(parts,S,y0,rays=40,low=-.12,full=None,need=2):
    """triangles that can be seen from outside, not from below (moving parts: from everywhere)"""
    full=full or S; mv=np.array([p.move for p in parts]); ok=np.zeros(len(S['P']),bool); n=N(np.cross(S['P'][:,1]-S['P'][:,0],S['P'][:,2]-S['P'][:,0])); good=np.linalg.norm(np.cross(S['P'][:,1]-S['P'][:,0],S['P'][:,2]-S['P'][:,0]),axis=1)>1e-9
    Wb=np.array([[1,1,1],[4,1,1],[1,4,1],[1,1,4],[8,8,1],[8,1,8],[1,8,8],[20,1,1],[1,20,1],[1,1,20]],float); Wb/=Wb.sum(1,keepdims=True); D=dirs(rays,False)
    for m in (False,True):
        k=np.where((mv[S['I']]==m)&good)[0]
        if not len(k): continue
        T=full['P'][mv[full['I']]==m]; sc=Scene(np.concatenate([T,ground(y0)]) if not m else T); ar=np.linalg.norm(np.cross(S['P'][k][:,1]-S['P'][k][:,0],S['P'][k][:,2]-S['P'][k][:,0]),axis=1)/2
        fine=np.array([[i,j,11-i-j] for i in range(1,10) for j in range(1,11-i)],float)/11
        for kk,wb in ((k[ar<.002],Wb),(k[ar>=.002],np.r_[Wb,fine])):       # large triangles: look at many places
            if not len(kk): continue
            P=np.einsum('ij,tjk->tik',wb,S['P'][kk]).reshape(-1,3); nn=np.repeat(n[kk],len(wb),0); t,b=basis(nn); esc=np.zeros(len(P))
            for d in D: q=t*d[0]+b*d[1]+nn*d[2]; esc+=~sc.hit(P+nn*.0006,q)&((q[:,1]>low)|m)
            ok[kk]=esc.reshape(len(kk),-1).sum(1)>=need
    return ok
def comps(parts,S,ok):
    """texture islands: visible triangles of a chart that hang together. returns island per triangle"""
    key=lambda i,c,u:(i,c,round(u[0]*2e4),round(u[1]*2e4)); src=lambda p:p.id if p.like is None else p.like
    par={}
    def f(x):
        while par.setdefault(x,x)!=x: par[x]=par[par[x]]; x=par[x]
        return x
    ks=[]
    for t in np.where(ok)[0]:
        i=src(parts[S['I'][t]]); k=[key(i,S['C'][t],S['U'][t,j]) for j in range(3)]; ks.append((t,k)); e=[tuple(sorted((k[j],k[(j+1)%3]))) for j in range(3)]
        for q in e: a,b=f(('t',i,S['C'][t],tuple(sorted(k)))),f(q); par[a]=b
    lab={}; out=np.full(len(ok),-1)
    for t,k in ks: out[t]=lab.setdefault(f(('t',src(parts[S['I'][t]]),S['C'][t],tuple(sorted(k)))),len(lab))
    return out,len(lab)
@nb.njit(cache=True)
def _sky(w,h,TX):
    """skyline packing; rects sorted by the caller. returns positions, or -1 when full"""
    n=len(w); X=np.zeros(n,np.int64);Y=np.zeros(n,np.int64); H=np.zeros(TX,np.int64)
    for i in range(n):
        best=1<<60;bx=-1; x=0
        while x+w[i]<=TX:
            m=0;j=x;last=x
            while j<x+w[i]:
                if H[j]>m: m=H[j]
                j+=1
            if m+h[i]<=TX:
                waste=0
                for j in range(x,x+w[i],2): waste+=2*(m-H[j])
                s=(m+h[i])*w[i]*2+waste
                if s<best: best=s;bx=x;by=m
            nx=x+1
            while nx<TX and H[nx]==H[x]: nx+=1
            x=nx
        if bx<0: X[i]=-1; return X,Y
        X[i]=bx;Y[i]=by
        for j in range(bx,bx+w[i]): H[j]=by+h[i]
    return X,Y
def pack(sz,TX,pad):
    """sz n*2 chart sizes in units -> (scale, pos, turned)"""
    turn=sz[:,1]>sz[:,0]; z=np.where(turn[:,None],sz[:,::-1],sz); lo,hi=1.,4000.; best=None
    for _ in range(18):
        k=(lo+hi)/2; w=np.ceil(z[:,0]*k).astype(np.int64)+2*pad+1; h=np.ceil(z[:,1]*k).astype(np.int64)+2*pad+1; o=np.lexsort((-w,-h))
        if w.max()>TX or (w*h).sum()>TX*TX: hi=k; continue
        X,Y=_sky(w[o],h[o],TX)
        if X.min()<0: hi=k
        else: lo=k; p=np.zeros((len(w),2)); p[o]=np.stack([X,Y],1); best=(k,p+pad+.5,turn)
    return best
def atlas(parts,S,isl,n,TX,pad,extra=None):
    """uv in texels for every visible triangle of S (and of 'extra', a coarser level with the same charts)"""
    src=lambda p:p.id if p.like is None else p.like; ds=np.ones(n); lo=np.full((n,2),1e9);hi=np.full((n,2),-1e9); v=np.where(isl>=0)[0]
    np.minimum.at(lo,np.repeat(isl[v],3),S['U'][v].reshape(-1,2)); np.maximum.at(hi,np.repeat(isl[v],3),S['U'][v].reshape(-1,2)); ds[isl[v]]=[parts[i].dens*(parts[i].__dict__.get('dens0',1.) if c==0 else 1.) for i,c in zip(S['I'][v],S['C'][v])]
    if extra:
        E,ok=extra; ei=np.full(len(ok),-1); d={}
        for t in v: d.setdefault((src(parts[S['I'][t]]),S['C'][t]),[]).append(t)
        for t in np.where(ok)[0]:
            c=d.get((src(parts[E['I'][t]]),E['C'][t]))
            if c is None: ok[t]=False; continue
            m=E['U'][t].mean(0); q=S['U'][c]; dd=((q.mean(1)-m)**2).sum(1); inside=np.array([_in(x,m) for x in q]); k=c[int(np.argmin(dd-1e3*inside))]; ei[t]=isl[k]
        w=np.where(ei>=0)[0]; np.minimum.at(lo,np.repeat(ei[w],3),E['U'][w].reshape(-1,2)); np.maximum.at(hi,np.repeat(ei[w],3),E['U'][w].reshape(-1,2))
    fl=np.unique(isl[v][[bool(parts[i].__dict__.get('flag')) for i in S['I'][v]]]); lo[fl]-=20.5/TX; hi[fl]+=20.5/TX        # empty rim round the flag: no player colour on its neighbours
    k,pos,turn=pack((hi-lo)*ds[:,None],TX,pad)
    def uv(Q,ii):
        o=np.zeros((len(ii),3,2)); w=np.where(ii>=0)[0]; q=(Q['U'][w]-lo[ii[w]][:,None])*(k*ds[ii[w]])[:,None,None]; tn=turn[ii[w]]; hx=((hi-lo)[:,0]*ds*k)[ii[w]]; q=np.where(tn[:,None,None],np.stack([q[...,1],hx[:,None]-q[...,0]],-1),q); o[w]=q+pos[ii[w]][:,None]; return o
    print('  atlas',TX,'islands',n,'scale',round(k),'texel/unit, fill',round(float(((hi-lo)*ds[:,None]*k).prod(1).sum()/TX/TX),2)); return uv(S,isl),(uv(extra[0],ei) if extra else None)
def _in(t,p): a,b,c=t; s=lambda u,v:(v[0]-u[0])*(p[1]-u[1])-(v[1]-u[1])*(p[0]-u[0]); x,y,z=s(a,b),s(b,c),s(c,a); return (x>=0)==(y>=0)==(z>=0)
@nb.njit(cache=True)
def raster(uv,TX,pad):
    I=np.full((TX,TX),-1,np.int32); W=np.zeros((TX,TX,2),np.float32); D=np.full((TX,TX),1e9,np.float32)
    for f in range(len(uv)):
        a,b,c=uv[f,0],uv[f,1],uv[f,2]; den=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(den)<1e-7: continue
        l0=np.sqrt((c[0]-b[0])**2+(c[1]-b[1])**2)/abs(den);l1=np.sqrt((c[0]-a[0])**2+(c[1]-a[1])**2)/abs(den);l2=np.sqrt((b[0]-a[0])**2+(b[1]-a[1])**2)/abs(den)
        for y in range(max(0,int(min(a[1],b[1],c[1])-pad)),min(TX,int(max(a[1],b[1],c[1])+pad)+1)):
            for x in range(max(0,int(min(a[0],b[0],c[0])-pad)),min(TX,int(max(a[0],b[0],c[0])+pad)+1)):
                px=x+.5;py=y+.5; w1=((px-a[0])*(c[1]-a[1])-(c[0]-a[0])*(py-a[1]))/den; w2=((b[0]-a[0])*(py-a[1])-(px-a[0])*(b[1]-a[1]))/den; w0=1-w1-w2; d=max(0.,max(-w0/l0,-w1/l1,-w2/l2))
                if d<pad and d<D[y,x]: D[y,x]=d; I[y,x]=f; W[y,x,0]=w1; W[y,x,1]=w2
    return I,W,D
@nb.njit(cache=True)
def segd(P,E):
    o=np.empty(len(P))
    for i in range(len(P)):
        m=1e9
        for j in range(len(E)):
            ax,ay,az=E[j,0];dx,dy,dz=E[j,1,0]-ax,E[j,1,1]-ay,E[j,1,2]-az; l=dx*dx+dy*dy+dz*dz+1e-12; px,py,pz=P[i,0]-ax,P[i,1]-ay,P[i,2]-az; t=min(1.,max(0.,(px*dx+py*dy+pz*dz)/l)); d=(px-t*dx)**2+(py-t*dy)**2+(pz-t*dz)**2
            if d<m: m=d
        o[i]=np.sqrt(m)
    return o
class C: pass
def fill(img,cov):
    """pull-push: spread colours into the gaps between islands"""
    L=[(img*cov[...,None],cov.astype(np.float32))]
    while L[-1][0].shape[0]>1: a,c=L[-1]; f=lambda x:x[::2,::2]+x[1::2,::2]+x[::2,1::2]+x[1::2,1::2]; L.append((f(a),f(c)))
    o=None
    for a,c in L[::-1]:
        m=c>1e-6; v=a/np.maximum(c,1e-6)[...,None]
        if o is not None: v=np.where(m[...,None],v,np.repeat(np.repeat(o,2,0),2,1))
        o=v
    return o
def bake(parts,S,uv,y0,TX,SS=2,rays=(20,36),near=.07,far=.7,pad=5,out='out',name='x',normal=True,shade=.86,lights=()):
    t0=time.time(); tk=lambda x:print('   ',x,round(time.time()-t0,1),flush=True); v=np.where(uv.any((1,2)))[0]; first=np.unique([(parts[i].like is None) for i in S['I'][v]]) ; keep=np.array([parts[i].like is None for i in S['I'][v]]); vb=v[keep]; X=TX*SS; I,W,D=raster(uv[vb]*SS,X,pad*SS+.5); yy,xx=np.where(I>=0); f=vb[I[yy,xx]]; w=W[yy,xx].astype(float); w=np.stack([1-w.sum(1),w[:,0],w[:,1]],1)
    ip=lambda a:np.einsum('ij,ijk->ik',w,a[f]); P=ip(S['P']); cl=np.clip(w,0,1);cl/=cl.sum(1,keepdims=True); Nn=N(np.einsum('ij,ijk->ik',cl,S['N'][f])); L=ip(S['L']); pid=S['I'][f]
    # occlusion on every second texel
    full=S; mv=np.array([p.move for p in parts]); rep=((yy//SS)*TX+xx//SS); od=np.lexsort((D[yy,xx],rep)); ky=np.stack([rep,f],1)[od]; new=np.r_[True,(ky[1:]!=ky[:-1]).any(1)]; # one sample per output texel and triangle
    g=np.empty(len(od),int); g[od]=np.cumsum(new)-1; s=od[new]; Ps,Ns=np.einsum('ij,ijk->ik',cl[s],S['P'][f[s]]),Nn[s]; an=np.zeros(len(s));af=np.zeros(len(s)); fn=N(np.cross(S['P'][f[s]][:,1]-S['P'][f[s]][:,0],S['P'][f[s]][:,2]-S['P'][f[s]][:,0]))
    for m in (False,True):
        k=np.where(mv[pid[s]]==m)[0]
        if not len(k): continue
        T=S['P'][mv[S['I']]==m]; sc=Scene(np.concatenate([T,ground(y0)]) if not m else T); rng=np.random.default_rng(5); ro=rng.random(len(k))*2*np.pi; co,si=np.cos(ro)[:,None],np.sin(ro)[:,None]; t,b=basis(Ns[k]); t,b=t*co+b*si,b*co-t*si; org=Ps[k]+fn[k]*.0012+Ns[k]*.0004
        for n_,rg,acc in ((rays[0],near,an),(rays[1],far,af)):
            e=np.zeros(len(k))
            for d in dirs(n_): e+=~sc.hit(org,t*d[0]+b*d[1]+Ns[k]*d[2],rg)
            acc[k]=e/n_
    an,af=an[g],af[g]; print('  occlusion',len(s),round(time.time()-t0,1),flush=True)
    col=np.zeros((len(f),3)); nrm=np.zeros((len(f),3)); nrm[:,2]=1
    tk('axes')
    # texture axes in space (per triangle)
    a,b,c=uv[f].transpose(1,0,2)*SS; d1,d2=b-a,c-a; det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(np.abs(det)<1e-9,1e-9,det); g_=lambda Q:(((Q[f][:,1]-Q[f][:,0])*d2[:,1:2]-(Q[f][:,2]-Q[f][:,0])*d1[:,1:2])/det[:,None],(-(Q[f][:,1]-Q[f][:,0])*d2[:,:1]+(Q[f][:,2]-Q[f][:,0])*d1[:,:1])/det[:,None])
    Pu,Pv=g_(S['P']); Lu,Lv=g_(S['L']); lu,lv=np.linalg.norm(Pu,axis=1)+1e-9,np.linalg.norm(Pv,axis=1)+1e-9
    tk('shade')
    od=np.argsort(pid,kind='stable'); cut=np.flatnonzero(np.r_[True,np.diff(pid[od])>0,True])
    for q0,q1 in zip(cut[:-1],cut[1:]):
        k=od[q0:q1]; p=parts[pid[k[0]]]; M=p.mat; x=C(); x.P,x.N,x.L,x.seed,x.tone,x.info=P[k],Nn[k],L[k],p.seed,p.tone,p.info; x.e=segd(x.P,p.edges) if len(p.edges) else np.full(len(k),1.)
        if p.__dict__.get('grain')=='v': x.L=x.L[:,[2,1,0]]                                    # grain upwards on wall slabs
        c0=M.col(x)*p.tone; ao=af[k]; near_=an[k]; no=vn(x.P,38,p.seed+9); 
        if M.light is not None and M.wear and len(p.edges): ed=np.exp(-(x.e/M.w)**2)*M.wear*(.35+.9*ss(.25,.7,no))*ss(.25,.7,near_); c0=mix(c0,M.light,np.clip(ed,0,1))
        sh=np.clip(1-(.62*ao+.38)*(.55*near_+.45),0,1)**1.05*M.st; sh=np.clip(sh*1.12*shade,0,.9)[:,None]; c0=c0*(1-sh*(1-M.cav)*1.12)
        if not p.__dict__.get('flag'): c0=c0*(1+.10*x.N[:,1:2]); gr=ss(.10,0,x.P[:,1]-y0+.03*(no-.5)) if not p.move else 0; c0=mix(c0,c0*A(.74,.68,.55),gr*.8)
        for lp,lr,lc in lights:                                              # painted fire light on the faces turned to it
            d=np.asarray(lp)-x.P; r=np.linalg.norm(d,axis=1); g_l=np.clip(1-r/lr,0,1)**1.4*np.clip((x.N*d).sum(1)/np.maximum(r,1e-6)*.8+.35,0,1)*float(M.st>.35 and not p.__dict__.get('flag')); c0=mix(c0,A(*lc)*(.40+.80*c0.max(1,keepdims=True)/255),np.clip(g_l*.85,0,.75))
        col[k]=c0
        if normal and M.rel is not None:
            LL=x.L; e=.0032; fx=(lambda Q:Q[:,[2,1,0]]) if p.__dict__.get('grain')=='v' else (lambda Q:Q); h0=M.rel(x,LL); hu=M.rel(x,LL+fx(Lu[k]/lu[k][:,None])*e); hv=M.rel(x,LL+fx(Lv[k]/lv[k][:,None])*e); gx=np.clip((hu-h0)/e,-.9,.9); gy=np.clip((hv-h0)/e,-.9,.9); nrm[k]=N(np.stack([-gx,gy,np.ones(len(k))],1))
    tk('images')
    img=np.zeros((X,X,3),np.float32); nm=np.zeros((X,X,3),np.float32); cv=np.zeros((X,X),np.float32); img[yy,xx]=np.clip(col,0,255); nm[yy,xx]=nrm; cv[yy,xx]=1; ds=lambda a:a.reshape((TX,SS,TX,SS)+a.shape[2:]).mean((1,3)); c1=ds(cv); im=ds(img)/np.maximum(c1,1e-6)[...,None]; n1=ds(nm); im=fill(im,c1>0); n1=fill(np.where((c1>0)[...,None],n1/np.maximum(c1,1e-6)[...,None],0),c1>0); n1=N(n1)
    fg=np.zeros((TX,TX),bool); q=np.array([bool(p.__dict__.get('flag')) for p in parts])[pid]; fg[yy[q]//SS,xx[q]//SS]=True
    for _ in range(9): fg=fg|np.roll(fg,1,0)|np.roll(fg,-1,0)|np.roll(fg,1,1)|np.roll(fg,-1,1)
    im[...,2]=np.where(fg,im[...,2],np.minimum(im[...,2],im[...,1]*1.03+2))          # nothing but the flag may come near magenta
    sv=lambda a,s:Image.fromarray(np.clip(a+.5,0,255).astype(np.uint8)).save(f'{out}/{name}_{s}.png'); sv(im,'color'); sv(n1*127.5+127.5,'normal') if normal else None; print('  baked',len(f),'texels',round(time.time()-t0,1),'s',flush=True); return im
NODES={}; IDS={}; SCALE=1.; SHIFT=np.zeros(3)                                                 # model units -> tiles, plot centre at the origin
def write(out,name,S,uv,TX,**meta):
    """raw arrays in tiles; moving parts (NODES of the building) go last, each into a node of its own (not in the far level)"""
    v=np.where(uv.any((1,2)))[0]; mv=[] if name.endswith('.lod2') else list(NODES); w=np.array([mv.index(IDS[i]) if IDS.get(i) in mv else -1 for i in S['I'][v]]); v=v[np.argsort(w,kind='stable')]; w=np.sort(w); P=(S['P'][v].reshape(-1,3)+SHIFT)*SCALE; n=S['N'][v].reshape(-1,3).copy(); meta['moves']=[]
    for i,m in enumerate(mv):
        a,b=np.searchsorted(w,[i,i+1])*3
        if a==b: continue
        q=NODES[m]; y=q['yaw']; R=np.array([[np.cos(y),0,-np.sin(y)],[0,1,0],[np.sin(y),0,np.cos(y)]]); c=(q['pos']+SHIFT)*SCALE; P[a:b]=(P[a:b]-c)@R.T; n[a:b]=n[a:b]@R.T; meta['moves'].append(dict(name=m,start=int(a),end=int(b),pos=c.tolist(),yaw=y,extras=q['extras']))
    P=P.astype('<f4'); n=n.astype('<f4'); u=(uv[v]/TX).reshape(-1,2).astype('<f4'); open(f'{out}/{name}.bin','wb').write(np.concatenate([P.ravel(),n.ravel(),u.ravel()]).tobytes()); json.dump(dict(n=len(P),**meta),open(f'{out}/{name}.json','w')); print(' ',name,'triangles',len(v))
