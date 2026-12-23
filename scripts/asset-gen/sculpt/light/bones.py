"""bones.py: fewer bones, weights fitted again so that the surface moves as before"""
import numpy as np, numba as nb
@nb.njit(cache=True)
def _fit(A,b,k):
    """min |A w-b|, w>=0, sum 1, at most 4 non-zero. A [m,k]"""
    AA=A.T@A+1e-9*np.eye(k);Ab=A.T@b; on=np.ones(k,np.bool_); w=np.ones(k)/k
    for rnd in range(2):
        L=0.
        for i in range(k): L+=AA[i,i]
        y=w.copy();t=1.
        for it in range(160):
            v=y-(AA@y-Ab)/L
            for i in range(k):
                if not on[i]: v[i]=-1e9
            s=-np.sort(-v);c=0.;th=0.                                                   # projection on the simplex
            for i in range(k):
                c+=s[i]
                if s[i]-(c-1)/(i+1)>0: th=(c-1)/(i+1)
            n=np.maximum(v-th,0.);t1=(1+np.sqrt(1+4*t*t))/2;y=n+(t-1)/t1*(n-w);w=n;t=t1
        if rnd==0:
            o=np.argsort(-w)
            for i in range(4,k): on[o[i]]=False;w[o[i]]=0
            w=w/w.sum()
    r=A@w-b; return w,r@r
@nb.njit(cache=True)
def _all(S,P,Y,cand):
    n=len(P);m=S.shape[0];k=cand.shape[1];W=np.zeros((n,k));E=np.zeros(n)
    for i in range(n):
        c=cand[i];kk=0
        while kk<k and c[kk]>=0: kk+=1
        A=np.empty((m*3,kk))
        for j in range(kk):
            for f in range(m):
                M=S[f,c[j]]
                for x in range(3): A[f*3+x,j]=M[x,0]*P[i,0]+M[x,1]*P[i,1]+M[x,2]*P[i,2]+M[x,3]
        w,e=_fit(A,Y[i],kk);W[i,:kk]=w;E[i]=np.sqrt(e/m)
    return W,E
def dense(J,W,n): D=np.zeros((len(J),n)); np.add.at(D,(np.arange(len(J))[:,None],J),W); return D
def posed(S,P,D): return np.einsum('fbij,vb,vj->fvi',S[:,:,:3,:],D,np.c_[P,np.ones(len(P))],optimize=True)
def reduce(fig,S,H,maybe,limit,want,log=print,apart=()):
    """S [frames,bones,4,4] skin matrices; maybe: bones that may go; limit: largest mean error per corner in heights"""
    nb_=len(fig.names); D=dense(fig.Jt,fig.W,nb_); Pw=np.c_[fig.P,np.ones(len(fig.P))]; sc=np.linalg.norm(S[...,:3,0],axis=-1); vis=sc>.01; names=fig.names
    # tools that stand still to each other in every clip become one bone
    for a in range(nb_):
        for b in range(a+1,nb_):
            if names[a] in apart or names[b] in apart: continue
            if not D[:,a].any() or not D[:,b].any() or not (vis[:,a]==vis[:,b]).all(): continue
            v=vis[:,a]
            if v.any() and np.abs(S[v][:,a]-S[v][:,b]).max()<2e-3 and not v.all(): D[:,a]+=D[:,b];D[:,b]=0;log('  same motion:',names[b],'->',names[a])
    keep=[b for b in range(nb_) if D[:,b].any()]; Y=posed(S,fig.P,D); maybe=[b for b in maybe if b in keep]; memo={}; bones_=lambda v:np.flatnonzero(v>0)
    centre=np.array([(fig.P*D[:,b:b+1]).sum(0)/max(D[:,b].sum(),1e-9) for b in range(nb_)])
    def without(b,K):
        av=np.flatnonzero(D[:,b]>1e-4); idx=av[::max(1,len(av)//150)]; return idx,av
    def refit(b,idx,K):
        o=[k for k in K if k!=b and vis[:,k].all()]; co=np.array([bones_(D[i]) for i in []],int); near=np.linalg.norm(fig.P[idx][:,None]-centre[o][None],axis=2); par=fig.parent[b]; cand=np.full((len(idx),9),-1)
        for r,i in enumerate(idx):
            c=[k for k in bones_(D[i]) if k!=b and k in o]
            if par in o and par not in c: c.append(par)
            for j in np.argsort(near[r]):
                if len(c)>=9: break
                if o[j] not in c: c.append(o[j])
            cand[r,:len(c)]=c[:9]
        y=Y[:,idx].transpose(1,0,2).reshape(len(idx),-1).copy(); W,E=_all(np.ascontiguousarray(S[:,:,:3,:]),fig.P[idx],y,cand); return cand,W,E/H
    while maybe:
        for b in maybe:
            if b not in memo: idx,_=without(b,keep); memo[b]=refit(b,idx,keep)[2].mean() if len(idx) else 0
        b=min(maybe,key=memo.get)
        if memo[b]>limit and len(keep)<=want: break
        if memo[b]>limit*3: break
        av=np.flatnonzero(D[:,b]>1e-4); cand,W,E=refit(b,av,keep); D[av]=0
        for j in range(cand.shape[1]): k=cand[:,j]>=0; D[av[k],cand[k,j]]+=W[k,j]
        touched=set(cand.ravel())-{-1}; keep.remove(b);maybe.remove(b);[memo.pop(k,None) for k in list(memo) if k in touched]; log('  bone out: %-14s mean error %.2f mm of 1550, worst %.2f'%(names[b],E.mean()*1550,E.max()*1550))
    J=np.argsort(-D,1)[:,:4]; W=np.take_along_axis(D,J,1); J=np.where(W>1e-4,J,0); W=np.where(W>1e-4,W,0); W/=W.sum(1,keepdims=True); used=set(np.unique(J[W>0]))
    m=np.full(nb_,-1); ks=sorted(used); m[ks]=range(len(ks)); par=[]
    for b in ks:
        p=fig.parent[b]
        while p>=0 and p not in used: p=fig.parent[p]
        par.append(-1 if p<0 else m[p])
    return ks,par,np.where(W>0,m[J],0),W,np.sqrt(((posed(S,fig.P,D)-Y)**2).sum(2).mean(0)).max()/H
