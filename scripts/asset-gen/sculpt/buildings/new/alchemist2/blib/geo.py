"""Geometry core. Everything is a loft: a row of convex cross-sections along an axis, closed by two caps. A loft knows its
local coordinates (for grain), its sharp edges (for painted wear) and its texture charts, at two detail levels that share
the same texture layout (0 = bevelled, 1 = without bevels)."""
import numpy as np
def N(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def frame(a,up=(0,1,0)):
    """rows: axis, side, up"""
    a=N(a); up=np.asarray(up,float)
    if abs(a@N(up))>.98: up=np.array([0,0,1.]) if abs(a[2])<.9 else np.array([1.,0,0])
    c=N(up-a*(up@a)); return np.array([a,np.cross(c,a),c])
def rect(w,h): w/=2;h/=2; return np.array([[-w,-h],[w,-h],[w,h],[-w,h]],float)
def ngon(n,r,ph=0.): t=ph+np.arange(n)*2*np.pi/n; return np.stack([np.cos(t),np.sin(t)],1)*r
class Part:
    """corner arrays per detail level: P,N (world), L (local), U (chart units), C (chart number); 3 rows per triangle"""
    def __init__(s,mat,**k): s.mat=mat; s.seed=0; s.tone=1.; s.dens=1.; s.move=False; s.lod2=True; s.lod1=True; s.edges=np.zeros((0,2,3)); s.tri=[[],[]]; s.info={}; s.group=''; s.like=None; s.__dict__.update(k)
    def quad(s,d,q,ch): s.tri[d]+=[(q[0],q[1],q[2],ch),(q[0],q[2],q[3],ch)]
    def fan(s,d,q,ch): s.tri[d]+=[(q[0],q[i],q[i+1],ch) for i in range(1,len(q)-1)]
    def arr(s,d):
        T=s.tri[d]
        if not T: z=np.zeros((0,3,3)); return z,z,z,np.zeros((0,3,2)),np.zeros(0,int)
        A=np.array([[np.concatenate(v) for v in t[:3]] for t in T]); return A[...,:3],A[...,3:6],A[...,6:9],A[...,9:11],np.array([t[3] for t in T])
def newell(p): q=np.roll(p,-1,0); return N(np.stack([((p[:,1]-q[:,1])*(p[:,2]+q[:,2])).sum(),((p[:,2]-q[:,2])*(p[:,0]+q[:,0])).sum(),((p[:,0]-q[:,0])*(p[:,1]+q[:,1])).sum()]))
def loft(mat,O,R,rings,ch=0.,cap=(True,True),capch=(0.,0.),round=False,puff=0.,warp=None,seam=0,thin=(),sides=True,**kw):
    """rings: [(x, polygon n*2 counter-clockwise seen from the tip)], cross-section coordinates along R[1],R[2].
    ch bevel of the long edges, capch bevel at start and end, round = smooth all round (barrels, sacks), puff = pillow shading
    of the caps, sides=False leaves out the side faces of the fine level (the bevel reaches the ground), warp(points) bends the result, seam = corner where the side chart starts, thin = ring numbers left out at detail 1"""
    p=Part(mat,**kw); O=np.asarray(O,float); R=np.asarray(R,float); n=len(rings[0][1]); xs=np.array([r[0] for r in rings],float); PO=np.array([np.roll(np.asarray(r[1],float),-seam,0) for r in rings])
    W=lambda x,q:(lambda v:v if warp is None else warp(v))(O+np.asarray(x)[...,None]*R[0]+q[...,0:1]*R[1]+q[...,1:2]*R[2])
    full=W(np.repeat(xs[:,None],n,1),PO)                                    # sharp cage
    E=[]
    if not round: E+=[(full[i,k],full[i+1,k]) for i in range(len(xs)-1) for k in range(n)]
    for i in (0,-1):
        if cap[i]: E+=[(full[i,k],full[i,(k+1)%n]) for k in range(n)]
    p.edges=np.array(E) if E else p.edges
    per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(PO,-1,1)-PO,axis=2).mean(0))]
    for d in (0,1):
        keep=[i for i in range(len(xs)) if d==0 or i not in thin]; X=xs[keep]; Q=PO[keep]
        # end bevels move the end rings inwards
        c0,c1=(capch if d==0 else (0.,0.)); xr=X.copy()
        if c0: xr[0]+=c0
        if c1: xr[-1]-=c1
        c=ch if d==0 and not round else 0.
        if c:                                                               # every corner becomes two points
            nx=np.roll(Q,-1,1)-Q; ln=np.linalg.norm(nx,axis=2,keepdims=True); t=np.minimum(c/ln,.35); a=Q+nx*t; b=np.roll(Q,-1,1)-nx*t   # a after corner k, b before corner k+1
            q=np.stack([a,b],2).reshape(len(X),2*n,2); u=np.stack([per[:-1]+t[0,:,0]*ln.mean(0)[:,0],per[1:]-t[0,:,0]*ln.mean(0)[:,0]],1).ravel(); flat=np.arange(2*n)%2==0
        else: q=Q; u=per[:-1]; flat=np.ones(n,bool)
        m=q.shape[1]; V=W(np.repeat(xr[:,None],m,1),q); loc=np.dstack([np.repeat(xr[:,None],m,1),q]); u=np.r_[u,u[0]+per[-1]]
        nxt=np.roll(V,-1,1); fn=np.cross(nxt[:-1]-V[:-1],V[1:]-V[:-1]) if len(X)>1 else None; ctr=V.mean(1); 
        fn=N(fn); s=np.sign(((V[:-1]+nxt[:-1])/2-ctr[:-1,None]+(V[1:]+nxt[1:])/2-ctr[1:,None])*fn).sum() if 0 else None
        rn=np.concatenate([fn[:1],N(fn[:-1]+fn[1:]),fn[-1:]],0)              # face normal per ring and side
        if round: vn=N(rn+np.roll(rn,1,1)); n0=vn; n1=np.roll(vn,-1,1)
        else:
            n0=rn.copy(); n1=rn.copy()
            if c: b=~flat; n0[:,b]=np.roll(rn,1,1)[:,b]; n1[:,b]=np.roll(rn,-1,1)[:,b]
        vert=lambda i,k,nn,uu:(V[i,k%m],nn,loc[i,k%m],np.array([uu,xr[i]]))
        for i in range(len(X)-1 if sides or d else 0):
            for k in range(m):
                f=[vert(i,k,n0[i,k],u[k]),vert(i,k+1,n1[i,k],u[k+1]),vert(i+1,k+1,n1[i+1,k],u[k+1]),vert(i+1,k,n0[i+1,k],u[k])]
                if sides: p.quad(d,f,0)
                else: g=q[-1].mean(0); e=[g+(q[-1][j%m]-g)*z for j,z in ((k,.97),(k+1,.97),(k+1,.90),(k,.90))]; p.quad(d,[v[:3]+(w,) for v,w in zip(f,e)],2)   # no texture of its own: takes the rim of the front face
        for e,i in ((0,0),(1,len(X)-1)):
            if not cap[e]: continue
            od=np.arange(m)[::-1] if e==0 else np.arange(m); po=V[i][od]; cn=newell(po); cc=(c0,c1)[e]; sg=np.array([-1.,1.]) if e==0 else np.ones(2); lo=loc[i][od]; no=n0[i][od]; 
            if cc:
                qi=q[i]; cen=qi.mean(0); r=np.linalg.norm(qi-cen,axis=1); qi=inset(qi,cc) if m==n else cen+(qi-cen)*(1-cc/np.abs(((qi-cen)*N(np.roll(qi,-1,0)-qi)[:,::-1]*[1,-1]).sum(1)).max())
                x=np.full(m,X[i]); inn=W(x,qi)[od]; li=np.c_[x,qi][od]
                pn=lambda P:N(cn+puff*N(P-inn.mean(0)))
                q2=qi[od]*sg; q1=q[i][od]*sg; I=[(inn[k],pn(inn[k]),li[k],q2[k]) for k in range(m)]
                for k in range(m):
                    k2=(k+1)%m; side=n0[i][od[k2] if e==0 else od[k]]; p.quad(d,[(po[k],side,lo[k],q1[k]),(po[k2],side,lo[k2],q1[k2]),I[k2],I[k]],1+e)
                p.fan(d,I,1+e)
            else:
                pf=puff+(.12 if puff and d else 0.); p.fan(d,[(po[k],N(cn+pf*N(po[k]-po.mean(0))),lo[k],q[i][od[k]]*sg) for k in range(m)],1+e)
    p.info=dict(len=xs[-1]-xs[0],x0=xs[0],x1=xs[-1],w=np.ptp(PO[0][:,0]),h=np.ptp(PO[0][:,1]),cy=PO[0][:,0].mean(),cz=(PO[0][:,1].min()+PO[0][:,1].max())/2); return p
def inset(q,c):
    """convex polygon moved inwards by c"""
    a=np.roll(q,1,0); b=np.roll(q,-1,0); e0=N(q-a); e1=N(b-q); n0=np.stack([-e0[:,1],e0[:,0]],1); n1=np.stack([-e1[:,1],e1[:,0]],1); s=np.maximum(1+(n0*n1).sum(1,keepdims=True),.35); o=(n0+n1)/s*c; o*=np.minimum(1,.45*np.minimum(np.linalg.norm(q-a,axis=1),np.linalg.norm(b-q,axis=1))/np.maximum(np.linalg.norm(o,axis=1),1e-9))[:,None]; return q+o
def clip(poly,n,d):
    """keep the part of a convex polygon where p·n <= d"""
    out=[];m=len(poly); s=poly@np.asarray(n,float)-d
    for i in range(m):
        a,b=poly[i],poly[(i+1)%m]
        if s[i]<=0: out.append(a)
        if (s[i]<0)!=(s[(i+1)%m]<0) and abs(s[i]-s[(i+1)%m])>1e-12: out.append(a+(b-a)*s[i]/(s[i]-s[(i+1)%m]))
    o=np.array(out) if out else np.zeros((0,2))
    if len(o)>1: k=np.linalg.norm(o-np.roll(o,1,0),axis=1)>1e-4; o=o[k]
    return o if len(o)>2 else np.zeros((0,2))
def area(q): return 0. if len(q)<3 else .5*abs((q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)).sum())
