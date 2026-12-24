"""edge collapse with quadric errors (Garland-Heckbert). Keeps open borders, never flips a face, no new seams."""
import numpy as np, numba as nb, heapq
@nb.njit(cache=True)
def _best(q,a,b):
    """best place on q (10 values) near the edge a-b: exact minimum, held softly at the middle"""
    m=(a+b)*.5; e=((a-b)**2).sum(); w=1e-3*(q[0]+q[4]+q[7])+1e-30
    A=np.array([[q[0]+w,q[1],q[2]],[q[1],q[4]+w,q[5]],[q[2],q[5],q[7]+w]]); r=np.array([w*m[0]-q[3],w*m[1]-q[6],w*m[2]-q[8]])
    c0=np.array([A[1,1]*A[2,2]-A[1,2]*A[2,1],A[1,2]*A[2,0]-A[1,0]*A[2,2],A[1,0]*A[2,1]-A[1,1]*A[2,0]]); d=(A[0]*c0).sum(); p=m.copy()
    if abs(d)>1e-60:
        inv=np.empty((3,3))
        for i in range(3):
            for j in range(3): i1,i2,j1,j2=(i+1)%3,(i+2)%3,(j+1)%3,(j+2)%3; inv[j,i]=(A[i1,j1]*A[i2,j2]-A[i1,j2]*A[i2,j1])/d
        s=np.array([(inv[i]*r).sum() for i in range(3)])
        if ((s-m)**2).sum()<e*1.5: p=s
    v=q[0]*p[0]**2+2*q[1]*p[0]*p[1]+2*q[2]*p[0]*p[2]+2*q[3]*p[0]+q[4]*p[1]**2+2*q[5]*p[1]*p[2]+2*q[6]*p[1]+q[7]*p[2]**2+2*q[8]*p[2]+q[9]
    return p,max(v,0.)+1e-6*e*e
@nb.njit(cache=True)
def _run(V,F,E,cnt,target,border_w):
    n=len(V); m=len(F); Q=np.zeros((n,10)); nx=np.full(3*m,-1); hd=np.full(n,-1); tl=np.full(n,-1); alive=np.ones(m,nb.boolean); live=m; st=np.zeros(n,np.int64); brd=np.zeros(n,nb.boolean)
    def_=np.zeros(3)
    for f in range(m):
        a,b,c=V[F[f,0]],V[F[f,1]],V[F[f,2]]; g=np.cross(b-a,c-a); l=np.sqrt((g*g).sum())
        if l>0:
            u=g/l; d=-(u*a).sum(); k=l*.5; q=np.array([u[0]*u[0],u[0]*u[1],u[0]*u[2],u[0]*d,u[1]*u[1],u[1]*u[2],u[1]*d,u[2]*u[2],u[2]*d,d*d])*k
            for j in range(3): Q[F[f,j]]+=q
        for j in range(3):
            v=F[f,j]; c_=3*f+j
            if hd[v]<0: hd[v]=c_
            else: nx[tl[v]]=c_
            tl[v]=c_
    for i in range(len(E)):                                                      # borders: a plane upright on the face
        if cnt[i,0]!=1: continue
        a,b=E[i,0],E[i,1]; brd[a]=True;brd[b]=True; f=cnt[i,1]; g=np.cross(V[F[f,1]]-V[F[f,0]],V[F[f,2]]-V[F[f,0]]); e=V[b]-V[a]; u=np.cross(e,g); l=np.sqrt((u*u).sum())
        if l<=0: continue
        u/=l; d=-(u*V[a]).sum(); k=(e*e).sum()*border_w; q=np.array([u[0]*u[0],u[0]*u[1],u[0]*u[2],u[0]*d,u[1]*u[1],u[1]*u[2],u[1]*d,u[2]*u[2],u[2]*d,d*d])*k; Q[a]+=q;Q[b]+=q
    H=[(0.,0,0,0)]; H.pop()
    for i in range(len(E)): a,b=E[i,0],E[i,1]; H.append((_best(Q[a]+Q[b],V[a],V[b])[1],a,b,0))
    heapq.heapify(H); ref=np.zeros(n,nb.boolean); level=0; FL=(.3,.3,.2,.1,0.,0.); SL=(.08,.06,.05,.03,.02,.01); flip=FL[0]; sl=SL[0]; na=np.empty(400,np.int64); nbb=np.empty(400,np.int64)
    def ring(v,buf):
        k=0; c=hd[v]
        while c>=0:
            f=c//3
            if alive[f]:
                for j in range(3):
                    o=F[f,j]
                    if o!=v:
                        s=False
                        for t in range(k):
                            if buf[t]==o: s=True;break
                        if not s and k<400: buf[k]=o;k+=1
            c=nx[c]
        return k
    while live>target:
        if len(H)==0:                                                           # nothing left: what was refused gets another chance, less strict
            level+=1
            if level>=len(FL): break
            flip=FL[level]; sl=SL[level]; ref[:]=False
            for f in range(m):
                if alive[f]:
                    for j in range(3):
                        a,b=F[f,j],F[f,(j+1)%3]
                        if a<b or brd[a]: H.append((_best(Q[a]+Q[b],V[a],V[b])[1],a,b,st[a]+st[b]))
            heapq.heapify(H); continue
        c,a,b,s=heapq.heappop(H)
        if st[a]<0 or st[b]<0 or st[a]+st[b]!=s: continue
        ka=ring(a,na); kb=ring(b,nbb); sh=0
        for i in range(ka):
            for j in range(kb): sh+=na[i]==nbb[j]
        nf=0; x=hd[a]
        while x>=0:
            f=x//3
            if alive[f] and (F[f,0]==b or F[f,1]==b or F[f,2]==b): nf+=1
            x=nx[x]
        if nf==0 or sh!=nf or nf>2 or (brd[a] and brd[b] and nf!=1) or ka+kb>60: ref[a]=True;ref[b]=True; continue
        q=Q[a]+Q[b]; p,_=_best(q,V[a],V[b])
        if brd[a] and not brd[b] or brd[b] and not brd[a]:                       # a border point stays where it is
            p=(V[a] if brd[a] else V[b]).copy()
        ok=True
        for w_,o_ in((a,b),(b,a)):
            x=hd[w_]
            while x>=0 and ok:
                f=x//3
                if alive[f] and F[f,0]!=o_ and F[f,1]!=o_ and F[f,2]!=o_:
                    j=x%3; j=0 if F[f,0]==w_ else 1 if F[f,1]==w_ else 2; r=V[F[f,(j+1)%3]]; t=V[F[f,(j+2)%3]]; g0=np.cross(r-V[w_],t-V[w_]); g1=np.cross(r-p,t-p); l0=np.sqrt((g0*g0).sum()); l1=np.sqrt((g1*g1).sum()); e2=max(((r-p)**2).sum(),((t-p)**2).sum(),((r-t)**2).sum()); e0=max(((r-V[w_])**2).sum(),((t-V[w_])**2).sum(),((r-t)**2).sum()); s0=l0/(e0+1e-30); s1=l1/(e2+1e-30)
                    if s0>.03 and ((g0*g1).sum()<flip*l0*l1 or (s1<sl and s1<.7*s0)): ok=False
                x=nx[x]
        if not ok: ref[a]=True;ref[b]=True; continue
        V[a]=p; Q[a]=q; brd[a]=brd[a] or brd[b]; x=hd[b]
        while x>=0:
            f=x//3
            if alive[f]:
                if F[f,0]==a or F[f,1]==a or F[f,2]==a: alive[f]=False; live-=1
                else:
                    for j in range(3):
                        if F[f,j]==b: F[f,j]=a
            x=nx[x]
        nx[tl[a]]=hd[b]; tl[a]=tl[b]; st[b]=-10**12; st[a]+=1
        k=ring(a,na)
        for i in range(k):                                                      # the surroundings changed: ask the refused ones again
            o=na[i]
            if ref[o]:
                ref[o]=False; kk=ring(o,nbb)
                for j in range(kk): r_=nbb[j]; heapq.heappush(H,(_best(Q[o]+Q[r_],V[o],V[r_])[1],o,r_,st[o]+st[r_]))
        ref[a]=False
        for i in range(k): o=na[i]; heapq.heappush(H,(_best(Q[a]+Q[o],V[a],V[o])[1],a,o,st[a]+st[o]))
    return V,F[alive]
def thin(V,F,target,border=8.):
    """V [n,3], F [m,3] -> fewer faces. Two halves of a mesh that touch nowhere are fine."""
    V=np.asarray(V,float); F=np.asarray(F,np.int64); u,i=np.unique(F,return_inverse=True); V=V[u]; F=i.reshape(-1,3)
    if len(F)<=target: return V,F
    s=np.abs(V-V.mean(0)).max()+1e-12; c=V.mean(0); X=(V-c)/s; e=np.sort(np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); fi=np.tile(np.arange(len(F)),3); E,k,ct=np.unique(e,axis=0,return_index=True,return_counts=True)
    X,G=_run(X.copy(),F.copy(),E.astype(np.int64),np.c_[ct,fi[k]].astype(np.int64),int(target),border); u,i=np.unique(G,return_inverse=True); return X[u]*s+c,i.reshape(-1,3)
