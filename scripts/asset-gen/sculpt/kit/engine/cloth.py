"""moving cloth and hair, computed once per clip and baked on a few bones.
Panel: a sheet (apron, cape, skirt, coat tails) given by rest(u,v) -> points; Strand: a hanging chain (braid, ribbon, tail)."""
import numpy as np, numba as nb
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
from .sdf import ss
from .figure import GROUND
from .collide import tri,H
@nb.njit(cache=True,fastmath=True)
def solve(x,v,im,A,B,L,Kc,one,sub,it,G,damp,pins0,pins1,npin,gs,os,R0,R1,P0,P1,Bs,marg,side,ground,push,wind):
    """one frame: `sub` steps of position based dynamics; colliders move from pose 0 to pose 1"""
    n=len(x); dt=1./sub; nc=len(gs)
    for k in range(sub):
        f=(k+1)*dt; xo=x.copy()
        for i in range(n):
            if im[i]==0: x[i]=pins0[i]*(1-f)+pins1[i]*f; continue
            v[i,1]-=G*dt; v[i]*=(1-damp*dt); v[i]+=wind*dt; x[i]+=v[i]*dt
        Rk=np.empty((nc,3,3)); Pk=np.empty((nc,3))
        for b in range(nc):
            M=R0[b]*(1-f)+R1[b]*f                                               # small turn per frame: blend and make square again
            a0=M[:,0]/np.sqrt((M[:,0]**2).sum()); a1=M[:,1]-a0*(a0*M[:,1]).sum(); a1/=np.sqrt((a1**2).sum()); Rk[b,:,0]=a0;Rk[b,:,1]=a1;Rk[b,:,2]=np.cross(a0,a1); Pk[b]=P0[b]*(1-f)+P1[b]*f
        for q in range(it):
            for c in range(len(A)):
                a,b=A[c],B[c]; w=im[a]+im[b]
                if w==0: continue
                d=x[a]-x[b]; l=np.sqrt((d*d).sum())+1e-9
                if one[c]>0 and l>=L[c]*one[c] and l<=L[c]: continue
                cr=(l-L[c])/l/w*Kc[c]*d; x[a]-=cr*im[a]; x[b]+=cr*im[b]
            if q%3==2 or q==it-1:
                for i in range(n):
                    if im[i]==0: continue
                    for b in range(nc):
                        m=marg[i]; z=(x[i]-Pk[b])@Rk[b]+Bs[b]; d=tri(gs[b],os[b],H,z)
                        if d<m:
                            e=2.5; g=np.empty(3)
                            for a in range(3):
                                y=z.copy(); y[a]+=e; h1=tri(gs[b],os[b],H,y); y[a]-=2*e; g[a]=(h1-tri(gs[b],os[b],H,y))
                            g/=np.sqrt((g*g).sum())+1e-9; g=Rk[b]@g
                            if side!=0 and (g*push).sum()*1.<-.15: g=push.copy()
                            if side<0: g=g+push*.8; g/=np.sqrt((g*g).sum())+1e-9          # a cape gives way to the back
                            x[i]+=g*min((m-d)*.9,14.)
                    if x[i,1]<ground: x[i,1]=ground
        for i in range(n):
            if im[i]==0: continue
            v[i]=(x[i]-xo[i])/dt; s=np.sqrt((v[i]**2).sum())
            if s>90: v[i]*=90/s
def lbs(rig,p,X,W): return np.einsum('nb,nbi->ni',W,np.einsum('bij,nbj->nbi',np.array(p.R),X[:,None]-rig.BP[None])+p.P[None])
class Base:
    def follow(s,p):
        for n in s.names: p.loc(n,np.eye(3))
class Panel(Base):
    """rest(u,v): array of points in figure units (row down), u -1..1 across (closed: 0..1 around), v 0 (pinned edge) .. 1 (hem).
    pin: bind rule of the upper edge; cols x rows bones; side 'front'/'back': may only be pushed that way (apron / cape);
    margin = distance to the body (cloth thickness included); hits = bones it rests on; stiff 0..1; pinned(u,v)->bool more fixed points; blend = px over which it takes over;
    over = points (x>0,row,z) on the fixed part above it that may be pushed off the body too (shoulders of a cape), built for both sides"""
    def __init__(s,name,rest,pin='hips',cols=5,rows=4,closed=False,side=None,margin=12.,hits=None,stiff=.5,damp=.22,fine=(4,4),pinned=None,blend=26.,wind=0.,over=(),narrow=0.):
        """narrow: 0 = keeps its width; .7 = may close up sideways to 70 % of it, as a cape does when the arms come down"""
        s.name,s.rest,s.pin,s.cols,s.rows,s.closed,s.side,s.margin,s.stiff,s.damp,s.fine,s.pinned,s.blend,s.wind=name,rest,pin,cols,rows,closed,side,margin,stiff,damp,fine,pinned,blend,wind; s.narrow=narrow; s.hits=hits or ('hips','thigh_R','thigh_L','shin_R','shin_L','foot_R','foot_L'); s.over=over
        s.nc=cols*fine[0]+(0 if closed else 1-fine[0]) ; s.nr=rows*fine[1]+1
    def grid(s,nu,nv):
        u=np.arange(nu)/nu if s.closed else np.linspace(-1,1,nu); v=np.linspace(0,1,nv); U,V=np.meshgrid(u,v); X=s.rest(U.ravel(),V.ravel()); return np.stack([X[:,0],GROUND-X[:,1],X[:,2]],1),U.ravel(),V.ravel()
    def bones(s,rig,bone):
        s.X,s.U,s.V=s.grid(s.nc,s.nr); s.names=[]; s.node=[]; par=s.pin if s.pin in rig.BN else 'chest'
        for r in range(1,s.rows+1):
            for c in range(s.cols): i=r*s.fine[1]*s.nc+c*s.fine[0]; n=f'{s.name}_{r}{c}'; bone(n,par,s.X[i],True); s.names.append(n); s.node.append(i)
        s.dense=None; s.sh=[]
        for k,(x,y,z) in enumerate(s.over):
            for S,q in(('R',-1),('L',1)): X=np.array([q*x,GROUND-y,z],float); bone(f'{s.name}_s{k}{S}',par,X,True); s.sh.append((f'{s.name}_s{k}{S}',X))
        s.SH=np.array([x for _,x in s.sh])
    def shoulders(s,rig,P):
        """share of the shoulder bones at points of the fixed part"""
        d=((P[:,None]-s.SH[None])**2).sum(-1); d+=1e6*((P[:,:1]*s.SH[None,:,0])<0); g=np.exp(-(d-d.min(1,keepdims=True))/(2*38.**2)); g/=g.sum(1,keepdims=True); x=np.abs(s.SH[:,0]).min(); return g*(.92*ss(.35*x,.95*x,np.abs(P[:,0])))[:,None]
    def follow(s,p):
        for n in s.names: p.loc(n,np.eye(3))
        if getattr(s,"sh",None):
            W=s.shW if getattr(s,'shW',None) is not None else p.r.rule(s.pin,s.SH); s.shW=W; Y=lbs(p.r,p,s.SH,W)
            for i,(n,_) in enumerate(s.sh): R=np.einsum('b,bij->ij',W[i],np.array(p.R)); u,_,v=np.linalg.svd(R); p.set(n,u@v,Y[i])
    def weights(s,rig,P):
        """bilinear between the bones; second value: how much the sheet takes over from the body rule"""
        if s.dense is None: nu,nv=(s.nc if s.closed else s.nc-1)*4+(0 if s.closed else 1),(s.nr-1)*4+1; X,U,V=s.grid(nu,nv); s.dense=(cKDTree(X),X,U,V)
        t,X,U,V=s.dense; d,k=t.query(P,k=4); w=1/(d+.5); w/=w.sum(1,keepdims=True); v=(V[k]*w).sum(1)
        if s.closed: a=np.angle((np.exp(2j*np.pi*U[k])*w).sum(1))/(2*np.pi)%1; cu=a*s.cols
        else: cu=np.clip(((U[k]*w).sum(1)+1)/2*(s.cols-1),0,s.cols-1.0001)
        cr=np.clip(v*s.rows,0,s.rows-1e-4); r0=cr.astype(int);c0=cu.astype(int);fr=cr-r0;fc=cu-c0; W=np.zeros((len(P),rig.NB)); pin=rig.rule(s.pin,P)
        for dr in(0,1):
            for dc in(0,1):
                g=(fr if dr else 1-fr)*(fc if dc else 1-fc); r=r0+dr; c=(c0+dc)%s.cols; b=np.array([rig.ix[s.names[0]]+(q-1)*s.cols+e if q>0 else -1 for q,e in zip(r,c)]); m=b>=0; np.add.at(W,(np.where(m)[0],b[m]),g[m]); W+=pin*(g*~m)[:,None]
        sh=1-ss(0,s.blend,np.where(v<.004,d[:,0],0))
        if s.sh:                                                                # above the free cloth: the fixed part, its shoulders on bones of their own
            g=s.shoulders(rig,P); W2=pin*(1-g.sum(1,keepdims=True)); W2[:,[rig.ix[n] for n,_ in s.sh]]+=g; W=W2*(1-sh[:,None])+W*sh[:,None]; sh=np.ones(len(P))
        return W,sh
    def cons(s):
        A=[];B=[];K=[];O=[]; nc,nr=s.nc,s.nr; I=np.arange(nc*nr).reshape(nr,nc)
        def add(a,b,k,o): A.append(a.ravel());B.append(b.ravel());K.append(np.full(a.size,k));O.append(np.full(a.size,float(o)*.96 if isinstance(o,bool) else o))
        for st,k in((1,1.),(2,.25*s.stiff*2),(4,.12*s.stiff*2)):
            o=st>1; e=s.narrow or o
            if s.closed: add(I,np.roll(I,-st,1),k,o)
            else: add(I[:,:-st],I[:,st:],k,e)
            add(I[:-st],I[st:],k,o)
        if s.closed: J=np.roll(I,-1,1); add(I[:-1],J[1:],.7,False); add(J[:-1],I[1:],.7,False)
        else: add(I[:-1,:-1],I[1:,1:],.7,s.narrow and .5+.5*s.narrow); add(I[:-1,1:],I[1:,:-1],.7,s.narrow and .5+.5*s.narrow)
        A,B,K,O=map(np.concatenate,(A,B,K,O)); L=np.linalg.norm(s.X[A]-s.X[B],axis=1); k=L>1e-3; return A[k],B[k],L[k],K[k],O[k]
    def drape(s,rig,body,ps,cyc=None,sub=6,it=9,ground=4.):
        N=len(ps)-1; loop=ps[-1] is ps[0] or getattr(ps[0],'loops',True); X=s.X; pin=(s.V<1e-6)
        if s.pinned is not None: pin|=np.asarray(s.pinned(s.U,s.V),bool)
        im=np.where(pin,0.,1.); W=rig.rule(s.pin,X); A,B,L,Kc,O=s.cons(); top=[lbs(rig,p,X,W) for p in ps]; hits=[b for b in s.hits if b in body.g]; pk=[body.pack(p,hits) for p in ps]; gs,os_,_,_,Bs=pk[0]; d0=body.dist(rest_pose(rig),X,hits); marg=np.minimum(np.full(len(X),float(s.margin)),np.maximum(d0,2.)); G=9.81/rig_unit()/900.; x=top[0].copy(); v=np.zeros_like(x)
        cyc=cyc or max(2,int(np.ceil(150/N))+1) if loop else 1; rec=np.zeros((N+1,len(X),3)); sg={'front':1,'back':-1}.get(s.side,0)
        seq=[(n,n+1) for n in range(N)]
        if not loop:                                                            # settle in the first pose
            for _ in range(40): solve(x,v,im,A,B,L,Kc,O,sub,it,G,.5,top[0],top[0],0,gs,os_,pk[0][2],pk[0][2],pk[0][3],pk[0][3],Bs,marg,sg,ground,ps[0].R[rig.ix['hips']][:,2]*sg,np.zeros(3))
        for c in range(cyc):
            for a,b in seq:
                if c==cyc-1: rec[a]=x
                f=ps[a].R[rig.ix['hips']][:,2]*(sg or 1); solve(x,v,im,A,B,L,Kc,O,sub,it,G,s.damp,top[a],top[b],0,gs,os_,pk[a][2],pk[b][2],pk[a][3],pk[b][3],Bs,marg,sg,ground,f,np.array([0,0,-s.wind*speed_of(ps)]))
        rec[N]=x; gp=0.
        if loop: gap=rec[N]-rec[0]; gp=float(np.abs(gap).max()); rec-=gap[None]*(np.arange(N+1)/N)[:,None,None]
        s.write(rig,ps,rec,N,loop); return dict(loop_gap=round(gp,1))
    def frames(s,Y,i):
        r,c=divmod(i,s.nc); a=max(1,s.fine[0]-1); b=max(1,s.fine[1]//2); Y=Y.reshape(s.nr,s.nc,3)
        if s.closed: du=Y[r,(c+a)%s.nc]-Y[r,(c-a)%s.nc]
        else: du=Y[r,min(c+a,s.nc-1)]-Y[r,max(c-a,0)]
        from .rig import frame
        return frame(Y[max(r-b,0),c]-Y[min(r+b,s.nr-1),c],du)
    def write(s,rig,ps,rec,N,loop):
        F0=[s.frames(s.X,i) for i in s.node]
        for n in range(N+1):
            if n==N and ps[N] is ps[0]: break
            for nm,i,f in zip(s.names,s.node,F0): ps[n].set(nm,s.frames(rec[n],i)@f.T,rec[n][i])
    def clear(s,rig,body,ps,mar=9.,rounds=3):
        """what still cuts through after skinning (also between the corners) is pushed out by moving the bones"""
        M=rig.M; pid=[i for i,p in enumerate(rig.F.parts) if s.name in str(p.bind)]; vs=np.isin(M['id'],pid); f=M['f']; fa=f[vs[f].all(1)]; hits=[b for b in s.hits if b in body.g]; W=rig.W; ab=np.array([rig.ix[n] for n in s.names+[n for n,_ in getattr(s,'sh',[])]]); N=len(ps)-1; T=len(ab); iv=np.where(vs)[0]; Wv=np.vstack([W[iv][:,ab],W[fa][:,:,ab].mean(1)]); on=Wv.sum(1)>.35; tot=0.
        rp=rest_pose(rig); X0=np.vstack([rig.skin(rp,iv),rig.skin(rp)[fa].mean(1)]); d0=body.dist(rp,X0,hits); need=np.minimum(mar,np.maximum(d0-1,-60))
        for _ in range(rounds):
            D=np.zeros((N,T,3))
            for n in range(N):
                Y=rig.skin(ps[n]); X=np.vstack([Y[iv],Y[fa].mean(1)]); d=body.dist(ps[n],X,hits); bad=np.where(on&(d<need))[0]; low=np.where(on&(X[:,1]<2))[0]
                if not len(bad)+len(low): continue
                e=3.; g=np.stack([body.dist(ps[n],X[bad]+e*k,hits)-body.dist(ps[n],X[bad]-e*k,hits) for k in np.eye(3)],1); g/=np.linalg.norm(g,axis=1,keepdims=True)+1e-9
                if s.side: h=ps[n].R[rig.ix['hips']][:,2]*(1 if s.side=='front' else -1); g[g@h<-.15]=h
                if s.side=='back': g=g+.8*h; g/=np.linalg.norm(g,axis=1,keepdims=True)+1e-9
                m=np.minimum(np.r_[need[bad]-d[bad],2-X[low,1]],40); g=np.vstack([g,np.tile([0.,1.,0.],(len(low),1))]); tot=max(tot,float(m.max())); w=Wv[np.r_[bad,low]]; s2=(w**2).sum(1); dl=np.zeros((T,3))
                for sw in range(8):
                    for j in np.argsort(-m):
                        r=m[j]-(w[j]@dl)@g[j]
                        if r>0: dl+=np.outer(w[j],g[j])*r/s2[j]*.7
                D[n]=np.clip(dl,-45,45)
            from scipy.ndimage import gaussian_filter1d
            D=gaussian_filter1d(D,.8,axis=0,mode='wrap' if getattr(ps[0],'loops',True) else 'nearest')*1.1
            for n in range(N):
                for j,b in enumerate(ab): ps[n].P[b]=ps[n].P[b]+D[n,j]
        if ps[N] is not ps[0] and getattr(ps[0],'loops',True):
            for b in ab: ps[N].P[b]=ps[0].P[b].copy(); ps[N].R[b]=ps[0].R[b].copy()
        return round(tot,1)
class Strand(Panel):
    """hanging chain (braid, ribbon). points = rows (x,row,z) from the fixed end to the tip; bones = number of bones; radius for the collision"""
    def __init__(s,name,points,pin='head',bones=6,radius=20.,hits=('head','neck','chest','spine','hips'),stiff=.5,damp=.35,wind=0.,blend=30.,keep=0.):
        from .sdf import spline
        s.name,s.pin,s.nb,s.margin,s.hits,s.stiff,s.damp,s.wind,s.blend,s.side,s.pinned,s.closed=name,pin,bones,radius,hits,stiff,damp,wind,blend,None,None,False; s.keep=keep; p=spline(np.array(points,float),16); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; s.n=bones*3+1; s.line=lambda v:np.stack([np.interp(v*L[-1],L,p[:,k]) for k in range(3)],1)
    def bones(s,rig,bone):
        s.V=np.linspace(0,1,s.n); q=s.line(s.V); s.X=np.stack([q[:,0],GROUND-q[:,1],q[:,2]],1); s.U=0*s.V; s.names=[];s.node=[]
        for b in range(1,s.nb+1): i=b*3; bone(f'{s.name}_{b}',s.pin if b==1 else f'{s.name}_{b-1}',s.X[i-2] if b>1 else s.X[1],True); s.names.append(f'{s.name}_{b}'); s.node.append(i-2)
    def weights(s,rig,P):
        v=np.linspace(0,1,200); q=s.line(v); X=np.stack([q[:,0],GROUND-q[:,1],q[:,2]],1); d,k=cKDTree(X).query(P); c=np.clip((v[k]*(s.n-1)-1)/3.,0,s.nb-1.0001)+0.; c=np.clip(c-.5,0,s.nb-1.0001); i=c.astype(int); f=c-i; f=ss(0,1,f); W=np.zeros((len(P),rig.NB)); b0=rig.ix[s.names[0]]; r=np.arange(len(P)); W[r,b0+i]+=1-f; W[r,b0+np.minimum(i+1,s.nb-1)]+=f; return W,1-ss(0,s.blend,np.where(k==0,d,0))*1.
    def cons(s):
        i=np.arange(s.n); A=[];B=[];K=[];O=[]
        for st,k in((1,1.),(2,s.stiff),(3,s.stiff*.7),(5,s.stiff*.4),(8,s.stiff*.2)): A.append(i[:-st]);B.append(i[st:]);K.append(np.full(s.n-st,k));O.append(np.full(s.n-st,False))
        A,B,K,O=map(np.concatenate,(A,B,K,O)); return A,B,np.linalg.norm(s.X[A]-s.X[B],axis=1),K,O
    def write(s,rig,ps,rec,N,loop):
        from .rig import swing
        for n in range(N+1):
            if n==N and ps[N] is ps[0]: break
            R=ps[n].R[rig.ix[s.pin]] if s.pin in rig.ix else ps[n].R[rig.ix['chest']]
            for nm,i in zip(s.names,s.node): j=min(i+3,s.n-1); a=s.X[j]-s.X[i]; b=rec[n][j]-rec[n][i]; Q=swing(R@a,b)@R; R=Q; ps[n].set(nm,Q,rec[n][i])
    def clear(s,*a,**k): return 0.
def rest_pose(rig):
    from .rig import Pose
    return Pose(rig)
def rig_unit():
    from .figure import UNIT
    return UNIT
def speed_of(ps): return getattr(ps[0],'speed',0.)
