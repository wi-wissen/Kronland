"""Brickmaker's parts, all sizes in TILES (1 = one game tile). export() shrinks the finished parts to the scale the painted materials were tuned for
(T) and writes the files in tiles again. Brick = .29 x .15 on walls, .28 x .14 x .13 loose."""
import numpy as np, json
from .forge import *
from . import mats as M, bake as K, far as F
T=.58
BR=((204,92,48),(188,78,40),(214,106,60),(178,68,36),(198,98,56),(192,84,42)); BL=(244,162,108); BD=(112,42,24)
def pt(b): return np.asarray(b,float)
class KB(SB):
    def __init__(s,seed=1):
        super().__init__(seed); w=M.wood
        s.m.update(brick=M.stone(BR,BL,BD),burnt=M.stone(((128,54,34),(112,46,32),(142,62,38),(120,58,42)),(196,112,74),(58,28,22)),fresh=M.stone(((228,120,64),(236,132,76),(220,110,58)),(252,188,132),(140,58,30)),sooty=M.stone(((132,66,46),(108,54,42),(92,50,42),(120,58,40)),(184,112,82),(44,28,26)),
            pale=M.stone(((226,196,150),(216,184,138),(234,206,164),(220,190,150)),(252,234,200),(158,120,80)),joint=M.mortar((172,128,92)),pave=M.rubble(.150*T,.30*T,base=((186,88,52),(172,76,44),(198,100,62),(162,68,42)),light=(230,150,102),dark=(104,44,28),joint=(150,108,78),j=.05,jw=.0046),
            loam=M.clay((138,102,68),(92,64,42),(184,146,102)),iron2=M.iron((104,97,92),(188,180,172)),iron=M.iron((86,80,77),(160,150,142)),lit=M.wood((206,160,98),(158,112,60),(242,206,146)),hearth=M.hearth(.05*T,.72*T),night=M.flat((50,28,22)),burntpave=M.rubble(.15*T,.29*T,base=((150,62,36),(136,54,32),(166,74,44)),light=(214,134,92),dark=(84,34,24),joint=(140,100,74),j=.05,jw=.0046))
        for k in ('brick','burnt','fresh','sooty'): s.m[k].st=.82; s.m[k].cav=M.A(.62,.40,.34); s.m[k].wear=.62
        s.m['pale'].st=.8; s.m['pale'].cav=M.A(.66,.50,.36); s.m['joint'].cav=M.A(.58,.42,.34)
    def blk(s,q0,q1,y0,y1,mat='brick',cc=.016,**k): return super().blk(q0,q1,y0,y1,mat,cc,**k)
    def pick(s,p=.10): return 'burnt' if s.u(0,1)<p else 'brick'
    # ---- masonry
    def ring(s,c,r0,r1,y0,y1,n,t=.10,ph=0.,mat=None,c1=None,open=None,gap=.018,burnt=.10,jit=.009,out=0.):
        """one course of a round wall, laid in running bond (ph = 0 or .5 bricks). Angles from +z to +x; open=(direction, half angle) stays free"""
        c1=c if c1 is None else c1; st=2*np.pi/n; A=(np.arange(n+1)+ph)*st; A[1:-1]+=[s.r(.07)*st for _ in range(n-1)]; pc=lambda c,a,r:np.array([c[0]+r*np.sin(a),c[1]+r*np.cos(a)])
        for a,b in zip(A[:-1],A[1:]):
            iv=[(a,b)]
            if open: d,o=open; k=np.round(((a+b)/2-d)/(2*np.pi))*2*np.pi; lo,hi=d+k-o,d+k+o; iv=[(x,y) for x,y in ((a,min(b,lo)),(max(a,hi),b)) if y-x>.10]
            for x,y in iv:
                p=out+s.r(jit); g=gap/2/r0; F_=lambda c,r:[pc(c,x+g,r+p),pc(c,(x+y)/2,(r+p)*1.02),pc(c,y-g,r+p),pc(c,y-g,r-t),pc(c,x+g,r-t)]; s.blk(F_(c,r0),F_(c1,r1),y0+.007,y1-.007+s.r(.003),mat or s.pick(burnt),group='ring',capch=(0.,.016))
    def step(s,c,a,r,y,w=.21,h=.115,L=.15,ch=.014): """brick set across the wall, sticking out as a stair""";  d=H_(np.sin(a),0,np.cos(a)); q=H_(c[0],y,c[1]); return s.beam(q+d*(r-.06),q+d*(r+L),w,h,mat='fresh',ch=ch,capch=.014,mid=False,puff=.12,wob=.6,group='step')
    def bricks(s,w,u0,u1,v0,rows,rh=.15,bl=.29,arches=(),depth=.04,gap=.018,burnt=.10,r0=0,cap=.0):
        """flat wall in running bond; arches = (u, springing v, outer radius) stay free down to the ground"""
        for r in range(rows):
            a,b=v0+r*rh,v0+(r+1)*rh; n=max(1,round((u1-u0)/bl)); d=(u1-u0)/n; cut=[]; X=[u0]+[u0+d*(i+.5*((r+r0)%2)) for i in range(0 if (r+r0)%2 else 1,n)]+[u1]; X=[X[0]]+[x+s.r(.016) for x in X[1:-1]]+[X[-1]]
            for cu,cv,R in arches:
                y=max(a+.70*rh-cv,0)
                if y<R: cut.append((cu-np.sqrt(R*R-y*y),cu+np.sqrt(R*R-y*y),cu,cv,R))
            for x,y in zip(X[:-1],X[1:]):
                fr=[(x,y)]
                for lo,hi,*_ in cut: fr=[q for p,q_ in fr for q in ((p,min(q_,lo)),(max(p,hi),q_)) if q[1]-q[0]>.035]
                for p,q_ in fr:
                    g=gap/2; Q=np.array([[p+g,a+g],[q_-g,a+g],[q_-g,b-g],[p+g,b-g]])+(s.rng.random((4,2))-.5)*.010; s.slab(w,Q,-depth,s.u(0,.016),s.pick(burnt),capch=.015,puff=.16,group='brick',dens0=.5)
    def arch_(s,w,u,sp,r,foot,t=.075,n=7,deep=.13,proud=.03,key=True,jambs=3,mat='fresh',fill='hearth',back=None):
        """brick arch with a niche behind it; the voussoirs stand on end"""
        for i in range(n):
            a,b=np.pi*i/n+.035,np.pi*(i+1)/n-.035; k=key and i==n//2; R=r+t*(1.30 if k else s.u(.94,1.08)); q=np.array([[u+l*np.cos(x),sp+l*np.sin(x)] for x,l in ((a,R),(b,R),(b,r),(a,r))]); s.slab(w,q,-deep,proud+(.02 if k else s.r(.005)),mat,capch=.014,puff=.14,group='arch',dens0=.7)
        for sd in (-1,1):
            for j in range(jambs): y0,y1=sp-(sp-foot)*(j+1)/jambs,sp-(sp-foot)*j/jambs; a,b=sorted((u+sd*r,u+sd*(r+t*s.u(.92,1.12)))); s.slab(w,[[a,y0+.007],[b,y0+.007],[b,y1-.007],[a,y1-.007]],-deep,proud+s.r(.005),mat,capch=.014,puff=.14,group='arch',dens0=.7)
        x=np.linspace(0,np.pi,9); q=np.r_[[[u-r-.02,foot],[u+r+.02,foot]],np.stack([u+(r+.02)*np.cos(x),sp+(r+.02)*np.sin(x)],1)]; s.slab(w,q,-deep-.02,-deep if back is None else back,fill,group='back',dens=.8)
    def fire(s,w,u,r,y,d=-.05,h=.30,n=3):
        """glowing bed and flames in an arch"""
        c=w.at(u,y,d); s.add(loft(s.mat('embers'),c,np.array([Y,w.U,-w.N]),[(-y-.05,rect(2*r,.14)),(0,rect(2*r,.14)),(.05,rect(1.5*r,.07))],0.,cap=(False,True),puff=.2,group='embers')).info['r']=r*1.2
        for i in range(n): x=(i-(n-1)/2)/max(n-1,1)*1.15*r; s.flames(c+w.U*x+w.N*s.u(-.02,.02),h*(1-.55*abs(x)/r)*s.u(.9,1.1),r*.36)
        s.lights+=[(w.at(u,y+.16,.18),.62,(255,120,28))]
    # ---- loose bricks
    def one(s,c,yaw,mat,L=.28,W=.14,H=.13,lie=None,**k): R=rotY(yaw); return s.box(pt(c)+Y*H/2,(L-.012,H-.006,W-.012),mat,R=R,ch=0.,capch=(0.,.014),puff=.14,jit=.004,**{'group':'loose','dens':.8,**k})
    def stack(s,c,nx,nz,ny,mat=None,yaw=0.,top=0,skid=True):
        """neat stack, footprint nx x nz bricks of .28, layers crossed; top = bricks of an unfinished upper layer"""
        c=pt(c); R=rotY(yaw); y=0.; X,Z=nx*.28,nz*.28
        if skid:
            for i in (-1,1): p=c+R[0]*i*X*.32+Y*.035; s.beam(p-R[2]*(Z/2+.05),p+R[2]*(Z/2+.05),.09,.075,mat='beam',mid=False,ch=0.,group='skid')
            y=.072
        for l in range(ny+(top>0)):
            m,n=(nx,2*nz) if l%2==0 else (2*nx,nz); k=0; 
            for i in range(m):
                for j in range(n):
                    if l==ny and k>=top: continue
                    if l<ny-1 and 0<i<m-1 and 0<j<n-1: continue
                    k+=1; dx,dz=((i+.5)*X/m-X/2+s.r(.006),(j+.5)*Z/n-Z/2+s.r(.006)); s.one(c+R[0]*dx+R[2]*dz+Y*y,yaw+(np.pi/2 if l%2 else 0)+s.r(.03),mat or s.pick(.12),lod1=True)
            y+=.13
        return y
    def table(s,c,yaw=0.,L=.64,W=.38,H=.34):
        c=pt(c); R=rotY(yaw); t=.06
        for x in (-1,1):
            for z in (-1,1): p=c+R[0]*x*(L/2-.06)+R[2]*z*(W/2-.055); s.beam(p-Y*.05,p+Y*(H-t),.075,.075,up=R[0],mat='beam',mid=False,group='table')
        for i in (-1,0,1): s.beam(c+Y*(H-t/2)+R[2]*i*W/3-R[0]*L/2*s.u(.97,1.03),c+Y*(H-t/2)+R[2]*i*W/3+R[0]*L/2*s.u(.97,1.03),W/3-.010,t,mat='lit',mid=False,capch=.012,group='table')
        s.beam(c+Y*.13-R[0]*(L/2-.06),c+Y*.13+R[0]*(L/2-.06),.05,.05,mat='beam',mid=False,ch=0.,group='table')
    def mould(s,c,yaw=0.):
        """wooden brick mould with two compartments, one filled"""
        c=pt(c); R=rotY(yaw); P=lambda x,z,y=.045:c+R[0]*x+R[2]*z+Y*y
        for z in (-.105,.105): s.beam(P(-.21,z),P(.21,z),.030,.09,mat='honey',mid=False,ch=.005,capch=.006,group='mould')
        for x in (-.16,0,.16): s.beam(P(x,-.10),P(x,.10),.026,.082,mat='honey',mid=False,ch=0.,group='mould')
        for x in (-.08,): s.box(P(x,0,.035),(.13,.07,.18),'loam',R=R,ch=0.,capch=(0,.012),puff=.2,group='mould')
    def loam_heap(s,c,rx,rz,h,n=11,k=8):
        c=pt(c); s.heap(c-Y*.03,rx,rz,h+.03,'loam',11)
        for i in range(k): a=i*2.39996+s.r(.3); q=np.sqrt((i+.6)/k)*1.0; r=s.u(.06,.10); s.lump(c+[np.cos(a)*rx*q,h*np.clip((1-q)/.74,0,1)**.8*.88+r*.62,np.sin(a)*rz*q],r,'loam',group='clod')
    def spade(s,a,b,w=.15): a,b=pt(a),pt(b); d=N(b-a); x=N(np.cross(d,Y)); s.beam(a+d*.14,b,.034,.034,mat='honey',mid=False,group='tool'); s.beam(b-x*.07,b+x*.07,.036,.036,up=d,mat='honey',mid=False,group='tool'); s.beam(a,a+d*.20,w,.018,mat='iron',ch=.004,mid=False,group='tool')
    def hoop(s,c,r,y,h=.045,n=15): return s.lathe((c[0],y,c[1]),Y,[(0,r-.02),(0,r+.016),(h,r+.012),(h,r-.02)],n,'iron2',group='hoop')
    def poly(s,q,y0,y1,mat,**k): return s.blk(q,q,y0,y1,mat,cc=0.,**{'group':'core','dens':.5,**k})
    # ---- the beehive kiln
    def hive(s,c,prof,rows,n,mouth,steps,flue,hoops=(.50,)):
        """prof(y) = radius, rows = list of heights, n = bricks per ring, mouth = direction of the stoke hole, steps = (first row, angle, turn per row), flue = (radius foot, top, height of the top)"""
        for i,(a,b) in enumerate(zip(rows[:-1],rows[1:])):
            r0,r1=prof(a),prof(b); m=max(6,round(n*(r0+r1)/2/prof(0))); s.ring(c,r0+.014,r1+.004,a,b,m,ph=.5*(i%2)+i*.13,open=(mouth,.25/r0) if b<.66 else None)
        ys=np.linspace(rows[0],rows[-1],9); s.lathe((c[0],0,c[1]),Y,[(y,prof(y)-.015) for y in ys],18,'joint',group='core',dens=.5)
        f0,f1,ft=flue; y0=rows[-1]-.03; k=max(2,round((ft-y0)/.15)); h=(ft-y0)/k
        for i in range(k): q=lambda x:f0+(f1-f0)*x/k; last=i>=k-2; s.ring(c,q(i)+(.055 if last else 0)+.004,q(i+1)+(.055 if last else 0),y0+i*h,y0+(i+1)*h,6 if not last else 7,t=.09,ph=.5*(i%2),mat='sooty' if i>=k-3 else None)
        s.lathe((c[0],0,c[1]),Y,[(y0,f0-.02),(ft-h*2,f1-.02),(ft-.10,f1-.02),(ft-.10,.004)],12,'joint',group='core',dens=.4); s.lathe((c[0],ft-.13,c[1]),Y,[(0,f1),(.055,.004)],10,'night',group='core',dens=.4)
        for y in hoops: s.hoop(c,prof(y)+.018,y)
        a0,aa,da=steps
        for i in range(a0,len(rows)-1): y=(rows[i]+rows[i+1])/2; s.step(c,aa+da*(i-a0),prof(y),y)
        # stoke hole with its own little barrel vault
        d=H_(np.sin(mouth),0,np.cos(mouth)); u=H_(np.cos(mouth),0,-np.sin(mouth)); o=H_(c[0],0,c[1])+d*(prof(.2)+.20); w=Wall(o-u*.5,u); r=.185; s.arch_(w,.5,.36,r,-.08,t=.10,n=7,deep=.17,proud=0.,fill='hearth')
        for sd in (-1,1): p=o+u*sd*(r+.06)-d*.24; 
        s.fire(w,.5,r,.13,d=-.09,h=.36,n=3); return w
# ---- output
def scale(P,k):
    for p in P:
        p.edges=p.edges*k
        for d in (0,1): p.tri[d]=[tuple((v[0]*k,v[1],v[2]*k,v[3]*k) for v in t[:3])+(t[3],) for t in p.tri[d]]
        p.info={a:(b*k if a in('len','x0','x1','w','h','cy','cz','r','H','h0','v0','v1') else b) for a,b in p.info.items()}
def export(b,name,proxy,drop,quick=False,G=-.10):
    scale(b.parts,T); scale(proxy,T); w0=K.write
    def w(out,n,S,uv,TX,**m):
        if not OFF: V=S['P'][uv.any((1,2))].reshape(-1,3)/T; OFF.append((V.min(0)+V.max(0))/2*[1,0,1]); print('SIZE',(V.max(0)-V.min(0)).round(3),'shift',OFF[0].round(3))
        w0(out,n,{**S,'P':S['P']/T-OFF[0]},uv,TX,**m)
    K.write=w; F.K.write=w; F.export(b,G*T,name,name,proxy,lambda q:q.group not in drop and not (q.group=='loose' and q.mat not in keepm(b)),quick=quick,low=.0,lights=[(np.asarray(p)*T,r*T,c) for p,r,c in b.lights]); K.write=w0
    v=np.where(np.ones(1))[0]; P=np.concatenate([q.arr(0)[0].reshape(-1,3) for q in b.parts])/T; print('size in tiles',P.min(0).round(2),P.max(0).round(2))
def keepm(b): return (b.m['pale'],)
OFF=[]                                                                          # the model is moved so that its box is centred on the plot
def spots(name,L): json.dump([dict(x=round(float(x-OFF[0][0]),2),z=round(float(z-OFF[0][2]),2),y=0,yaw=round(float(a),3),clip=c,what=t) for x,z,a,c,t in L],open(f'out/{name}.spots.json','w'),indent=1)
