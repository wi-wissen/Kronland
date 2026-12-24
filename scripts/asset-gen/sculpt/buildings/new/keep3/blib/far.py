"""Far level (lod2) and the usual three output levels. The far level keeps the parts without bevels; small stones and windows
become plain boxes painted with the fine model."""
import numpy as np,json,os,time,collections
from .geo import *
from .parts import Wall,Y
from . import bake as K
def window_slabs(P,p,glass,mat='stone',shut=2.25,skip=lambda T,n:False,grow=.03):
    """one slab over every window (found by its glass)"""
    for q in P:
        if q.group!='win' or q.mat is not glass or not len(q.arr(1)[0]): continue
        a=q.arr(1); T,n=a[0],a[1][-1,0]
        if skip(T,n): continue
        V=T.reshape(-1,3); u=np.cross([0,1.,0],n); s=V@u; w=(s.max()-s.min())/2; h=np.ptp(V[:,1])/2; m=u*(s.max()+s.min())/2+Y*(V[:,1].max()+V[:,1].min())/2+n*(V@n).max(); W_=Wall(m,u); ww=w*(shut if q.__dict__.get('shut') else 1.)+grow; p.slab(W_,[[-ww,-h-.022],[ww,-h-.022],[ww,h+.026],[-ww,h+.026]],-.01,.022,mat)
def far(P,proxy,S0,u0,S1,v1,u1,img,G,out,name,TX,material,T2=256,keep=lambda p:True,dens=2.1,q=90,extra=(),lod='lod2'):
    """proxy = parts (B.parts) that replace what 'keep' drops; both painted from the fine model (S0,u0,img)"""
    Q=proxy
    for r in Q: r.dens=dens if r.dens==1 else r.dens
    SP=K.soup(Q,1); sel=v1&np.array([(P[i].lod2 if lod=='lod2' else P[i].lod1) and keep(P[i]) for i in S1['I']]); A1={k:S1[k][sel] for k in S1}; al={k:np.concatenate([A1[k],SP[k]+(len(P) if k=='I' else 0)]) for k in A1}; AP=P+Q
    for k,r in enumerate(Q): r.id=len(P)+k
    dn={}                                                                   # own texture density for the far level
    vis=K.visible(AP,al,G); vis[:len(A1['I'])]&=True; isl,n=K.comps(AP,al,vis); uv,_=K.atlas(AP,al,isl,n,T2,1); SS=4; X=T2*SS; v=np.where(uv.any((1,2)))[0]; v=v[[AP[i].like is None for i in al['I'][v]]]; I,W,D=K.raster(uv[v]*SS,X,SS*1.+.5); yy,xx=np.where(I>=0); f=v[I[yy,xx]]; w=W[yy,xx]; w=np.stack([1-w.sum(1),w[:,0],w[:,1]],1); w=np.clip(w,0,1); w/=w.sum(1,keepdims=True); na=len(A1['I']); own=f<na
    def samp(u): x=np.clip(u-.5,0,TX-1.001); a=x.astype(int); t=x-a; g=lambda i,j:img[a[:,1]+j,a[:,0]+i]; return (g(0,0)*(1-t[:,:1])+g(1,0)*t[:,:1])*(1-t[:,1:])+(g(0,1)*(1-t[:,:1])+g(1,1)*t[:,:1])*t[:,1:]
    c=np.zeros((len(f),3)); c[own]=samp(np.einsum('ij,ijk->ik',w[own],u1[sel][f[own]])); o=~own; Pp=np.einsum('ij,ijk->ik',w[o],al['P'][f[o]]); Nn=al['N'][f[o],0]; vv=np.where(u0.any((1,2)))[0]; sc=K.Scene(S0['P'][vv]); mis=np.ones(o.sum(),bool); cc=np.zeros((o.sum(),3))
    fl=np.array([P[i].group in ('flag','prop','pole') for i in S0['I'][vv]])
    pr,a,b,_=sc.first(Pp+Nn*.045,-Nn,.12); mis=(pr<0)|fl[np.maximum(pr,0)]; tr=vv[np.maximum(pr,0)]; u=u0[tr]; cc=samp(u[:,0]*(1-a-b)[:,None]+u[:,1]*a[:,None]+u[:,2]*b[:,None]); cc[mis]=np.median(cc[~mis],0)*.8 if (~mis).any() else 80; c[o]=cc; print('  far: rays missed',mis.mean().round(3))
    im=np.zeros((X,X,3),np.float32); cv=np.zeros((X,X),np.float32); im[yy,xx]=c; cv[yy,xx]=1; ds=lambda a:a.reshape((T2,SS,T2,SS)+a.shape[2:]).mean((1,3)); c1=ds(cv); im=K.fill(ds(im)/np.maximum(c1,1e-6)[...,None],c1>0); flm=np.zeros((T2,T2),bool); fq=np.array([bool(r.__dict__.get('flag')) for r in AP])[al['I'][f]]; flm[yy[fq]//SS,xx[fq]//SS]=True; flm=flm|np.roll(flm,1,0)|np.roll(flm,-1,0)|np.roll(flm,1,1)|np.roll(flm,-1,1); im[...,2]=np.where(flm,im[...,2],np.minimum(im[...,2],im[...,1]*1.10+2)); K.Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(f'{out}/{name}.{lod}_color.png')
    K.write(out,name+'.'+lod,al,uv,T2,material=material,node=name+'.'+lod+'_uv',color=True,names=dict(color=name+'.'+lod+'_baked_color'),q=q,chroma='4:4:4')
    vi=uv.any((1,2)); g=collections.Counter(AP[i].group for i in al['I'][vi]); print('  '+lod,dict(g))
def export(b,G,name,material,proxy,keep,quick=False,TX=1024,out='out',q=90,qn=88,noblock=('deck','core'),low=-.12,T2=256,tiles=None,dens=2.1,mid=None):
    """all three levels of building b; writes raw files for save.mjs"""
    t=time.time(); P=b.parts; os.makedirs(out,exist_ok=True); S0,S1=K.soup(P,0),K.soup(P,1,lambda p:p.lod1); v0=K.visible(P,S0,G,low=low); v1=K.visible(P,S1,G,low=low)
    for S,v in ((S0,v0),(S1,v1)): v|=np.isin(S['I'],[p.id for p in P if p.group in noblock and p.group!='core'])&(S['N'][:,0,1]>-.1)
    src=np.array([p.id if p.like is None else p.like for p in P]); own=np.array([p.like is None for p in P])
    for S,v in ((S0,v0),(S1,v1)):                                           # shared texture: the first copy needs every triangle that any copy shows
        cnt=np.zeros(len(P),int); idx=np.empty(len(v),int)
        for t_,i in enumerate(S['I']): idx[t_]=cnt[i]; cnt[i]+=1
        key=src[S['I']]*10000+idx; v|=np.isin(key,key[v&~own[S['I']]])&own[S['I']]
    print('parts',len(P),'triangles',len(v0),v0.sum(),'lod1',len(v1),v1.sum(),round(time.time()-t,1)); print(dict(collections.Counter(P[i].group for i in S0['I'][v0])))
    V=S0['P'][v0].reshape(-1,3); lo,hi=V.min(0),V.max(0); K.XF[:]=[1.902/(hi[1]-lo[1]),np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2])]                # size and position of the old files: height 1.902, centred
    if tiles: k=tiles[0]*tiles[1]/max(hi[0]-lo[0],hi[2]-lo[2]); print('in the game: %.2f x %.2f tiles, %.2f high'%((hi[0]-lo[0])*k,(hi[2]-lo[2])*k,(hi[1]-lo[1])*k))
    fv=np.concatenate([p.arr(0)[0].reshape(-1,3) for p in P if p.__dict__.get('flag')]); json.dump([((f(fv,axis=0)-K.XF[1])*K.XF[0]).tolist() for f in (np.min,np.max)],open(f'{out}/{name}.flag.json','w'))
    isl,n=K.comps(P,S0,v0); u0,u1=K.atlas(P,S0,isl,n,TX,1,(S1,v1)); img=K.bake(P,S0,u0,G,TX,SS=1 if quick else 2,rays=(8,14) if quick else (20,36),out=out,name=name)
    K.write(out,name,S0,u0,TX,material=material,node='Mesh_0',q=q,qn=qn,chroma='4:4:4',color=True,normal=True,names=dict(color='Image_0',normal='normal')); K.write(out,name+'.lod1',S1,u1,TX,material=material,node='Mesh_0') if not mid else far(P,mid[0],S0,u0,S1,v1&u1.any((1,2)),u1,img,G,out,name,TX,material,T2=512,keep=mid[1],dens=1.1,lod='lod1')
    V=S0['P'][v0].reshape(-1,3); print('bbox',lo.round(3),hi.round(3)); far(P,proxy,S0,u0,S1,v1&u1.any((1,2)),u1,img,G,out,name,TX,material,keep=keep,T2=T2,dens=dens); print('total',round(time.time()-t,1))
