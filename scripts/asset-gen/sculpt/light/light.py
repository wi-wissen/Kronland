"""light.py figures/<name>.json [step ...]     one command: master GLB -> <out>/<Name>.glb (near) and <Name>.lod1.glb (far, with all clips)
steps: bones see near far check (all without argument; earlier results are read from work/<name>/). USAGE.txt explains the config."""
import sys,json,os,time,subprocess,pickle,numpy as np
import glb,qem,bones,parts,bake
HERE=os.path.dirname(os.path.abspath(__file__)); t0=time.time(); say=lambda *a:print('%5.0f s'%(time.time()-t0),*a,flush=True)
C=json.load(open(sys.argv[1])); NAME=C['name']; WK=os.path.join(HERE,'work',NAME); os.makedirs(WK,exist_ok=True); STEPS=sys.argv[2:] or ['bones','see','near','far','check']; path=lambda p:os.path.join(HERE,p); node=lambda *a:subprocess.run(['node',*a],check=True,cwd=HERE)
def load(p):
    if b'EXT_meshopt' in open(p,'rb').read(400000): node('unpack.mjs',p,WK+'/plain.glb'); p=WK+'/plain.glb'
    return glb.Figure(p)
f=load(path(C['master'])); H=np.ptp(f.P[:,1]); Y0=f.P[:,1].min(); R=(f.P-[0,Y0,0])/H; G,SH=parts.shells(f); FPS=30.; ngr=G.max()+1; first=np.zeros(ngr,int); first[G]=np.arange(len(G)); say('master',len(f.F),'triangles',len(f.P),'corners',len(f.names),'bones',SH.max()+1,'shells')
# ---- clips as world matrices; further clips may come from another file with the same rest pose
MH=np.ptp(bones.posed(f.world()@f.ibm,f.P,bones.dense(f.Jt,f.W,len(f.names)))[0][:,1]); GAME=24.                                                                    # the game samples 24 pictures/s: keys exactly there and at the end
grid=lambda d:np.r_[np.arange(int(np.ceil(d*GAME-1e-3)))/GAME,d]
W={n:f.world(n,np.arange(round(f.duration(n)*FPS)+1)/FPS) for n in f.clips if n in C.get('clips',f.clips)}; KEY={n:(grid(f.duration(n)),f.world(n,grid(f.duration(n)))) for n in W}
for x in C.get('extra',[]):
    e=load(path(x['file'])); r=e.world()[0]; q=f.world()[0]; d=e.duration(x['clip']); kb=[e.names.index(x.get('map',{}).get(n,n)) for n in f.names]; move=lambda t:e.world(x['clip'],t)[:,kb]@np.linalg.inv(r[kb])@q; W[x['clip']]=move(np.arange(round(d*FPS)+1)/FPS); KEY[x['clip']]=(grid(d),move(grid(d)))
for w in [*W.values(),*[k[1] for k in KEY.values()]]: z=np.linalg.norm(w[...,:3,:3],axis=-2).max(-1)<.01; w[...,:3,:3]*=~z[...,None,None]; low_=z&(w[...,1,3]<.35*MH); w[...,:3,3]=np.where(low_[...,None],[0,.5*MH,0],w[...,:3,3])   # hidden tools: size exactly 0 and off the ground, else the game measures them as a foot that stands still (strideSpeed)
REST=f.world()[0]; skin=lambda c,t:np.einsum('tbij,bjk->tbik',W[c][t],f.ibm)
def frames(n):
    """n frames spread over all clips, short ones at least 4"""
    o=[]; T=sum(min(len(w),110) for w in W.values())
    for c in sorted(W): k=max(4,round(n*min(len(W[c]),110)/T)); o+=[(c,int(t)) for t in np.linspace(0,len(W[c])-1,k+1)[:k]+(len(W[c])/k*.3)*0]
    return o
def sel(q,src=None):
    """region of the config -> mask over corners"""
    R,SH,Jq,Wq,NM=src or SRC; m=np.ones(len(R),bool)
    if 'shells' in q: m&=np.isin(SH,q['shells'])
    if 'box' in q: b=q['box']; m&=(R[:,0]>=b[0])&(R[:,0]<=b[1])&(R[:,1]>=b[2])&(R[:,1]<=b[3])&(R[:,2]>=b[4])&(R[:,2]<=b[5])
    if 'ball' in q: b=q['ball']; m&=np.linalg.norm(R-b[:3],axis=1)<b[3]
    if 'bones' in q: w=np.zeros(len(R)); [np.add(w,(Wq*(Jq==NM.index(n))).sum(1),out=w) for n in NM if any(n.startswith(p) for p in q['bones'])]; m&=w>q.get('share',.5)
    if q.get('mirror'): return m|sel({**{k:v for k,v in q.items() if k!='mirror'},**({'box':[-q['box'][1],-q['box'][0],*q['box'][2:]]} if 'box' in q else {}),**({'ball':[-q['ball'][0],*q['ball'][1:]]} if 'ball' in q else {})},src)
    return m
SRC=(R,SH,f.Jt,f.W,f.names)
def weight(key,src=None,G=G):
    w=np.ones(len((src or SRC)[0]))
    for q in C.get('regions',[]):
        if key in q: w[sel(q,src)]=q[key]
    o=np.zeros(G.max()+1); np.maximum.at(o,G,w); return o
if 'bones' in STEPS:
    b=C.get('bones',{}); s=np.concatenate([skin(c,[t]) for c,t in frames(70)]); may=[i for i,n in enumerate(f.names) if any(n.startswith(p) for p in b.get('may_go',[]))]
    KS,PAR,J,Wt,err=bones.reduce(f,s,H,may,b.get('limit',.0008),b.get('want',24),log=say,apart=b.get('apart',())); say('bones',len(f.names),'->',len(KS),'largest rms error of a corner %.4f heights'%err); pickle.dump((KS,PAR,J,Wt),open(WK+'/bones.pkl','wb'))
KS,PAR,J,Wt=pickle.load(open(WK+'/bones.pkl','rb')); NB=[f.names[k] for k in KS]
D=bones.dense(J,Wt,len(KS)); pose=lambda c,t:bones.posed(skin(c,t)[:,KS],f.P,D)/H
if 'see' in STEPS:                                                          # which triangles are ever seen, from the front or from behind
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    import trimesh
    vf=np.zeros(len(f.F));vb=np.zeros(len(f.F)); n=230; u=(np.arange(n)+.5)/n*1.7-.85; gx,gy=np.meshgrid(u,u); FR=frames(26)
    for i,(c,t) in enumerate(FR):
        V=pose(c,[t])[0]; area=np.linalg.norm(np.cross(V[f.F[:,1]]-V[f.F[:,0]],V[f.F[:,2]]-V[f.F[:,0]]),axis=1); ok=np.flatnonzero(area>1e-9); tm=trimesh.Trimesh(V,f.F[ok],process=False); ray=RayMeshIntersector(tm); cen=np.array([np.median(V[:,0]),(V[:,1].min()+V[:,1].max())/2,np.median(V[:,2])]); fn=np.cross(V[f.F[:,1]]-V[f.F[:,0]],V[f.F[:,2]]-V[f.F[:,0]])
        for k in range(8):
            for el,wt in((2,.3),(16,.6),(34,1.),(56,1.5)):
                y=np.radians(k*45+i*17);e=np.radians(el); d=-np.array([np.sin(y)*np.cos(e),np.sin(e),np.cos(y)*np.cos(e)]); r=np.array([np.cos(y),0,-np.sin(y)]); up=np.cross(-d,r); o=cen-d*3+gx.ravel()[:,None]*r+gy.ravel()[:,None]*up
                h=ray.intersects_first(o,np.tile(d,(len(o),1))); h=ok[h[h>=0]]; fr=fn[h]@d<0; np.add.at(vf,h[fr],wt); np.add.at(vb,h[~fr],wt)
    np.savez(WK+'/see.npz',f=vf,b=vb); say('seen',(vf>0).sum(),'of',len(vf),'triangles; back sides',(vb>4).sum())
Z=np.load(WK+'/see.npz'); vf,vb=Z['f'].copy(),Z['b']
for r_ in C.get('regions',[]):
    if r_.get('keep'): t_=sel(r_)[f.F].all(1); vf[t_]=np.maximum(vf[t_],np.median(vf[vf>0]))
def spread(m,n):
    """grow a triangle selection by n rings"""
    for _ in range(n): g=np.zeros(ngr,bool); g[G[f.F[m]]]=True; m=m|g[G[f.F]].any(1)
    return m
def poses(n): X=[R[first]*1.]+[pose(c,[t])[0][first] for c,t in frames(n)]; return np.array(X)
def cut(key,rings,floor):
    """triangles that stay and the weight per place: region of the config times how often it is seen"""
    k=spread(vf>0,rings); drop=np.zeros(len(R),bool)
    for q in C.get('regions',[]):
        if q.get('drop')==key or q.get('drop')=='both': drop|=sel(q)
    k&=~drop[f.F].all(1); ar=np.linalg.norm(np.cross(R[f.F[:,1]]-R[f.F[:,0]],R[f.F[:,2]]-R[f.F[:,0]]),axis=1); s=np.zeros(ngr);a=np.zeros(ngr); [ (np.add.at(s,G[f.F[:,i]],vf),np.add.at(a,G[f.F[:,i]],ar)) for i in range(3)]; d=s/(a+1e-9); d/=np.percentile(d[d>0],60); return k,weight(key)*np.clip(d,floor,1.)
def backs(F,key,m):
    """copies of triangles whose back side shows, turned round (the game draws front sides only)"""
    q=np.zeros(len(R),bool)
    for r in C.get('backs',[]): q|=sel(r)
    k=q[F].all(1); hit_=np.flatnonzero((vb>0)&~q[f.F].any(1)) if C.get('auto_backs',True) else []      # and wherever a ray met a back side: the light triangle at that place
    if len(hit_):
        import skinwrap; from scipy.spatial import cKDTree
        S_,t_,_=skinwrap.sample(R,F,.004); c_=R[f.F[hit_]].mean(1); far_=lambda sh:np.c_[c_ if sh is None else S_,(SH[f.F[hit_,0]] if sh is None else sh)*10.]; k[t_[cKDTree(far_(SH[F[t_,0]])).query(far_(None))[1]]]=True
    return F[k]
def turn(m,B):
    """append triangles B turned round"""
    if not len(B): return m
    u,i=np.unique(B,return_inverse=True); n=len(m['P']); T=m['T'][u].copy(); T[:,:3]*=-1; T[:,3]*=-1
    return dict(P=np.r_[m['P'],m['P'][u]],N=np.r_[m['N'],-m['N'][u]],T=np.r_[m['T'],T],UV=np.r_[m['UV'],m['UV'][u]],J=np.r_[m['J'],m['J'][u]],W=np.r_[m['W'],m['W'][u]],SH=np.r_[m['SH'],m['SH'][u]],F=np.r_[m['F'],n+i.reshape(-1,3)[:,::-1]])
def twins():
    """shells that share their place on the texture with a mirrored twin -> list (corner of the second -> corner of the first)"""
    from scipy.spatial import cKDTree
    nc=np.bincount(SH); o=np.full(len(R),-1); done=set()
    for a in range(len(nc)):
        ia=np.flatnonzero(SH==a)
        for b in range(a+1,len(nc)):
            if a in done or b in done or nc[a]!=nc[b]: continue
            ib=np.flatnonzero(SH==b); mir=R*[-1,1,1]; d,j=cKDTree(np.c_[f.UV[ia],R[ia]]).query(np.c_[f.UV[ib],mir[ib]])
            if d.max()<2e-3 and len(set(j))==len(j): o[ib]=ia[j]; done|={a,b}
    return o
def save(m,img,file,clips,q):
    P=m['P']; g=glb.write(WK+'/raw.glb',m,NB,PAR,REST[KS],f.ibm[KS],clips,img,C.get('material',NAME),quality=q['jpeg'],sub=q.get('chroma',[0,0])); node('pack.mjs',WK+'/raw.glb',path(file),str(C.get('key_tolerance',2e-4))); say(file,len(m['F']),'triangles',len(P),'corners',len(NB),'bones',round(os.path.getsize(path(file))/1024),'KB')
os.makedirs(path(C['out']),exist_ok=True)
if 'near' in STEPS:
    q=C['near']; k,w=cut('near',q.get('rings',1),q.get('floor',.25)); F0=f.F[k]; bq=backs(F0,'near',None); say('near: from',len(f.F),'to',len(F0),'triangles without the hidden ones'); X=poses(q.get('poses',26)); tw=twins(); second=tw[F0[:,0]]>=0; other=np.full(len(R),-1); other[tw[tw>=0]]=np.flatnonzero(tw>=0); F1=tw[F0[second]][:,::-1]; F0=np.unique(np.r_[[(x[(i:=int(np.argmin(x)))],x[(i+1)%3],x[(i+2)%3]) for x in np.r_[F0[~second],F1]]],axis=0); a_,b_=G[tw[tw>=0]],G[tw>=0]; w[a_]=np.maximum(w[a_],w[b_]); say('  mirrored twins:',second.sum(),'triangles follow their other side'); share=(len(bq)+second.sum())/len(F0); goal=int(q['triangles']/(1+share*.9))
    for it in range(4):
        F,err=qem.simplify(F0,G,X,w,f.UV,f.N,goal); F=np.r_[F,other[F[(other[F]>=0).all(1)]][:,::-1]]; B=backs(F,'near',None); n=len(F)+len(B); say('  collapse',len(F),'+ backs',len(B),'error %.1e'%err)
        if n<=q['triangles'] and n>q['triangles']*.985: break
        goal=int(goal*q['triangles']*.993/n)
    u,i=np.unique(F,return_inverse=True); m=dict(id=u,P=f.P[u],N=f.N[u],T=f.T[u],UV=f.UV[u],J=J[u],W=Wt[u],SH=SH[u],F=i.reshape(-1,3)); inv=np.full(len(R),-1); inv[u]=range(len(u))
    col=np.array(f.image('color')); nrm=bake.renormal(f,m,np.array(f.image('normal')),q.get('texture',2048),(tw>=0)); say('  normal map fitted to the new surface'); m.pop('id'); m=turn(m,inv[B]); np.savez(WK+'/near.npz',**m); save(m,(bake.size(col,q.get('texture',2048)),nrm),C['out']+'/%s.glb'%NAME,{},q)
if 'far' in STEPS:
    import skinwrap
    q=C['far']; fr=frames(q.get('poses',26)); acc=dict(P=[],N=[],D=[],F=[],SH=[],GR=[],V=[]); n0=0; used=np.zeros(len(f.F),bool); hits=[]; seen=vf>0; drop=np.zeros(len(R),bool); [np.logical_or(drop,sel(r),out=drop) for r in C.get('regions',[]) if r.get('drop') in('far','both')]
    def put(P,N,D_,F,sh,vis,shells):
        global n0
        acc['P'].append(P);acc['N'].append(N);acc['D'].append(D_);acc['F'].append(F+n0);acc['SH'].append(sh);acc['GR'].append(np.full(len(P),len(hits)));acc['V'].append(vis);n0+=len(P);hits.append(shells)
    # several shells under one skin
    for s_ in q.get('skins',[]):
        m=sel(s_); t=np.flatnonzero(m[f.F].all(1)); h=s_.get('voxel',.006); v,tr_,st,sb,ds=skinwrap.wrap(R,f.F[t],h,seen[t],s_.get('grow',0.),s_.get('smooth',.8),s_.get('first',4500),s_.get('sheet',False)); src=f.F[t[st]]; D_=np.einsum('nk,nkj->nj',sb,D[src]); bad=ds>1.7*h; keep=~bad[tr_].all(1); tr_=tr_[keep]; nn=np.zeros_like(v); fn=np.cross(v[tr_[:,1]]-v[tr_[:,0]],v[tr_[:,2]]-v[tr_[:,0]]); [np.add.at(nn,tr_[:,k],fn) for k in range(3)]
        for _ in range(2): z=nn.copy(); [np.add.at(z,tr_[:,a],nn[tr_[:,b]]) for a,b in((0,1),(1,2),(2,0))]; nn=bake.unit(z)                    # soft normals
        dv=np.zeros(len(f.P)); [np.add.at(dv,f.F[:,k],vf) for k in range(3)]; ar_=np.zeros(len(f.P)); a_=np.linalg.norm(np.cross(R[f.F[:,1]]-R[f.F[:,0]],R[f.F[:,2]]-R[f.F[:,0]]),axis=1); [np.add.at(ar_,f.F[:,k],a_) for k in range(3)]; vis=(dv/(ar_+1e-9))[src[:,0]]
        put(v*H+[0,Y0,0],nn,D_,tr_,SH[src[:,0]],vis,s_['shells']); used|=m[f.F].any(1)&~(np.isin(SH[f.F[:,0]],q.get('also_alone',[]))); say('  skin',s_.get('what',''),len(tr_),'triangles')
    # the rest shell by shell
    g_=C.get('groups',[]); rest=~used&spread(seen,q.get('rings',1))&~drop[f.F].all(1); a_=np.linalg.norm(np.cross(R[f.F[:,1]]-R[f.F[:,0]],R[f.F[:,2]]-R[f.F[:,0]]),axis=1); NA=np.zeros((ngr,3)); np.add.at(NA,G,f.N); NA=bake.unit(NA)
    for k in np.unique(SH[f.F[rest][:,0]]):
        t=np.flatnonzero(rest&(SH[f.F[:,0]]==k)); g=G[f.F[t]]; g=g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])]; u,i=np.unique(g,return_inverse=True); dv=np.zeros(ngr);ar_=np.zeros(ngr); [(np.add.at(dv,G[f.F[:,c]],vf),np.add.at(ar_,G[f.F[:,c]],a_)) for c in range(3)]; put(f.P[first[u]],NA[u],D[first[u]],i.reshape(-1,3),np.full(len(u),k),(dv/(ar_+1e-9))[u],next((list(z) for z in g_ if k in z),[k]))
    A={k:np.concatenate(v) for k,v in acc.items()}; P2=A['P']; J2=np.argsort(-A['D'],1)[:,:4]; W2=np.take_along_axis(A['D'],J2,1); W2=np.where(W2>.02,W2,0); W2/=W2.sum(1,keepdims=True); J2=np.where(W2>0,J2,0); D2=bones.dense(J2,W2,len(KS)); R2=(P2-[0,Y0,0])/H; src=(R2,A['SH'],J2,W2,NB); one=np.arange(len(P2)); X=np.concatenate([R2[None]]+[bones.posed(skin(c,[t])[:,KS],P2,D2)/H for c,t in fr]); vis=A['V']/np.percentile(A['V'][A['V']>0],60); w=weight('far',src,one)*np.clip(vis,q.get('floor',.2),1.); goal=int(q['triangles']*.95); qb=np.zeros(len(P2),bool); [np.logical_or(qb,sel(r,src)&~np.isin(A['GR'],range(len(q.get('skins',[])))),out=qb) for r in C.get('backs',[])]; say('far: from',len(A['F']),'triangles')
    for it in range(5):
        F,err=qem.simplify(A['F'],one,X,w,np.zeros((len(P2),2)),A['N'],goal,seams=False,alpha=q.get('alpha',.6),gamma=q.get('gamma',.5)); B=F[qb[F].all(1)]; n=len(F)+len(B); say('  far collapse',len(F),'+ backs',len(B),'error %.1e'%err)
        if n<=q['triangles'] and n>q['triangles']*.985: break
        goal=int(goal*q['triangles']*.993/n)
    cnt=np.bincount(A['SH'][F[:,0]]); say('  triangles per shell',{int(k):int(cnt[k]) for k in np.flatnonzero(cnt)}); u,i=np.unique(F,return_inverse=True); fa=np.linalg.norm(np.cross(R2[A['F'][:,1]]-R2[A['F'][:,0]],R2[A['F'][:,2]]-R2[A['F'][:,0]]),axis=1); ah=np.zeros(len(P2)); [np.add.at(ah,A['F'][:,k],fa) for k in range(3)]; low=R2[u].copy(); fl=i.reshape(-1,3)
    for g in range(len(hits)):                                              # give back the volume that flat triangles cut off
        lt=A['GR'][u][fl[:,0]]==g; hv=(A['GR']==g)&(ah>0)
        if lt.any(): lu,li=np.unique(fl[lt],return_inverse=True); low[lu]=skinwrap.refit(low[lu],li.reshape(-1,3),R2[hv],A['N'][hv],ah[hv])
    say('  moved to fit, largest step %.1f mm'%(1550*np.linalg.norm(low-R2[u],axis=1).max())); P2=P2.copy(); P2[u]=low*H+[0,Y0,0]; uvw=weight('uv',src,one)[u]; m,vm=bake.unwrap(P2[u],i.reshape(-1,3),A['N'][u],uvw,H,q.get('texture',1024),q); vm=u[vm]; say('  atlas, corners',len(m['P'])); m.update(J=J2[vm],W=W2[vm],SH=A['SH'][vm])
    img=bake.project(f,m,H,q.get('texture',1024),SH,A['GR'][vm],hits,C,seen); say('  colour and normals projected from the master'); m=turn(m,m['F'][qb[vm][m['F']].all(1)]); np.savez(WK+'/far.npz',**m); save(m,img,C['out']+'/%s.lod1.glb'%NAME,{c:(t,w[:,KS]) for c,(t,w) in KEY.items()},q)
if 'check' in STEPS:                                                        # same rays on master and light versions, in all clips: outline, depth, which shell is in front
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    FC=frames(C.get('check_frames',60)); n=150; u=(np.arange(n)+.5)/n*1.5-.75; gx,gy=np.meshgrid(u,u); gn=np.arange(SH.max()+1)
    for g in C.get('groups',[]): gn[g]=g[0]
    MS=[('near',np.load(WK+'/near.npz')),('far',np.load(WK+'/far.npz'))]; DM=[bones.dense(m['J'],m['W'],len(KS)) for _,m in MS]; res={k:[] for k,_ in MS}; lost={k:np.zeros(SH.max()+2) for k,_ in MS}
    def cast(V,F,o,d):
        a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); ok=np.flatnonzero(a>1e-9); r=RayMeshIntersector(trimesh.Trimesh(V,F[ok],process=False)); ti=np.full(len(o),-1); de=np.full(len(o),9.); loc,ri,t=r.intersects_location(o,np.tile(d,(len(o),1)),multiple_hits=False); ti[ri]=ok[t]; de[ri]=(loc-o[ri])@d; return ti,de
    for i,(c,t) in enumerate(FC):
        V=bones.posed(np.einsum('tbij,bjk->tbik',W[c][[t]],f.ibm),f.P,bones.dense(f.Jt,f.W,len(f.names)))[0]/H; cen=(np.array([np.median(V[:,0]),(V[:,1].min()+V[:,1].max())/2,np.median(V[:,2])])); VL=[bones.posed(skin(c,[t])[:,KS],m['P'],D_)[0]/H for (_,m),D_ in zip(MS,DM)]
        for k in range(4):
            y=np.radians(k*90+20+i*31);e=np.radians(35); d=-np.array([np.sin(y)*np.cos(e),np.sin(e),np.cos(y)*np.cos(e)]); r=np.array([np.cos(y),0,-np.sin(y)]); up=np.cross(-d,r); o=cen-d*3+gx.ravel()[:,None]*r+gy.ravel()[:,None]*up; a,da=cast(V,f.F,o,d); la=np.where(a>=0,gn[SH[f.F[a,0]]],-1); from_=a>=0
            for (nm,m),vl in zip(MS,VL):
                b,db=cast(vl,m['F'],o,d); lb=np.where(b>=0,gn[m['SH'][m['F'][b,0]]],-1); hole=from_&((b<0)|(db-da>.03)); np.add.at(lost[nm],SH[f.F[a[hole],0]],100/from_.sum()/len(FC)/4); res[nm].append((c,t,round(np.degrees(y))%360,hole.sum()/from_.sum(),((b>=0)&~from_).sum()/from_.sum(),np.median(np.abs(db-da)[from_&(b>=0)]),((la!=lb)&from_&(b>=0)).sum()/from_.sum()))
    for nm in res:
        say(nm,'mean: missing %.2f %%, extra %.2f %%, depth %.2f mm, other part in front %.2f %%'%tuple(np.mean([r[3+j] for r in res[nm]])*(100,100,1550,100)[j] for j in range(4)))
        print('      missing by shell:',', '.join('%d: %.2f'%(k,lost[nm][k]) for k in np.argsort(-lost[nm])[:8]))
        for r in sorted(res[nm],key=lambda r:-r[3]-r[6])[:6]: print('      worst: %s frame %d from %d deg: missing %.1f %%, other part %.1f %%'%(r[0],r[1],r[2],100*r[3],100*r[6]))
