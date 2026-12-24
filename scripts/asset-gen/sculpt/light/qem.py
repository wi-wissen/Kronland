"""qem.py: edge collapse that knows all poses. A corner is only ever moved onto a neighbour, so UV, normal and skin weights stay
exact. The price of a collapse is measured in many poses of all clips at once, not only at rest: joints that bend keep their rings."""
import numpy as np, numba as nb, heapq
@nb.njit(cache=True)
def _closest(p,a,b,c):
    ab=b-a;ac=c-a;ap=p-a;d1=ab@ap;d2=ac@ap
    if d1<=0 and d2<=0: return 1.,0.,0.
    bp=p-b;d3=ab@bp;d4=ac@bp
    if d3>=0 and d4<=d3: return 0.,1.,0.
    vc=d1*d4-d3*d2
    if vc<=0 and d1>=0 and d3<=0: v=d1/(d1-d3+1e-30); return 1-v,v,0.
    cp=p-c;d5=ab@cp;d6=ac@cp
    if d6>=0 and d5<=d6: return 0.,0.,1.
    vb=d5*d2-d1*d6
    if vb<=0 and d2>=0 and d6<=0: w=d2/(d2-d6+1e-30); return 1-w,0.,w
    va=d3*d6-d5*d4
    if va<=0 and (d4-d3)>=0 and (d5-d6)>=0: w=(d4-d3)/((d4-d3)+(d5-d6)+1e-30); return 0.,1-w,w
    d=1/(va+vb+vc+1e-30); return 1-vb*d-vc*d,vb*d,vc*d
@nb.njit(cache=True)
def _cross(a,b): return np.array([a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]])
@nb.njit(cache=True)
def _ring(a,F,G,head,nxt,live,rt,rn,rc):
    """live triangles around group a -> rt; neighbour groups and in how many of these triangles they are -> rn, rc"""
    nt=0;nn=0;c=head[a]
    while c>=0:
        t=c//3
        if live[t] and nt<len(rt):
            rt[nt]=t;nt+=1
            for k in range(3):
                g=G[F[t,k]]
                if g==a: continue
                for i in range(nn):
                    if rn[i]==g: rc[i]+=1;break
                else:
                    if nn<len(rn): rn[nn]=g;rc[nn]=1;nn+=1
        c=nxt[c]
    return nt,nn
@nb.njit(cache=True)
def _cost(a,b,nt,nn,rt,rn,rc,rt2,rn2,rc2,F,G,X,Q,area,w,UV,uvs,N,head,nxt,live,seams,alpha,beta,gamma,scale0):
    BAD=1e30; shared=0; border=False
    for i in range(nn):
        if rc[i]==1: border=True
        if rn[i]==b: shared=rc[i]
    if shared==0 or shared>2 or (border and shared!=1): return BAD
    _,nb_=_ring(b,F,G,head,nxt,live,rt2,rn2,rc2); common=0
    for i in range(nn):
        for j in range(nb_):
            if rn[i]==rn2[j]: common+=1
    if common!=shared: return BAD
    # every UV copy of corner a needs a copy of b on the same side of the seam
    wa=np.empty(16,np.int64);wb=np.empty(16,np.int64);nw=0
    if seams:
        for i in range(nt):
            t=rt[i];ia=-1;ib=-1
            for k in range(3):
                if G[F[t,k]]==a: ia=F[t,k]
                elif G[F[t,k]]==b: ib=F[t,k]
            if ib>=0:
                for j in range(nw):
                    if wa[j]==ia:
                        if wb[j]!=ib: return BAD
                        break
                else: wa[nw]=ia;wb[nw]=ib;nw+=1
    K=X.shape[0]; pa=X[0,a]; best=1e30; bt=-1; b0=1.;b1=0.;b2=0.; kept=0; P=np.empty((3,3))
    for i in range(nt):
        t=rt[i]; ka=-1;has=False
        for k in range(3):
            g=G[F[t,k]]
            if g==a: ka=k
            elif g==b: has=True
        if has: continue
        kept+=1; mb=-1
        if seams:
            for j in range(nw):
                if wa[j]==F[t,ka]: mb=wb[j]
            if mb<0: return BAD
            u0=UV[F[t,ka]];u1=UV[F[t,(ka+1)%3]];u2=UV[F[t,(ka+2)%3]];v0=UV[mb]; o=(u1[0]-u0[0])*(u2[1]-u0[1])-(u1[1]-u0[1])*(u2[0]-u0[0]); q=(u1[0]-v0[0])*(u2[1]-v0[1])-(u1[1]-v0[1])*(u2[0]-v0[0])
            if o*q<=0 and abs(o)>1e-12: return BAD
        g1=G[F[t,(ka+1)%3]];g2=G[F[t,(ka+2)%3]]
        for p in range(K):
            x1=X[p,g1];x2=X[p,g2]; o=_cross(x1-X[p,a],x2-X[p,a]); q=_cross(x1-X[p,b],x2-X[p,b]); lo=np.sqrt(o@o);lq=np.sqrt(q@q)
            if lo<1e-9: continue
            if p==0 and lq<1e-9: return BAD
            if o@q<(.35 if p==0 else -.1)*lo*lq: return BAD
            if p==0:
                e=x2-x1;m=max(e@e,(x1-X[p,b])@(x1-X[p,b]),(x2-X[p,b])@(x2-X[p,b]))
                if lq/m<.035 and lq/m<.6*lo/max(e@e,(x1-X[p,a])@(x1-X[p,a]),(x2-X[p,a])@(x2-X[p,a])): return BAD
        P[0]=X[0,b];P[1]=X[0,g1];P[2]=X[0,g2]; r0,r1,r2=_closest(pa,P[0],P[1],P[2]); d=r0*P[0]+r1*P[1]+r2*P[2]-pa; e2=d@d
        if e2<best: best=e2;bt=t*3+ka;b0=r0;b1=r1;b2=r2
    if kept==0: return BAD
    c=0.; g1=G[F[bt//3,(bt+1-bt//3*3)%3]];g2=G[F[bt//3,(bt+2-bt//3*3)%3]]
    for p in range(K):
        x=X[p,b];q=Q[p,a]; c+=q[0]*x[0]*x[0]+q[4]*x[1]*x[1]+q[7]*x[2]*x[2]+2*(q[1]*x[0]*x[1]+q[2]*x[0]*x[2]+q[5]*x[1]*x[2]+q[3]*x[0]+q[6]*x[1]+q[8]*x[2])+q[9]
        if scale0[p,a]: continue
        d=b0*x+b1*X[p,g1]+b2*X[p,g2]-X[p,a]; c+=alpha*area[a]*(d@d)
    c=max(c,0.)/K; t=bt//3;ka=bt%3;wa_=F[t,ka];w1=F[t,(ka+1)%3];w2=F[t,(ka+2)%3];w0=-1
    if seams:
        for j in range(nw):
            if wa[j]==wa_: w0=wb[j]
        d2=b0*UV[w0]+b1*UV[w1]+b2*UV[w2]-UV[wa_]; c+=beta*area[a]*(d2@d2)*uvs[a]**2
    else:
        k=head[b]
        while k>=0:
            if live[k//3]: w0=F[k//3,k%3];break
            k=nxt[k]
    n=b0*N[w0]+b1*N[w1]+b2*N[w2]; l=np.sqrt(n@n)+1e-9; na=N[wa_]; c+=gamma*area[a]*area[a]*max(0.,1-(n@na)/l); d=X[0,a]-X[0,b]; return w[a]*(c+1e-5*area[a]*(d@d))
@nb.njit(cache=True)
def _best(a,F,G,X,Q,area,w,UV,uvs,N,head,nxt,live,seams,al,be,ga,s0,lock,buf):
    rt=buf[0];rn=buf[1];rc=buf[2]; nt,nn=_ring(a,F,G,head,nxt,live,rt,rn,rc)
    if nt==0 or nn>90 or nt>90: return 1e30,-1
    m=1e30;j=-1
    for i in range(nn):
        if lock[a]: break
        c=_cost(a,rn[i],nt,nn,rt,rn,rc,buf[3],buf[4],buf[5],F,G,X,Q,area,w,UV,uvs,N,head,nxt,live,seams,al,be,ga,s0)
        if c<m: m=c;j=rn[i]
    return m,j
@nb.njit(cache=True)
def _run(F,G,X,area,w,UV,uvs,N,target,seams,al,be,ga,lock,maxerr):
    K,ng,_=X.shape; nf=len(F); live=np.ones(nf,np.bool_); head=np.full(ng,-1); tail=np.full(ng,-1); nxt=np.full(nf*3,-1); Q=np.zeros((K,ng,10)); s0=np.zeros((K,ng),np.bool_)
    for t in range(nf):
        for k in range(3):
            g=G[F[t,k]];c=t*3+k
            if head[g]<0: head[g]=c
            else: nxt[tail[g]]=c
            tail[g]=c
    for p in range(K):
        for t in range(nf):
            x0=X[p,G[F[t,0]]];x1=X[p,G[F[t,1]]];x2=X[p,G[F[t,2]]];n=_cross(x1-x0,x2-x0);l=np.sqrt(n@n)
            if l<1e-10:
                for k in range(3): s0[p,G[F[t,k]]]=True
                continue
            n=n/l;d=-(n@x0);A=l/2/3; q=np.array([n[0]*n[0],n[0]*n[1],n[0]*n[2],n[0]*d,n[1]*n[1],n[1]*n[2],n[1]*d,n[2]*n[2],n[2]*d,d*d])*A
            for k in range(3): Q[p,G[F[t,k]]]+=q
            for k in range(3):                                                  # open edges: a wall upright on them
                a=G[F[t,k]];b=G[F[t,(k+1)%3]];cnt=0;c=head[a]
                while c>=0:
                    if G[F[c//3,0]]==b or G[F[c//3,1]]==b or G[F[c//3,2]]==b: cnt+=1
                    c=nxt[c]
                if cnt==1:
                    e=X[p,b]-X[p,a];m=_cross(e,n);lm=np.sqrt(m@m)
                    if lm<1e-10: continue
                    m=m/lm;d=-(m@X[p,a]);A=(e@e)*1.0; q=np.array([m[0]*m[0],m[0]*m[1],m[0]*m[2],m[0]*d,m[1]*m[1],m[1]*m[2],m[1]*d,m[2]*m[2],m[2]*d,d*d])*A; Q[p,a]+=q;Q[p,b]+=q
    buf=[np.empty(100,np.int64) for _ in range(6)]; ver=np.zeros(ng,np.int64); heap=[(1e30,0,0,0)]
    for a in range(ng):
        c,b=_best(a,F,G,X,Q,area,w,UV,uvs,N,head,nxt,live,seams,al,be,ga,s0,lock,buf)
        if b>=0: heapq.heappush(heap,(c,a,b,0))
    left=nf; last=0.; ring=np.empty(100,np.int64)
    while left>target and len(heap):
        c,a,b,v=heapq.heappop(heap)
        if c>maxerr: break
        if ver[a]!=v or c>=1e30: continue
        nt,nn=_ring(a,F,G,head,nxt,live,buf[0],buf[1],buf[2]); mw=np.empty((16,2),np.int64);nw=0; last=c
        for i in range(nt):
            t=buf[0][i];ia=-1;ib=-1
            for k in range(3):
                if G[F[t,k]]==a: ia=F[t,k]
                elif G[F[t,k]]==b: ib=F[t,k]
            if ib>=0: mw[nw,0]=ia;mw[nw,1]=ib;nw=min(nw+1,15);live[t]=False;left-=1
        for i in range(nt):
            t=buf[0][i]
            if not live[t]: continue
            for k in range(3):
                if G[F[t,k]]==a:
                    r=mw[0,1]
                    for j in range(nw):
                        if mw[j,0]==F[t,k]: r=mw[j,1]
                    F[t,k]=r
        if head[a]>=0: nxt[tail[b]]=head[a];tail[b]=tail[a];head[a]=-1
        for p in range(K): Q[p,b]+=Q[p,a]
        w[b]=max(w[b],(w[a]*area[a]+w[b]*area[b])/(area[a]+area[b])); area[b]+=area[a]; ver[a]+=1; nt,nn=_ring(b,F,G,head,nxt,live,buf[0],buf[1],buf[2]); ring[:nn]=buf[1][:nn];ring[nn]=b
        for i in range(nn+1):
            g=ring[i];ver[g]+=1;c,j=_best(g,F,G,X,Q,area,w,UV,uvs,N,head,nxt,live,seams,al,be,ga,s0,lock,buf)
            if j>=0: heapq.heappush(heap,(c,g,j,ver[g]))
    return live,last
def weld(P,tol=1e-5):
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e=cKDTree(P).query_pairs(tol,output_type='ndarray'); return connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(P),)*2),directed=False)[1]
def simplify(F,G,X,w,UV,N,target,seams=True,alpha=.6,beta=.35,gamma=2.,lock=None,maxerr=1e29):
    """F triangles over corners, G corner -> place, X[pose,place,3] (pose 0 = rest, height 1), w weight per place"""
    ng=G.max()+1; F=F.astype(np.int64).copy(); x=X[0]; ta=np.linalg.norm(np.cross(x[G[F[:,1]]]-x[G[F[:,0]]],x[G[F[:,2]]]-x[G[F[:,0]]]),axis=1)/2; ar=np.zeros(ng); u=UV[F]; ua=np.abs(np.cross(np.c_[u[:,1]-u[:,0],np.zeros(len(F))],np.c_[u[:,2]-u[:,0],np.zeros(len(F))])[:,2])/2; au=np.zeros(ng)
    for k in range(3): np.add.at(ar,G[F[:,k]],ta/3); np.add.at(au,G[F[:,k]],ua/3)
    live,err=_run(F,G.astype(np.int64),np.ascontiguousarray(X,'f8'),ar+1e-12,w.astype('f8').copy(),UV.astype('f8'),np.sqrt((ar+1e-12)/(au+1e-12)),N.astype('f8'),target,seams,alpha,beta,gamma,np.zeros(ng,bool) if lock is None else lock,maxerr); return F[live],err
