"""Building parts. B collects parts; all sizes in model units (y up). Everything random comes from B's seeded generator."""
import numpy as np
from .geo import *
from . import mats as M
Y=np.array([0,1.,0])
class Wall:
    """a wall plane: at(u,v,d) = O + u along the wall + v up + d outwards"""
    def __init__(s,O,U,V=Y): s.O=np.asarray(O,float); s.U=N(U); s.V=N(V); s.N=np.cross(s.U,s.V); s.R=np.array([s.N,s.U,s.V])
    def at(s,u,v,d=0.): return s.O+s.U*u+s.V*v+s.N*d
class B:
    def __init__(s,seed=1): s.parts=[]; s.rng=np.random.default_rng(seed); s.opt=[{}]; s.m=dict(wood=M.wood(),beam=M.wood((122,70,30),(80,43,17),(204,130,68)),honey=M.wood((176,118,54),(126,76,30),(232,180,104),wear=.6),board=M.wood((146,88,40),(98,55,22),(214,146,80)),shutter=M.wood((112,60,26),(72,37,15),(182,108,54)),grey=M.wood((150,110,70),(104,70,40),(214,172,120)),tile=M.tile(),deck=M.flat((92,30,20)),stone=M.stone(),mortar=M.mortar(),plaster=M.plaster(),iron=M.iron(),glass=M.glass(),dark=M.flat((44,30,22)),sack=M.sack(),cloth=M.cloth(),hay=M.hay(),leaf=M.leaf(),white=M.flat((246,240,222),.08,(.7,.7,.55)),rope=M.flat((150,104,56)),team=M.team())
    def r(s,k=1.): return k*(s.rng.random()*2-1)
    def u(s,a,b): return a+(b-a)*s.rng.random()
    def mat(s,m): return s.m[m] if isinstance(m,str) else m
    def add(s,p):
        for o in s.opt: p.__dict__.update(o)
        p.seed=int(s.rng.integers(1,60000)); p.tone=1+s.r(.07); p.id=len(s.parts); s.parts.append(p); return p
    class _With:
        def __init__(s,b,o): s.b,s.o=b,o
        def __enter__(s): s.b.opt.append(s.o)
        def __exit__(s,*a): s.b.opt.pop()
    def opts(s,**o): """with b.opts(move=True, dens=1.5, lod2=False): ..."""; return B._With(s,o)
    class _Share:
        def __init__(s,b,key): s.b,s.key=b,key
        def __enter__(s): s.rng=s.b.rng; s.b.rng=np.random.default_rng(sum(map(ord,str(s.key)))); s.i0=len(s.b.parts)
        def __exit__(s,*a):
            b=s.b; b.rng=s.rng; f=b.__dict__.setdefault('shared_',{}).get(s.key)
            if f is None: b.shared_[s.key]=s.i0; return
            for j,p in enumerate(b.parts[s.i0:]): q=b.parts[f+j]; p.like=q.id; p.seed=q.seed; p.tone=q.tone; assert [len(x) for x in p.tri]==[len(x) for x in q.tri]
            for p in b.parts[s.i0:]:                                       # same chart and grain coordinates
                q=b.parts[p.like]; p.info=q.info; p.tri=[[tuple(v[:2]+o[2:] for v,o in zip(a[:3],c[:3]))+(c[3],) for a,c in zip(x,y)] for x,y in zip(p.tri,q.tri)]
    def share(s,*key): """with b.share('window',.1,.12): the same parts built again elsewhere use the same piece of texture"""; return B._Share(s,key)
    # ---- beams and boxes
    def beam(s,p0,p1,w,h,up=Y,mat='beam',ch=None,capch=0.,mid=None,wob=1.,taper=1.,puff=0.,**k):
        """squared timber from p0 to p1: w across, h along 'up'; slightly crooked"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); R=frame(p1-p0,up); ch=min(w,h)*.17 if ch is None else ch; mid=L>.3 if mid is None else mid; j=min(w,h)*.05*wob; R_=[]
        for x,t in ((0,1),(.5*L+s.r(.12*L),(1+taper)/2),(L,taper)) if mid else ((0,1),(L,taper)): R_.append((x,rect(w*t,h*t)*(1+s.r(.03*wob))+[s.r(j),s.r(j)]))
        return s.add(loft(s.mat(mat),p0,R,R_,ch,capch=(capch,capch),thin=(1,) if mid else (),puff=puff,**k))
    def box(s,c,size,mat='stone',R=None,ch=.01,capch=None,puff=.1,jit=.0,**k):
        """block standing on its centre c, size (x,y,z), bevelled all round; R rows = axes"""
        c=np.asarray(c,float); a,h,d=size; R=np.eye(3) if R is None else np.asarray(R,float); Q=np.array([R[1],R[2],R[0]]); capch=ch if capch is None else capch; capch=capch if isinstance(capch,tuple) else (capch,capch)
        q=lambda:rect(d,a)+(s.rng.random((4,2))-.5)*2*jit
        return s.add(loft(s.mat(mat),c-R[1]*h/2,Q,[(0,q()),(h,q())],ch,capch=capch,puff=puff,**k))
    def slab(s,w,poly,d0,d1,mat,capch=0.,puff=0.,ch=0.,**k):
        """flat shape on a wall: polygon in wall coordinates from depth d0 to d1"""
        q=np.asarray(poly,float); a=(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)).sum(); q=q if a>0 else q[::-1]
        return s.add(loft(s.mat(mat),w.O,w.R,[(d0,q),(d1,q)],ch,capch=(0.,capch),cap=(False,True),puff=puff,**k))
    def strip(s,w,a,b,width,proud=.02,T=.04,mat='beam',**k):
        """timber lying on a wall from (u,v) to (u,v), its face 'proud' in front of the wall"""
        d=proud-T/2; return s.beam(w.at(*a,d),w.at(*b,d),width,T,up=w.N,mat=mat,**k)
    # ---- walls
    def stones(s,w,u0,u1,v0,v1,rows,holes=(),size=(.10,.17),proud=(.0,.014),gap=.007,rounds=(),hs=None,ends=None,depth=.03):
        """coursed rubble; hs = row heights, ends = per row what the corner blocks cover left and right; holes = (u0,u1,v0,v1), rounds = (u,v,r) are left free"""
        if hs is None: hs=np.array([s.u(.88,1.12) for _ in range(rows)]); hs*=(v1-v0)/hs.sum()
        v=v0
        for r_,h in enumerate(hs):
            free=[(u0,u1)] if ends is None else [(ends[r_][0],u1-ends[r_][1])]; cut=[(a,b) for a,b,c,d in holes if c<v+h*.75 and d>v+h*.25]
            for cu,cv,r in rounds:
                dv=max(0,abs(v+h/2-cv)-h*.25)
                if dv<r: x=np.sqrt(r*r-dv*dv); cut.append((cu-x,cu+x))
            for cu,cv,r in rounds:                                          # corner stones between a course and the curve of an arch
                dv=max(0,abs(v+h/2-cv)-h*.25)
                if dv>=r or v+h<=cv: continue
                x=np.sqrt(r*r-dv*dv); top=v+h-gap/2; xt=np.sqrt(max(r*r-(top-cv)**2,0)); yb=max(cv+np.sqrt(max(r*r-x*x,0)),v)
                if x-xt>.02 and top-yb>.015:
                    for sd in (-1,1): pr=s.u(*proud); s.slab(w,[[cu+sd*x,yb],[cu+sd*x,top],[cu+sd*(xt+gap/2),top]],-depth,pr,'stone',capch=min(.0095,pr+depth-.0005),puff=.16,group='stone',dens0=.5)
            for a,b in cut: free=[q for x,y in free for q in ((x,min(y,a)),(max(x,b),y)) if q[1]-q[0]>.02]
            for a,b in free:
                n=max(1,int(np.round((b-a)/s.u(*size)))); ws=np.array([s.u(.7,1.35) for _ in range(n)]); ws*=(b-a)/ws.sum(); x=a
                for d in ws:
                    g=gap/2; j=.006; q=np.array([[x+g,v+g],[x+d-g,v+g],[x+d-g,v+h-g],[x+g,v+h-g]])+(s.rng.random((4,2))-.5)*j; pr=s.u(*proud); s.slab(w,q,-depth,pr,'stone',capch=.0095 if depth>.01 else pr+depth-.0005,sides=depth>.01,puff=.16,group='stone',dens0=.5); x+=d
            v+=h
        return hs
    def stone_base(s,x0,x1,z0,z1,y0,y1,rows,open=None,quoin=.10,core=.02):
        """four stone walls with corner blocks. open = {'S':dict(holes=…,rounds=…),…}; u runs left to right seen from outside. Returns the walls"""
        o=open or {}; W=dict(S=Wall((x0,0,z1),(1,0,0)),E=Wall((x1,0,z1),(0,0,-1)),N=Wall((x1,0,z0),(-1,0,0)),W=Wall((x0,0,z0),(0,0,1))); c=core
        s.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0-2*c,y1-y0,z1-z0-2*c),'mortar',ch=0.,group='core',dens=.45)
        k=s.rng.permutation(4); hs=[s.u(.9,1.1) for _ in range(rows)]; hs=np.array(hs)*(y1-y0)/sum(hs); cov={}
        for i,(x,z) in enumerate(((x0,z1),(x1,z1),(x1,z0),(x0,z0))):
            y=y0
            for r in range(rows):
                h=hs[r]; big=(r+i)%2; a,d=((quoin*1.25,quoin*.8) if big else (quoin*.8,quoin*1.25)); a*=s.u(.95,1.08); d*=s.u(.95,1.08); pr=.012+(.008 if r==0 else 0)+s.u(0,.004); sx=1 if x==x1 else -1; sz=1 if z==z1 else -1; cov[i,r]=(a-pr,d-pr)
                s.box((x+sx*(pr-a/2),y+h/2,z+sz*(pr-d/2)),(a,h-.006,d),'stone',ch=.012,puff=.12,jit=.002,group='stone'); y+=h
        for n,w in W.items():
            L=(x1-x0) if n in 'SN' else (z1-z0); i,j,k=dict(S=(0,1,0),E=(1,2,1),N=(2,3,0),W=(3,0,1))[n]; s.stones(w,0,L,y0,y1,rows,hs=hs,ends=[(cov[i,r][k],cov[j,r][k]) for r in range(rows)],**o.get(n,{}))
        return W
    def arch(s,w,u,v,r,hs,t=.05,n=7,proud=.024,jambs=2,mat='stone'):
        """stone arch: springs at height v, radius r, jambs down to hs"""
        for i in range(n):
            a,b=np.pi*i/n+.02,np.pi*(i+1)/n-.02; R=r+t*(1.18 if i==n//2 else s.u(.95,1.08)); q=np.array([[u+R*np.cos(a),v+R*np.sin(a)],[u+R*np.cos(b),v+R*np.sin(b)],[u+r*np.cos(b),v+r*np.sin(b)],[u+r*np.cos(a),v+r*np.sin(a)]]); s.slab(w,q,-.03,proud+(.008 if i==n//2 else s.u(-.003,.004)),mat,capch=.008,puff=.14,group='arch',dens0=.6)
        for sd in (-1,1):
            for j in range(jambs):
                a,b=v-(v-hs)*(j+1)/jambs,v-(v-hs)*j/jambs; x0,x1=sorted((u+sd*r,u+sd*(r+t*s.u(.95,1.15)))); s.slab(w,[[x0,a+.003],[x1,a+.003],[x1,b-.003],[x0,b-.003]],-.03,proud+s.u(-.003,.003),mat,capch=.008,puff=.14,group='arch',dens0=.6)
    def window(s,w,u,v,a,h,shutters=True,sill=True,arch=False,proud=.022,box=False,rec=0.):
        """timber window, centre (u,v), opening a*h, warm light; arch = round top (set in a stone arch), box = flower box"""
        f=.02
        if arch:
            r=a/2; t=np.linspace(0,np.pi,7); q=np.r_[[[u-r,v-h/2],[u+r,v-h/2]],np.stack([u+r*np.cos(t),v+h/2-r+r*np.sin(t)],1)]; s.slab(w,q,-.03+rec,.002+rec,'glass',group='win',shut=False)
            s.strip(w,(u,v-h/2),(u,v+h/2),.013,.012+rec,.012,'beam',ch=0.,mid=False,group='win'); s.strip(w,(u-r,v-.01),(u+r,v-.01),.012,.010+rec,.012,'beam',ch=0.,mid=False,group='win')
            s.strip(w,(u-r-.008,v-h/2+.006),(u+r+.008,v-h/2+.006),.022,.03+rec,.05,'board',mid=False,group='win'); return
        s.slab(w,[[u-a/2,v-h/2],[u+a/2,v-h/2],[u+a/2,v+h/2],[u-a/2,v+h/2]],-.01,.003,'glass',group='win',shut=shutters)
        s.strip(w,(u,v-h/2),(u,v+h/2),.012,.012,.012,'beam',ch=0.,mid=False,group='win'); s.strip(w,(u-a/2,v+.006),(u+a/2,v+.006),.011,.010,.012,'beam',ch=0.,mid=False,group='win')
        for sd in (-1,1): s.strip(w,(u+sd*(a/2+f/2),v-h/2-.004),(u+sd*(a/2+f/2),v+h/2+.004),f,proud,.03,'beam',mid=False,ch=0.,wob=.5,group='win')
        s.strip(w,(u-a/2-f-.012,v+h/2+f/2),(u+a/2+f+.012,v+h/2+f/2),f*1.15,proud+.008,.036,'board',mid=False,ch=0.,group='win')
        if sill: s.strip(w,(u-a/2-f-.014,v-h/2-f/2),(u+a/2+f+.014,v-h/2-f/2),f,proud+.014,.05,'board',mid=False,group='win')
        if shutters:
            for sd in (-1,1):
                c=u+sd*(a/2+f+a*.27+.003); hw=a*.25; s.slab(w,[[c-hw,v-h/2],[c+hw,v-h/2],[c+hw,v+h/2+s.r(.003)],[c-hw,v+h/2+s.r(.003)]],-.01,.014,'shutter',capch=.004,group='win')
                for dv in (-.28,.28): s.strip(w,(c-hw-.002,v+dv*h),(c+hw+.002,v+dv*h),.013,.019,.014,'iron',ch=0.,mid=False,group='win')
        if box: s.flowers(w,u,v-h/2-f-.018,a+2*f+.01)
    def flowers(s,w,u,v,L):
        d=.045; s.beam(w.at(u-L/2,v,d/2),w.at(u+L/2,v,d/2),d,.034,mat='board',mid=False,group='win'); n=max(4,int(L/.029)); st=np.where(np.arange(10)%2,1.25,.72)[:,None]
        for i in range(n):
            x=u-L/2+L*(i+.5)/n; c=w.at(x+s.r(.004),v+.026+s.u(0,.012),d/2+s.r(.006)); r=s.u(.021,.028); q=ngon(10,1,s.u(0,6))*st; ax=N(Y+w.N*s.u(.1,.6)+w.U*s.r(.4)); s.add(loft(s.mat('leaf'),c-ax*.016,frame(ax,w.U),[(0,q*r*.95),(.018,q*r*1.25),(.034,q*r*.35)],round=True,group='leaf',lod2=False))
            if i%2==0 or n<4: b=c+w.N*.012+ax*.018; s.add(loft(s.mat('white'),b,frame(N(ax+w.N*.5),w.U),[(0,ngon(5,.0065)),(.007,ngon(5,.0105))],round=True,group='leaf',cap=(False,True),lod2=False,lod1=False))
    def door(s,w,u,v0,a,h,arch=True,rec=-.012,planks=4,mat='board'):
        """plank door, foot at v0, round top when arch"""
        r=a/2; top=lambda x:v0+h-r+np.sqrt(max(r*r-(x-u)**2,0)) if arch else v0+h
        s.slab(w,[[u-r,v0],[u+r,v0],[u+r,v0+h-r*.0],[u-r,v0+h-r*.0]] if not arch else np.r_[[[u-r,v0],[u+r,v0]],np.stack([u+r*np.cos(np.linspace(0,np.pi,8)),v0+h-r+r*np.sin(np.linspace(0,np.pi,8))],1)],-.03,rec-.012,'dark',group='door')
        for i in range(planks):
            x0=u-r+a*i/planks+.002; x1=u-r+a*(i+1)/planks-.002; q=[[x0,v0+.004],[x1,v0+.004],[x1,top(x1)-.003],[(x0+x1)/2,top((x0+x1)/2)-.003],[x0,top(x0)-.003]] if arch else [[x0,v0+.004],[x1,v0+.004],[x1,top(x1)],[x0,top(x0)]]
            s.slab(w,q,-.02+rec,rec+s.u(-.002,.002),mat,capch=.004,grain='v',group='door')
        for t in (.2,.66): s.strip(w,(u-r+.004,v0+h*t),(u+r-.012,v0+h*t),.02,rec+.007,.012,'iron',ch=0.,mid=False,group='door')
        s.add(loft(s.mat('iron'),w.at(u+r*.55,v0+h*.45,rec),frame(w.N),[(0,ngon(6,.011)),(.012,ngon(6,.008))],round=True,cap=(False,True),group='door',lod2=False))
    # ---- roof
    def tiles(s,O,S,T,t1,rows,s0,s1,cuts=(),notch=None,over=0.,tw=.125,th=.021,mat='tile',lap=1.22,yaw=.03,wild=1.,gap=.004):
        """tiled slope. O on the eaves line (deck height), S along the eaves, T up the slope, S x T = outwards; t from -over to t1.
        cuts = half planes ((nx,ny),d): keep s*nx+t*ny<=d. notch = (apex_s,apex_t,slope): a triangle below the apex is left out for a cross gable (|s-apex| < (apex_t-t)*slope)"""
        O=np.asarray(O,float); S=N(S);T=N(T);Nn=np.cross(S,T); R=np.array([Nn,S,T]); p=(t1+over)/rows; L=p*lap; G=gap; k=0
        def put(q,lo):
            nonlocal k
            for n,d in cuts: q=clip(q,n,d)
            if area(q)<.10*p*tw: return
            if wild>1 and s.rng.random()<.16 and len(q)==4:                          # a knocked-off corner
                i=int(np.argmin(q@np.array([s.rng.choice([-1.,1.])*.6,1.]))); a_,b_=q[i-1]-q[i],q[(i+1)%4]-q[i]; f=s.u(.10,.22); q=np.r_[q[:i],[q[i]+a_/np.linalg.norm(a_)*min(f*tw,.4*np.linalg.norm(a_)),q[i]+b_/np.linalg.norm(b_)*min(f*tw,.4*np.linalg.norm(b_))],q[i+1:]]
            lf=s.u(1.02,1.3)+s.u(0,.28)*(wild-1); sc=q[:,0].mean(); sl=s.r(.075)*(wild-1); w=lambda V:V+Nn*(th*lf*np.clip(1-((V-O)@T-lo)/L,0,1.1)+((V-O)@S-sc)*sl*np.clip(1-((V-O)@T-lo)/L,0,1)+abs(sl)*tw*.35)[...,None]
            t=s.add(loft(s.mat(mat),O,R,[(0,q),(th,q)],0.,capch=(0,.0062),puff=.13,warp=w,cap=(False,True),group='tile',dens0=.5)); t.info=dict(v0=lo,v1=lo+L); t.tone*=1+s.r(.06)*(wild-1); k+=1
        for r in range(rows):
            lo=-over+r*p; n=max(1,round((s1-s0)/tw)); ws=np.array([s.u(1-.14*wild,1+.14*wild) for _ in range(n)]); 
            if r%2: ws[0]*=.6; ws=np.r_[ws,.62]
            ws*=(s1-s0)/ws.sum(); x=s0; hi=min(lo+L,t1+.0)
            for d in ws:
                j=[s.r(.011*wild) for _ in range(2)]; q=np.array([[x+G/2,lo+j[0]+s.r(.004)],[x+d-G/2,lo+j[0]+s.r(.004)],[x+d-G/2,hi],[x+G/2,hi]]); a=s.r(yaw*wild); c=q.mean(0); q=c+(q-c)@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]); q[:,0]=np.clip(q[:,0],s0,s1); q[2:,1]=np.minimum(q[2:,1],t1); x+=d
                if notch is None: put(q,lo); continue
                as_,at,m=notch; kl=((1,m),as_+at*m),((-1,m),-as_+at*m); g=.004            # left: s <= as-(at-t)m  <=> s - t m <= as-at m
                qa=clip(q,(1,-m),as_-at*m-g); qb=clip(q,(-1,-m),-as_-at*m-g)
                if area(qa)>.995*area(q) : put(q,lo)
                elif area(qb)>.995*area(q): put(q,lo)
                else: put(clip(qa,(1,0),as_-.001),lo) if len(qa) else None; put(clip(qb,(-1,0),-as_-.001),lo) if len(qb) else None
        return k
    def ridge(s,p0,p1,w=.055,h=.034,seg=.13,mat='tile',drop=.02):
        """overlapping half-round ridge tiles from p0 to p1"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); a=(p1-p0)/L; n=max(1,round(L/seg)); R=frame(a); d=L/n
        q=np.array([[-1,-drop/h],[1,-drop/h],[.93,.25],[.45,.88],[-.45,.88],[-.93,.25]])*[w,h]
        for i in range(n):
            j=1+s.r(.03); x=i*d; k=s.add(loft(s.mat(mat),p0,R,[(x-.012 if i else x,q*1.10*j),(x+d,q*.97*j)],0.,capch=(.006,0),round=False,puff=0.,group='ridge')); k.info=dict(v0=0,v1=.2)
            for d_ in (0,1):                                                    # soft top: one continuous curve
                T=k.tri[d_]; pass
    def knob(s,c,a,size=.108,L=.086,mat='honey'): return s.beam(np.asarray(c)-N(a)*L/2,np.asarray(c)+N(a)*L/2,size,size,mat=mat,ch=size*.2,capch=size*.17,mid=False,wob=1.6,puff=.12,group='knob')
    def barge(s,top,foot,out,w=.074,T=.040,lift=.018,mat='beam',cap=.004):
        """verge board from the ridge to the eaves; out = outwards normal of the gable"""
        top,foot=np.asarray(top,float),np.asarray(foot,float); a=N(foot-top); up=N(Y-a*(a@Y)); return s.beam(top+up*lift,foot+up*lift,w,T,up=out,mat=mat,capch=.008,group='barge')
    def flag(s,foot,H,to,size=(.17,.115),r=.0095,waves=1.25):
        """pole with one pennant; to = direction in which the cloth blows"""
        foot=np.asarray(foot,float); s.add(loft(s.mat('board'),foot,frame(Y),[(0,ngon(6,r*1.25)),(H,ngon(6,r))],round=True,group='pole')); s.add(loft(s.mat('honey'),foot+Y*H,frame(Y),[(0,ngon(6,r*1.1)),(.012,ngon(6,r*1.9)),(.028,ngon(6,r*.8))],round=True,group='pole'))
        for y in (.02,.02+size[1]*.78): s.add(loft(s.mat('iron'),foot+Y*(H-y-.018),frame(Y),[(0,ngon(6,r*1.45)),(.01,ngon(6,r*1.45))],round=True,group='pole',lod2=False))
        to=N(to); sd=np.cross(to,Y); a,h=size; c=foot+Y*(H-.02-h/2); n=8; xs=np.linspace(0,a,n); i0=len(s.parts); e=np.array([[-h/2,-.0035],[0,-.0035],[h/2,-.0035],[h/2,.0035],[0,.0035],[-h/2,.0035]])
        def warp(V):
            d=V-c; x=d@to; y=d@Y; z=d@sd; t=x/a; return c+to*(x*(1-.06*t))[...,None]+Y*(y*(1-.10*t)-.10*h*t*t)[...,None]+sd*(z+.004*np.sin(t*2*np.pi*waves+y/h*.7)*np.minimum(t*2.2,1))[...,None]
        R=np.array([to,Y,np.cross(to,Y)]); s.add(loft(s.mat('team'),c,R,[(x+r*.5,e) for x in xs],0.,warp=warp,group='flag',flag=True,dens=1.25))
        s.node('flag',i0,c,to,dict(wave=dict(dir=dict(x=1,y=0,z=0),amount=.075)))
    # ---- props
    def barrel(s,c,r=.055,H=.13,open=None,fine=True):
        c=np.asarray(c,float); n=8; ph=s.u(0,1); P=[(0,.80),(.22,.94),(.5,1.0),(.78,.94),(1,.80)] if fine else [(0,.82),(.5,1.02),(1,.82)]; s.add(loft(s.mat('board'),c,frame(Y),[(x*H,ngon(n,r*k,ph)) for x,k in P],round=True,cap=(False,False),group='barrel',thin=(1,3) if fine else ()))
        for x,k in ((.13,.90),(.80,.935)): s.add(loft(s.mat('iron'),c+Y*x*H,frame(Y),[(0,ngon(n,r*(k+.045),ph)),(.085*H,ngon(n,r*(k+.045+(.02 if x<.5 else -.02)),ph))],round=True,cap=(False,False),group='barrel'))
        s.add(loft(s.mat('grey'),c+Y*(H*.93),frame(Y),[(0,ngon(n,r*.79,ph)),(.006,ngon(n,r*.79,ph))],0.,cap=(False,True),group='barrel',flatcap=True))
    def sackp(s,c,r=.05,H=.10,lean=(0,0),tied=True):
        c=np.asarray(c,float); ax=N(Y+np.array([lean[0],0,lean[1]])); n=8; q=lambda k:ngon(n,r*k)*(1+(s.rng.random((n,1))-.5)*.10)*[1.12,.92]
        s.add(loft(s.mat('sack'),c,frame(ax,(1,0,.3)),[(0,q(.78)),(.18*H,q(1.02)),(.5*H,q(1.0)),(.82*H,q(.68)),(.96*H,q(.27)),(1.14*H,q(.42))],round=True,cap=(False,True),group='sack',thin=(2,)))
        if tied: s.add(loft(s.mat('rope'),c+ax*H*.925,frame(ax,(1,0,.3)),[(0,ngon(6,r*.36)),(.07*H,ngon(6,r*.36))],round=True,cap=(False,False),group='sack',lod2=False))
    def bale(s,c,yaw=0.,size=(.17,.085,.10)):
        a=np.array([np.cos(yaw),0,np.sin(yaw)]); b=np.cross(a,Y); L,h,d=size; c=np.asarray(c,float)+Y*h/2; s.beam(c-a*L/2,c+a*L/2,d,h,mat='hay',ch=.016,capch=.014,mid=False,wob=1.3,puff=.15,group='hay')
        for t in (-.24,.24): s.beam(c+a*(t*L-.005),c+a*(t*L+.005),d+.006,h+.006,mat='rope',ch=.016,mid=False,wob=0,group='hay')
    def fence(s,a,b,H=.12,posts=3,rails=2,mat='grey'):
        a,b=np.asarray(a,float),np.asarray(b,float)
        for i in range(posts): c=a+(b-a)*i/(posts-1); s.beam(c,c+Y*(H+s.r(.008))+np.array([s.r(.006),0,s.r(.006)]),.03,.03,up=b-a,mat=mat,capch=.006,mid=False,group='fence')
        o=np.cross(N(b-a),Y)
        for r in range(rails):
            for i in range(posts-1): p,q=a+(b-a)*i/(posts-1),a+(b-a)*(i+1)/(posts-1); e=N(b-a)*.012; y=H*(.38+.42*r); s.beam(p-e+Y*(y+s.r(.007))+o*.016,q+e+Y*(y+s.r(.007))+o*.016,.013,.026,mat=mat,mid=False,wob=2,ch=.003,group='fence')
    def chimney(s,c,size=.15,H=.3,rows=4,mat='stone'):
        """hollow stack of stone blocks with a wider crown, c = middle of the foot"""
        c=np.asarray(c,float); h=H/rows; s.box(c+Y*(H/2-.02),(size*.6,H-.04,size*.6),'dark',ch=0.,group='chim')
        for r in range(rows):
            top=r==rows-1; a=size*(1.18 if top else 1.); t=a*.33; fl=r%2
            for i in range(4):
                g=i*np.pi/2; e=np.array([np.cos(g),0,np.sin(g)]); f=np.array([-np.sin(g),0,np.cos(g)]); L=a-t; ctr=c+Y*(h*(r+.5))+e*(a/2-t/2)+f*(t/2)*(1 if fl else -1); s.box(ctr,(t*s.u(.95,1.04),h-.004,L-.004),mat,R=np.array([e,Y,np.cross(e,Y)]),ch=.009,puff=.12,jit=.002,group='chim')
    # ---- mill
    def sails(s,c,ax,R=.67,w=.15,r0=.15,phase=np.pi/4,n=4,cloth=.55,slats=6):
        """wind wheel turning round axis ax through c (moving part); like= shares one texture between the sails"""
        c=np.asarray(c,float); F=frame(ax); st=len(s.parts)
        with s.opts(move=True):
            for k in range(n):
                a=phase+k*2*np.pi/n; d=F[1]*np.cos(a)+F[2]*np.sin(a); e=np.cross(F[0],d); rs=s.rng; s.rng=np.random.default_rng(77); i0=len(s.parts); P=lambda x,y,z=0.:c+d*x+e*y+F[0]*z; g=dict(group='sail'); hw=w/2
                s.beam(P(.03,0,-.004),P(R+.004,0,-.004),.040,.036,up=F[0],mat='board',taper=.8,mid=False,capch=.005,**g)
                for y in (-hw,hw): s.beam(P(r0+.05,y*.80,.0),P(R-.004,y,.0),.027,.025,up=F[0],mat='beam',mid=False,ch=.0035,**g)
                s.beam(P(R-.008,-hw-.012),P(R-.008,hw+.012),.034,.032,up=F[0],mat='honey',mid=False,capch=.004,**g); s.beam(P(r0+.055,-hw*.8-.012),P(r0+.055,hw*.8+.012),.028,.030,up=F[0],mat='honey',mid=False,capch=.004,**g)
                for j in range(1,slats): x=r0+.055+(R-.008-r0-.055)*j/slats; y=hw*(.8+.2*j/slats); s.beam(P(x,-y,.006),P(x,y,.006),.014,.012,up=F[0],mat='grey',mid=False,ch=0.,lod2=False,**g)
                if cloth:                                                       # canvas on the trailing half
                    x0=r0+.062; x1=x0+(R-.02-x0); xs=np.linspace(x0,x1,5); Q=np.array([d,e,F[0]]); s.add(loft(s.mat('cloth'),c-F[0]*.008,Q,[(x,np.array([[.012,-.002],[hw*(.8+.2*(x-x0)/(x1-x0))-.004,-.002+.0],[hw*(.8+.2*(x-x0)/(x1-x0))-.004,.003],[.012,.003]])) for x in xs],0.,group='sail',thin=(1,3),warp=lambda V,x0=x0,x1=x1:V-F[0]*(.012*np.sin(np.clip(((V-c)@d-x0)/(x1-x0),0,1)*np.pi)*np.sin(np.clip((V-c)@e/hw,0,1)*np.pi))[...,None]))
                if k:
                    for j,p in enumerate(s.parts[i0:]): p.like=s.first+j; p.seed=s.parts[s.first+j].seed; p.tone=s.parts[s.first+j].tone
                else: s.first=i0
                s.rng=rs
            hub=lambda x0,x1,r0_,r1_,m,n_=8:s.add(loft(s.mat(m),c,F,[(x0,ngon(n_,r0_,np.pi/8)),(x1,ngon(n_,r1_,np.pi/8))],0.,capch=(0,min(.012,abs(x1-x0)*.4)),puff=.2,group='hub'))
            hub(-.032,.03,.062,.058,'board'); hub(.028,.052,.038,.032,'iron'); hub(.05,.07,.018,.012,'honey')
        return s.parts[st:]
