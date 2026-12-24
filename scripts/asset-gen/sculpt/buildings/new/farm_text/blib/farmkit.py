"""Farm parts: shaggy thatch ('mop'), vegetable beds, hens, cow, grain, hay, windmills. All arguments are in TILES (class HB);
internally 1 tile = U units so that the painted materials keep the grain of the other buildings. finish() writes tiles again."""
import numpy as np
from .forge import *
from . import mats as M
from .mats import A,vn,fbm,ss,mix,Mat
U=.58
def X(*v): v=v[0] if len(v)==1 else v; return np.asarray(v,float)*U
def hat(d,a=.30,b=1.): return ss(b,a,np.abs(d))
def straw(base=(222,160,56),light=(255,214,112),dark=(140,86,26),old=(190,136,62),under=.62):
    """thatch: L[0] from the tips up the slope, L[1] across, info len = length of the course, cw = width of a bundle"""
    def col(c):
        q=c.L; x=q[:,0]; y=q[:,1]+.012*(vn(q,(9,9,1),c.seed+8)-.5); z=np.c_[x,y,x*0]; v=np.clip(x/c.info['len'],0,1); a=vn(z,(7,125,1),c.seed+1); b=fbm(z,(4,44,1),c.seed+2); m=fbm(c.P,(3.4,3.4,3.4),41)
        o=np.tile(A(*base),(len(q),1)); o=mix(o,A(*old),ss(.50,.74,m)*.55); o=mix(o,A(*light),ss(.50,.76,b)*.72); o=mix(o,A(*dark),ss(.52,.76,a)*.62)
        g=np.abs(np.modf(np.abs(y/c.info['cw'])+.25)[0]-.5)*2                       # groove between two bundles, strongest near the tips
        o=mix(o,A(*dark),ss(.80,1.,g)*ss(.75,.05,v)*.55); o=mix(o,A(*light),ss(.34,.0,v)*.38); return mix(o,A(*dark)*.92,ss(.50,.96,v)*under)
    def rel(c,L): g=np.abs(np.modf(np.abs(L[:,1]/c.info['cw'])+.25)[0]-.5)*2; z=np.c_[L[:,0],L[:,1],L[:,0]*0]; return -.0060*(vn(z,(7,125,1),c.seed+1)-.5)+.0070*(fbm(z,(4,44,1),c.seed+2)-.5)-.010*ss(.72,1.,g)
    return Mat(col,rel,A(*light)*1.0,.38,.009,(.66,.44,.24),.78)
def roll(base=(188,124,46),light=(232,176,84),dark=(104,60,22),rod=(236,190,116)):
    """ridge cap: darker straw held down by a lattice of hazel rods"""
    s=straw(base,light,dark,(160,104,44),0.)
    def col(c):
        o=s.col(c); x,y=c.L[:,0],c.L[:,1]; w=c.info['cw']; H=c.info['len']; k=np.modf(np.abs(y/w/1.0))[0]; a,b=.30*H,.72*H; t=(x-a)/(b-a); inr=(t>0)&(t<1); f=np.abs(2*k-1); e=np.minimum(np.abs(x-a),np.abs(x-b)); e=np.where(inr,np.minimum(e,np.abs(f-t)*(b-a)*.8),e)
        o=mix(o,A(*dark)*.8,ss(.020,.009,e)*.75); return mix(o,A(*rod),ss(.0095,.0065,e))
    return Mat(col,s.rel,A(*light),.75,.011,(.62,.42,.24),.74)
def grain(top=(255,200,84),base=(206,158,64),dark=(178,116,30)):
    """standing corn: green-gold stalks below, heavy golden ears above. info y0,H"""
    def col(c): v=np.clip((c.P[:,1]-c.info['y0'])/c.info['H'],0,1); q=c.P; o=mix(np.tile(A(*base),(len(q),1)),A(*top),ss(.10,.62,v)); o=mix(o,A(*dark),ss(.5,.76,vn(q,(75,9,75),c.seed))*.55*(1-.4*v)); return mix(o,A(255,232,150),ss(.6,.85,vn(q,(62,40,62),c.seed+2))*.65*ss(.45,.8,v))
    return Mat(col,lambda c,L:.008*(vn(c.P,(75,20,75),c.seed)-.5),A(255,232,150),.5,.008,(.62,.50,.24),.55)
def soil(base=(112,70,42),dark=(66,38,22),light=(150,102,66)):
    def col(c): q=c.P; o=mix(np.tile(A(*base),(len(q),1)),A(*dark),ss(.46,.76,fbm(q,(20,20,20),c.seed))*.6); return mix(o,A(*light),ss(.62,.84,vn(q,48,c.seed+3))*.6)
    return Mat(col,lambda c,L:.012*(vn(c.P,46,c.seed)-.5),A(*light),.5,.010,(.52,.38,.28),.8)
def hide(base=(244,232,212),spot=(134,70,32),f=3.6,k=.50):
    def col(c): q=c.P; m=ss(k,k+.035,fbm(q,(f,f,f),c.info.get('sp',5),2)); o=mix(np.tile(A(*base),(len(q),1)),A(*spot),m); return o*(1+.10*(vn(q,(40,20,40),c.seed)-.5))[:,None]
    return Mat(col,None,A(255,246,228),.5,.008,(.62,.48,.36),.7)
class HB(SB):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood; s.move_=None
        s.m.update(straw=straw(),hay2=straw((214,158,62),(248,210,118),(134,84,28),(184,136,64)),roll=roll(),grain=grain(),soil=soil(),cow=hide(f=4.6,k=.485),cowb=hide((150,80,38),(118,58,26),6.,.5),horn=M.wood((206,176,122),(150,112,66),(244,226,184)),hen=hide((250,240,220),(206,150,90),9.,.58),henb=hide((176,92,38),(110,52,22),9.,.50),red=M.flat((206,44,26),.10,(.6,.3,.25)),beak=M.flat((240,166,40)),muzzle=M.flat((222,172,140)),cab=M.leaf((116,168,52),(52,104,28),(190,222,110)),carrot=M.leaf((82,138,36),(42,86,20),(138,190,62)),petal=M.leaf((250,190,30),(214,130,16),(255,226,96)),heart=M.leaf((104,62,30),(62,36,18),(150,98,52)),orange=M.leaf((228,118,24),(176,72,14),(252,170,70)),lettuce=M.leaf((160,196,62),(92,136,34),(214,236,124)),
            pale=M.stone(((214,202,178),(202,188,162),(224,213,190),(208,196,172)),(244,236,216),(148,132,110)),cream=M.plaster((244,226,190),(212,178,126),(252,240,212)),canvas=M.cloth((250,238,210),(222,196,152)),hay=M.hay((226,172,72),(154,102,36),(250,214,124)),
            beam=M.worn(W((124,72,34),(78,42,18),(202,136,74))),plank=M.worn(W((158,100,54),(106,62,30),(214,154,96)),k=.40,lo=.56))
        for k in ('beam','plank'): s.m[k].st=.86; s.m[k].cav=A(.56,.42,.34)
    # ---- thatch
    def mop(s,c,hw,hd,yr,ye,rl,K=5,tuft=.21,th=.085,n=3.,sway=.07,horn=.05,brows=(),eyes=(),bulge=.38,cap=True,far=False,jag=.055,yaw=0.,lip=.20,tk=None,capt=.76,eave=.15,mat='straw'):
        """thatched roof as a closed, shaggy cap over plan centre c=(x,z): eaves = rounded rectangle hw*hd at height ye, ridge along local x of half length rl at yr.
        brows = (x,z,half width,lift): eaves lifted over a door; eyes = (x,z,course,half width,height): eyebrow window, returns their walls.
        K overlapping courses with ragged lower edges; cap = ridge roll with hazel lattice; far = coarse stand-in for the far level"""
        T=np.linspace(0,2*np.pi,1441); e=np.stack([hw*np.sign(np.cos(T))*np.abs(np.cos(T))**(2/n),hd*np.sign(np.sin(T))*np.abs(np.sin(T))**(2/n)],1); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; per=d[-1]; Cy=np.array([[np.cos(yaw),-np.sin(yaw)],[np.sin(yaw),np.cos(yaw)]])
        EV=lambda u:np.stack([np.interp(np.mod(u,1)*per,d,e[:,i]) for i in (0,1)],-1); rng=s.rng; sd=int(rng.integers(1,9000))
        def near(x,z): return d[int(np.argmin(((e-[x,z])**2).sum(1)))]/per
        BR=[(near(x,z),w,l) for x,z,w,l in brows]; EY=[(near(x,z),k,w,h) for x,z,k,w,h in eyes]; f=lambda t:t*(1+bulge)-bulge*t*t; du=lambda u,u0:(np.mod(u-u0+.5,1)-.5)*per
        def pos(u,t,k):
            u,t=np.broadcast_arrays(np.asarray(u,float),np.asarray(t,float)); E=EV(u); rx=rl*np.clip(E[...,0]/hw*1.22,-1,1) if rl else 0*E[...,0]; x=E[...,0]+(rx-E[...,0])*t; z=E[...,1]*(1-t); q=np.clip(np.abs(rx)/max(rl,1e-6),0,1) if rl else 0*t; top=yr-sway*(1-q**2)+horn*q**4; y=ye+(top-ye)*f(t)
            o=E/np.linalg.norm(E,axis=-1,keepdims=True)
            for u0,w,l in BR: B=l*hat(du(u,u0)/w); y=y+B*np.clip(1-t*1.25,0,1)**1.2; x=x+o[...,0]*B*.22*(1-t); z=z+o[...,1]*B*.22*(1-t)
            for u0,ke,w,h in EY:
                if k>=ke: B=h*hat(du(u,u0)*(1-.55*t)/w,.35)*np.clip(1-(t-tk[ke])/.42,0,1)**.8; y=y+B; x=x+o[...,0]*B*.42; z=z+o[...,1]*B*.42
            xz=np.stack([x,z],-1)@Cy; return np.stack([c[0]+xz[...,0],y,c[1]+xz[...,1]],-1)
        def nor(u,t,k): t=np.minimum(t,.90); a=pos(u+.004,t,k)-pos(u-.004,t,k); b=pos(u,t+.02,k)-pos(u,t-.02,k); m=np.cross(b,a); m*=np.where((m[...,1:2]<0),-1,1); return N(m)
        tk=np.linspace(0,capt+.02,K+1) if tk is None else np.asarray(tk,float); L0=np.linalg.norm(pos(0,.6,0)-pos(0,0,0))/.6; g0=dict(group='thatch' if not far else 'pthatch')
        def grid(V,NN,LL,UU,ch,p,d):
            for i in range(len(V)-1):
                for j in range(len(V[0])-1):
                    q=[(V[a][b]*U,NN[a][b],LL[a][b]*U,UU[a][b]*U) for a,b in ((i,j),(i,j+1),(i+1,j+1),(i+1,j))]; m=np.cross(q[1][0]-q[0][0],q[2][0]-q[0][0])+np.cross(q[2][0]-q[0][0],q[3][0]-q[0][0]); p.quad(d,q if m@(q[0][1]+q[2][1])>0 else q[::-1],ch)
        if far:
            m=far; u=np.arange(m+1)/m
            for ts in ([0,.40],[.40,.80],[.80,1.]):
                for a in range(0,m,4):
                    k=int(np.searchsorted(tk,ts[0],'right'))-1 if ts[0] else 0; uu=u[a:a+5]; p=Part(s.mat(mat)); V=np.array([pos(uu,t,9)+nor(uu,t,9)*(th*.8 if t<1 else .0) for t in ts]); NN=np.array([nor(uu,t,9) for t in ts]); S_=np.array([[(uu_*per,t*L0) for uu_ in uu] for t in ts]); LL=np.dstack([S_[...,1],S_[...,0],0*S_[...,0]]); grid(V,NN,LL,S_,0,p,1); grid(V,NN,LL,S_,0,p,0)
                    if ts[0]==0: W2=V[0].copy(); W2[:,[0,2]]=np.array(c)+(W2[:,[0,2]]-np.array(c))*(1-lip/min(hw,hd)); q=np.array([V[0]-[0,th*1.2,0],W2-[0,th*.6,0]]); grid(np.array([V[0],V[0]-[0,th*1.2,0]]),np.array([NN[0],NN[0]]),LL,np.array([S_[0]-[0,.3],S_[0]-[0,.4]]),1,p,1)
                    s.add(p); p.info=dict(len=1.,cw=1.); p.group='pthatch'
            return []
        for k in range(K+(1 if cap else 0)):
            cp=cap and k==K; t0=capt if cp else tk[k]; t1=1. if (cp or k==K-1 and not cap) else min(tk[k+1]+.05,1.); pk=per*(1-t0)+4*rl*t0*.98 if rl else per*(1-t0); wt=tuft*(1.35 if cp else 1.); nt=max(5 if not rl else 8,int(round(pk/wt))); m=nt*(2 if cp else 4); j=np.arange(m); r=lambda a:(rng.random(m)*2-1)*a; TH=(eave if k==0 else th*(1.15 if cp else 1.)); ln=(t1-t0)*L0
            tip=j%2==0; bun=np.repeat(rng.random(nt)*2-1,m//nt)*.030; dt=(np.where(tip,-jag*(.8+.5*rng.random(m)),jag*(.35+.5*rng.random(m))) if cp else np.array([-1.15,-.10,-.55,.95])[j%4]*jag+r(.40)*jag+bun)/L0; uj=(j+r(.24))/m; of=TH*np.where(tip,1.05,.86)+r(.12)*TH+(0 if cp else np.array([.10,.02,.0,-.12])[j%4]*TH); tl=N(np.stack([r(1),r(1),r(1)],1))*.16; w1=lambda a:np.r_[a,a[:1]]
            uj=np.r_[uj,uj[0]+1]; dt,of=w1(dt),w1(of); tl=np.r_[tl,tl[:1]]; cw=pk/nt
            for a in range(0,m,8):
                q=np.arange(a,min(a+8,m)+1); uu=uj[q]; ta=np.maximum(t0+dt[q],-.03 if k==0 else 0); tm=t0+(t1-t0)*.42; p=Part(s.mat('roll' if cp and mat=='straw' else mat)); nn=[N(nor(uu,x,k)+tl[q]*y) for x,y in ((ta,1.),(tm,.6),(t1,0.))]
                V=np.array([pos(uu,ta,k)+nor(uu,ta,k)*of[q][:,None],pos(uu,tm,k)+nor(uu,tm,k)*(of[q]*.78+.004)[:,None],pos(uu,np.full(len(q),t1),k)+(np.array([0,.07,0]) if cp else nor(uu,np.full(len(q),t1),k)*.012)])
                sl=[(ta-t0)*L0,np.full(len(q),(tm-t0)*L0),np.full(len(q),ln)]; ac=q*cw/(m//nt); S_=np.array([np.stack([ac,x],1) for x in sl]); LL=np.dstack([S_[...,1]+jag,S_[...,0],0*S_[...,0]]); grid(V,nn,LL,S_,0,p,0); grid(V[[0,2]],np.array(nn)[[0,2]],LL[[0,2]],S_[[0,2]],0,p,1) if cp else grid(np.array([V[0][::2],V[2][::2]]),np.array([nn[0][::2],nn[2][::2]]),LL[[0,2]][:,::2],S_[[0,2]][:,::2],0,p,1)
                if k==0: I=V[0].copy(); I[:,[0,2]]=np.array(c)+(I[:,[0,2]]-np.array(c))*(1-lip/min(hw,hd)); I[:,1]+=.03; dn=np.tile([0,-1.,0],(len(q),1))*.9
                else: I=pos(uu,ta+.015,k)-nor(uu,ta,k)*.02; dn=-nn[0]*.5-np.array([0,.6,0])
                G=np.array([V[0],I]); SS_=np.array([np.stack([ac,0*ac],1),np.stack([ac,0*ac+(.10 if k==0 else TH)],1)]); L2=np.dstack([SS_[...,1]*.4,SS_[...,0],0*SS_[...,0]]); NL=np.array([N(dn+nn[0]*.6),N(dn)]); grid(G,NL,L2,SS_,1,p,0); qs=list(range(0,len(q),1 if cp else 2)); grid(G[:,qs],NL[:,qs],L2[:,qs],SS_[:,qs],1,p,1)
                p.edges=np.stack([V[0][:-1],V[0][1:]],1)*U; s.add(p); p.info=dict(len=ln*U,cw=cw*U); p.seed=sd+k*13; p.tone=1.; p.group='thatch'; p.dens=1.0
        out=[]
        for (u0,ke,w,h),(x,z,*_) in zip(EY,eyes): q=pos(u0,tk[ke]-.015,0); E=N(EV(u0)); o=np.array([E[0],E[1]])@Cy; n_=np.array([o[0],0,o[1]]); out.append((q+n_*.045,np.array([n_[2],0,-n_[0]]),n_))
        s.ridge_=(pos(near(-hw,0),1.,99),pos(near(hw,0),1.,99)); return out
    def eye(s,e,w=.36,h=.25):
        """little window under an eyebrow"""
        q,u,n=e; W=Wall(X(q+n*.10-[0,.02,0]),u,N(Y-n*.30)); s.slab(W,X([[-w*1.05,-.10],[w*1.05,-.10],[w*.66,h+.10],[-w*.66,h+.10]]),-.12*U,-.004*U,'hay',group='cheek',dens=.6); s.slab(W,X([[-w/2,0],[w/2,0],[w/2,h],[-w/2,h]]),-.03*U,.012*U,'glass',group='win',shut=False)
        g=dict(mid=False,group='win'); s.strip(W,X(0,0),X(0,h),.04*U,.035*U,.03*U,'beam',ch=0.,**g)
        for k in (-1,1): s.strip(W,X(k*(w/2+.03),-.03),X(k*(w/2+.03),h+.06),.07*U,.05*U,.07*U,'beam',ch=.008*U,**g)
        for v in (-.025,h+.03): s.strip(W,X(-w/2-.08,v),X(w/2+.08,v),.07*U,.06*U,.08*U,'board',ch=.008*U,**g)
    def whisk(s,p,out,H=.30,r=.085):
        """tied straw bundle that sticks up at the end of a ridge"""
        p=np.asarray(p,float); a=N(np.asarray(out,float)); g=dict(group='whisk',dens=.8); k=s.add(loft(s.mat('straw'),X(p-a*.10),frame(a),[(0,ngon(7,r*1.05*U)),((.10+H*.30)*U,ngon(7,r*.62*U)),((.10+H*.62)*U,ngon(7,r*1.05*U))],round=True,cap=(False,True),puff=.4,**g)); k.info.update(len=9.,cw=.05); s.lathe(X(p+a*H*.20),a,[(0,r*.60*U),(.01*U,r*.84*U),(.065*U,r*.84*U),(.075*U,r*.60*U)],7,'rope',group='whisk',lod2=False); F=frame(a)
        for i in range(6): t=i*np.pi/3+s.r(.2); e=F[1]*np.cos(t)+F[2]*np.sin(t); q=s.add(loft(s.mat('straw'),X(p+a*H*.34+e*r*.30),frame(N(a+e*.42),e),[(0,ngon(3,r*.30*U)),(H*.42*U,ngon(3,r*.62*U)),(H*s.u(.66,.86)*U,ngon(3,r*.08*U))],round=True,cap=(False,False),lod2=False,**g)); q.info.update(len=9.,cw=.05)
    # ---- timber-framed walls
    def bar(s,p,q,w=.17,h=None,mat='beam',up=Y,**k): k={**dict(mid=False,group='frame'),**k}; return s.beam(X(p),X(q),w*U,(h or w)*U,up=up,mat=mat,**k)
    def block(s,c,size,mat='stone',**k): k={**dict(ch=.02*U,puff=.14,jit=.008,group='foot'),**k}; k['jit']*=U; return s.box(X(c),X(size),mat,**k)
    def house(s,x0,x1,z0,z1,h,base=.34,rows=2,open=None,post=.17,quoin=.30,plate=True):
        """plaster box with corner posts on a stone base; open = {'S':[(u0,u1),...]} gaps in the stones. Returns the four walls (origin at the left foot)"""
        o={k:dict(holes=[(a*U,b*U,-1,9) for a,b in v]) for k,v in (open or {}).items()}
        for k in 'SENW': o.setdefault(k,{}); o[k]['size']=(.26*U,.42*U)
        o['N']['size']=o['W']['size']=(.38*U,.55*U); b0=len(s.parts); W=s.stone_base(x0*U,x1*U,z0*U,z1*U,-.1*U,base*U,rows,o,quoin=quoin*U,core=.03)
        I=.035; W2=dict(S=Wall(X(x0,0,z1-I),(1,0,0)),E=Wall(X(x1-I,0,z1),(0,0,-1)),N=Wall(X(x1,0,z0+I),(-1,0,0)),W=Wall(X(x0+I,0,z0),(0,0,1)))
        for k,w in W2.items():
            L=(x1-x0) if k in 'SN' else z1-z0; s.slab(w,X([[I,base-.05],[L-I,base-.05],[L-I,h],[I,h]]),-.02*U,0,'cream',group='wall',dens=.75)
            if plate: s.strip(w,X(.0,base+.05),X(L,base+.05),.12*U,.04*U,.09*U,'beam',mid=False,group='frame'); s.strip(w,X(0,h-.05),X(L,h-.05),.13*U,.045*U,.09*U,'beam',mid=False,group='frame')
        for x in (x0,x1):
            for z in (z0,z1): sx,sz=np.sign(x-(x0+x1)/2),np.sign(z-(z0+z1)/2); s.bar((x-sx*post*.42,base-.02,z-sz*post*.42),(x-sx*post*.42,h,z-sz*post*.42),post)
        return W2
    def stud(s,w,u,v0,v1,b=.13,u1=None,proud=.035): s.strip(w,X(u,v0),X(u if u1 is None else u1,v1),b*U,proud*U,.08*U,'beam',mid=False,group='frame')
    def door_(s,w,u,a=.50,h=1.0,t=.13,step=True):
        s.door(w,u*U,.03*U,a*U,h*U,arch=True,rec=.012,mat='board')
        for k in (-1,1): s.strip(w,X(u+k*(a/2+t*.42),-.06),X(u+k*(a/2+t*.42),h*.80),t*U,.085*U,.15*U,'beam',mid=False,group='frame')
        r=a/2+t*.42; k=np.linspace(np.pi*.02,np.pi*.98,4)
        for p,q in zip(k[:-1],k[1:]): p,q=p-.05,q+.05; s.strip(w,X(u+r*np.cos(p),h-a/2+r*np.sin(p)),X(u+r*np.cos(q),h-a/2+r*np.sin(q)),t*U,.095*U,.16*U,'beam',mid=False,group='frame')
        if step: q=w.at(u*U,0,.21*U)/U; s.block((q[0],.02,q[2]),(.56,.13,.28),R=np.array([w.U,Y,w.N]))
    def win(s,w,u,v,a=.35,h=.36,shut=True): s.window(w,u*U,v*U,a*U,h*U,shutters=shut)
    # ---- yard
    def rails(s,a,b,n=3,H=.42,rails=2,mat='grey'):
        """chunky fence between two ground points"""
        a,b=[np.array([p[0],0,p[1]],float) for p in (a,b)]; d=N(b-a); o=np.cross(d,Y)
        for i in range(n): c=a+(b-a)*i/(n-1); t=s.r(.03); s.beam(X(c-Y*.08),X(c+Y*(H+s.u(0,.06))+o*t),.10*U,.10*U,up=d,mat=mat,capch=.018*U,puff=.1,mid=False,group='fence')
        for r in range(rails):
            for i in range(n-1): p,q=a+(b-a)*i/(n-1),a+(b-a)*(i+1)/(n-1); y=H*(.36+.42*r); s.beam(X(p-d*.07+Y*(y+s.r(.03))+o*.065),X(q+d*.07+Y*(y+s.r(.03))+o*.065),.045*U,.085*U,mat=mat,mid=False,wob=2,group='fence')
    def blades(s,p,mat,n,L,r,w,spread=.5,group='veg',peak=.6,**k):
        """bunch of n pointed blades or ears"""
        p=np.asarray(p,float); o=s.u(0,6)
        for i in range(n):
            a=o+i*2*np.pi/n+s.r(.3); e=np.array([np.cos(a),0,np.sin(a)]); z=spread*(s.u(.7,1.2) if i else .1); l=L*s.u(.82,1.12); s.add(loft(s.mat(mat),X(p+e*r*(1 if i else 0)),frame(N(Y+e*z),e),[(0,ngon(3,w*.45*U)),(l*peak*U,ngon(3,w*U)),(l*U,ngon(3,w*.10*U))],round=True,cap=(False,False),**{'group':group,'dens':.75,'lod2':group=='veg' and i in (1,3,5),**k}))
    def tuftv(s,p,mat,r,h,n=9,sp=.5,open_=1.25):
        """leaf rosette"""
        q=ngon(n,1.,s.u(0,6))*np.where(np.arange(n)%2,1.2,.74)[:,None]; ax=N([s.r(.12),1,s.r(.12)]); return s.add(loft(s.mat(mat),X(p)-Y*.01,frame(ax),[(0,q*r*sp*U),(h*.55*U,q*r*U),(h*U,q*r*open_*.62*U)],round=True,cap=(False,True),puff=.3,group='veg'))
    def cabbage(s,p,r=.13):
        p=np.asarray(p,float); k=9; q=ngon(k,1.,s.u(0,6))*(1+(s.rng.random((k,1))-.5)*.36); s.add(loft(s.mat('cab'),X(p),frame(Y),[(0,q*r*.55*U),(r*.42*U,q*r*1.18*U),(r*.62*U,q*r*.70*U)],round=True,cap=(False,True),group='veg',lod2=False)); s.lathe(X(p+Y*r*.35),Y,[(0,r*.70*U),(r*.42*U,r*.82*U),(r*.90*U,r*.60*U),(r*1.15*U,.003)],7,'lettuce',group='veg')
    def pumpkin(s,p,r=.14):
        p=np.asarray(p,float); q=ngon(12,1.)*np.where(np.arange(12)%2,1.,.86)[:,None]; H=r*1.35; s.add(loft(s.mat('orange'),X(p),frame(N([s.r(.2),1,s.r(.2)])),[(0,q*r*.6*U),(H*.28*U,q*r*U),(H*.68*U,q*r*.96*U),(H*U,q*r*.42*U)],round=True,cap=(False,True),puff=-.2,group='veg')); s.bar(p+Y*H*.9,p+Y*(H+.09)+[.03,0,0],.045,mat='carrot',ch=0.,group='veg',lod2=False)
    def carrots(s,p,r=.10,h=.20):
        p=np.asarray(p,float); s.lathe(X(p-Y*.02),Y,[(0,.045*U),(.06*U,.05*U),(.075*U,.02*U)],6,'orange',group='veg'); s.blades(p+Y*.03,'carrot',6,h*1.25,.02,.042,.62)
    def bed(s,x0,x1,z0,z1,rows,along='x',crop=('cab','carrot','pump'),h=.11,step=.27,skip=0.,edge=True):
        """raised bed: ridged soil framed with boards, one crop per row"""
        cx,cz=(x0+x1)/2,(z0+z1)/2
        if edge:
            for z in (z0,z1): s.beam(X(x0-.05,h*.38,z),X(x1+.05,h*.38,z),.075*U,.19*U,mat='grey',group='bed')
            for x in (x0,x1): s.beam(X(x,h*.34,z0),X(x,h*.34,z1),.075*U,.17*U,mat='grey',group='bed')
            for x in (x0,x1):
                for z in (z0,z1): s.bar((x,-.05,z),(x,h+.13,z),.11,mat='beam',capch=.015*U,group='bed')
        a0,a1,b0,b1=(x0,x1,z0,z1) if along=='x' else (z0,z1,x0,x1); w=(b1-b0)/rows; P=lambda a,b,y:np.array([a,y,b]) if along=='x' else np.array([b,y,a])
        for i in range(rows):
            b=b0+w*(i+.5); F=frame(P(1,0,0)*1.); q=np.array([[-.5*w,-.10],[.5*w,-.10],[.5*w,h*.45],[.24*w,h],[-.24*w,h],[-.5*w,h*.45]])*U; s.add(loft(s.mat('soil'),X(P(a0,b,0)),F,[(x*U,q*[1,s.u(.94,1.08)]) for x in np.linspace(0,a1-a0,4)],0.,cap=(True,True),group='soil',dens=.8)); cr=crop[i%len(crop)]; st=step*(1.25 if cr=='pump' else .85 if cr=='carrot' else 1.); n=max(1,int((a1-a0-.12)/st))
            for j in range(n):
                if s.u(0,1)<skip: continue
                p=P(a0+(a1-a0)*(j+.5)/n+s.r(.02),b+s.r(.015),h-.01); 
                if cr=='cab': s.cabbage(p,s.u(.115,.14))
                elif cr=='carrot': s.carrots(p,s.u(.085,.105),s.u(.17,.23))
                elif cr=='pump': s.pumpkin(p,s.u(.115,.15)); 
                else: s.tuftv(p,'lettuce',s.u(.10,.12),.13,10,.4,1.15)
    def hen(s,p,yaw=0.,mat='hen',k=1.,peck=False):
        """hen, 0.28 high; yaw from +x towards +z"""
        c=np.array([p[0],0,p[1]],float); R=rotY(yaw); f=R[0]; P=lambda x,y,z=0.:X(c+(f*x+Y*y+R[2]*z)*k); g=dict(group='hen'); u=N(f*1.+Y*.25); F=frame(u); q=ngon(8,1.,np.pi/8)
        s.add(loft(s.mat(mat),P(-.13,.13),F,[(x*k*U,q*[a*k*U,b*k*U]) for x,a,b in ((0,.012,.035),(.05,.055,.06),(.13,.082,.080),(.20,.068,.072),(.255,.025,.03))],round=True,cap=(True,True),**g))
        n0,n1=((.10,.18),(.165,.285)) if not peck else ((.11,.14),(.20,.075)); a=N(f*(n1[0]-n0[0])+Y*(n1[1]-n0[1])); L=np.hypot(n1[0]-n0[0],n1[1]-n0[1])*k; s.add(loft(s.mat(mat),P(*n0),frame(a),[(0,ngon(6,.055*k*U)),(L*.6*U,ngon(6,.036*k*U)),(L*U,ngon(6,.042*k*U)),((L+.035*k)*U,ngon(6,.018*k*U))],round=True,cap=(False,True),**g))
        h=n1; s.beam(P(h[0]+.02,h[1]),P(h[0]+.085,h[1]-.015),.032*k*U,.028*k*U,mat='beak',ch=0.,mid=False,taper=.2,lod2=False,**g); s.beam(P(h[0]-.035,h[1]+.045),P(h[0]+.035,h[1]+.045),.018*k*U,.05*k*U,mat='red',ch=0.,mid=False,**g); s.beam(P(h[0]+.035,h[1]-.02),P(h[0]+.03,h[1]-.055),.022*k*U,.024*k*U,mat='red',ch=0.,mid=False,lod2=False,**g)
        for i in (-1,0,1): s.beam(P(-.10,.15,i*.012),P(-.20-.02*(i==0),.27-.02*abs(i),i*.035),.030*k*U,.065*k*U,mat=mat,ch=0.,mid=False,taper=.6,lod2=i==0,**g)
        for i in (-1,1): s.beam(P(.01,.08,i*.035),P(.015,-.01,i*.038),.018*k*U,.018*k*U,mat='beak',ch=0.,mid=False,lod2=False,**g)
    def cow(s,p,yaw=0.,graze=True,k=.90):
        """cow, 1.05 long, 0.72 at the back; yaw from +x towards +z (head)"""
        c=np.array([p[0],0,p[1]],float); R=rotY(yaw); f,r=R[0],R[2]; P=lambda x,y,z=0.:X(c+(f*x+Y*y+r*z)*k); g=dict(group='cow'); q=ngon(10,1.,np.pi/10); sq=np.sign(q)*np.abs(q)**.72
        s.add(loft(s.mat('cow'),P(-.42,.50),frame(f),[(x*U,sq*[a*U,b*U]+[0,o*U]) for x,a,b,o in ((0,.10,.12,.03),(.05,.17,.19,.0),(.25,.205,.215,-.01),(.50,.20,.215,-.015),(.72,.16,.20,.0),(.80,.09,.12,.03))],round=True,cap=(True,True),**g))
        for x in (-.32,.27):
            for z in (-.115,.115): s.beam(P(x,.42,z),P(x+s.r(.02),.05,z),.13*U,.13*U,up=f,mat='cow',taper=.62,mid=False,ch=.02*U,**g); s.beam(P(x,.08,z),P(x,-.02,z),.095*U,.095*U,up=f,mat='dark',ch=.012*U,mid=False,**g)
        a,b=(P(.30,.56),P(.55,.36)) if graze else (P(.30,.58),P(.52,.72)); s.beam(a,b,.17*U,.24*U,mat='cow',taper=.75,mid=False,ch=.04*U,**g)
        h0,h1=((.50,.42),(.70,.12)) if graze else ((.46,.76),(.74,.62)); s.beam(P(*h0),P(*h1),.19*U,.19*U,mat='cowb',taper=.72,mid=False,ch=.035*U,capch=.02*U,**g); d=N(P(*h1)-P(*h0)); s.beam(P(*h1)-d*.02,P(*h1)+d*.045,.155*U,.145*U,mat='muzzle',ch=.03*U,capch=.02*U,mid=False,**g)
        for z in (-1,1): e=P(*h0)+d*.05*U; s.beam(e+r*z*.08*U,e+r*z*.21*U-Y*.03*U,.075*U,.03*U,mat='cowb',ch=0.,taper=.5,mid=False,**g); m=(P(*h0)+P(*h1))/2-d*.03*U; s.beam(m+r*z*.075*U,m+r*z*.098*U,.035*U,.05*U,mat='dark',ch=0.,mid=False,**{**g,'lod2':False}); s.pipe([e+r*z*.06*U-d*.03*U,e+r*z*.14*U-d*.07*U+f*.02,e+r*z*.15*U-d*.17*U+f*.04],.024*U,5,'horn',bend=.03,k=1,taper=.35,group='cow',cap=(False,True))
        s.pipe([P(-.41,.62),P(-.48,.52),P(-.47,.26)],.020*U,5,'cow',bend=.04,k=1,group='cow'); s.lathe(P(-.47,.27),-Y,[(0,.012*U),(.06*U,.04*U),(.12*U,.005*U)],5,'dark',group='cow'); s.lathe(P(-.18,.33),-Y,[(0,.10*U),(.05*U,.08*U),(.07*U,.01*U)],7,'muzzle',group='cow',lod2=False)
    def corn(s,x0,x1,z0,z1,H=.42,st=.17,hole=None):
        """field of standing corn: chunky clumps in slightly crooked rows"""
        nx,nz=int(round((x1-x0)/st)),int(round((z1-z0)/st))
        for i in range(nx):
            for j in range(nz):
                x,z=x0+(x1-x0)*(i+.5)/nx+s.r(.025),z0+(z1-z0)*(j+.5)/nz+s.r(.025)
                if hole and hole(x,z): continue
                h=H*s.u(.86,1.10); i0=len(s.parts); s.blades((x,-.02,z),'grain',5,h,st*.28,st*.25,.24,group='corn',peak=.70,lod1=True); s.add(loft(s.mat('grain'),X(x,-.02,z),frame(Y),[(0,ngon(5,st*.50*U,s.u(0,6))),(h*.66*U,ngon(5,st*.62*U,s.u(0,6)))],round=True,cap=(False,True),puff=.6,group='cornb',dens=.7))
                for p in s.parts[i0:]: p.info.update(y0=0,H=H*U)
    def sunflower(s,p,H=.85,face=(.5,.62,.6)):
        """tall flower with a big golden head turned to the viewer"""
        p=np.array([p[0],0,p[1]],float); f=N(np.asarray(face,float)+[s.r(.15),0,s.r(.15)]); t=p+Y*H+[s.r(.04),0,s.r(.04)]; s.bar(p-Y*.03,t,.045,mat='carrot',ch=0.,group='stem')
        q=ngon(16,1.,s.u(0,6))*np.where(np.arange(16)%2,1.12,.80)[:,None]; c=t+f*.05; k=s.add(loft(s.mat('petal'),X(c),frame(f),[(0,q*.12*U),(.030*U,q*.165*U)],round=True,cap=(True,True),puff=.2,group='sun')); s.lathe(X(c+f*.025),f,[(0,.085*U),(.03*U,.07*U),(.045*U,.01*U)],8,'heart',group='sun',thin=(1,))
        for h,d in ((.42,1),(.62,-1)): b=p+(t-p)*h; e=N([d*.7,.25,-d*.5+.3]); s.add(loft(s.mat('carrot'),X(b),frame(e),[(0,rect(.03*U,.012*U)),(.10*U,rect(.13*U,.012*U)),(.22*U,rect(.02*U,.010*U))],0.,group='leaf',lod2=False))
    def sheaf(s,p,H=.46,r=.13,lean=(0,0)):
        """tied sheaf standing on the ground"""
        a=N([lean[0],1,lean[1]]); q=ngon(9,1.)*np.where(np.arange(9)%2,1.15,.9)[:,None]; k=s.add(loft(s.mat('straw'),X(p[0],0,p[1])-Y*.01,frame(a),[(0,q*r*1.15*U),(H*.45*U,ngon(9,r*.55*U)),(H*.85*U,q*r*1.15*U),(H*U,q*r*.6*U)],round=True,cap=(False,True),puff=.3,group='sheaf')); k.info.update(len=9.,cw=.05); s.lathe(X(p[0],0,p[1])+a*H*.40*U,a,[(0,r*.5*U),(0,r*.68*U),(.06*U,r*.68*U),(.06*U,r*.5*U)],8,'rope',group='sheaf')
    def fork(s,a,b):
        """hay fork from the tines a to the handle end b"""
        a,b=np.asarray(a,float),np.asarray(b,float); d=N(b-a); e=N(np.cross(d,Y)); s.bar(a+d*.18,b,.04,mat='honey',ch=0.,group='tool'); s.bar(a+d*.18-e*.09,a+d*.18+e*.09,.04,mat='honey',ch=0.,group='tool')
        for k in (-1,0,1): s.bar(a+e*k*.08,a+d*.20+e*k*.08,.028,mat='iron',ch=0.,group='tool')
    # ---- mill
    def wheel_(s,c,yaw,R,w,phase,r0=.22,slats=4):
        """sail cross; becomes the node 'sails'. yaw = direction of the axle from +z towards +x"""
        ax=np.array([np.sin(yaw),0,np.cos(yaw)]); c=np.asarray(c,float); F=np.array([ax,np.cross(Y,ax),Y]); s.move_=dict(c=c,yaw=float(yaw)); a0,a1=-.30*w,.70*w; r1=r0+.10
        with s.opts(move=True):
            for k in range(4):
                a=phase+k*np.pi/2; d=F[1]*np.cos(a)+F[2]*np.sin(a); e=np.cross(ax,d); P=lambda x,y,z=0.:c+d*x+e*y+ax*z; rs=s.rng; s.rng=np.random.default_rng(77); i0=len(s.parts); g=dict(group='sail',up=ax)
                s.bar(P(.05,0),P(R+.03,0),.085,.08,'beam',taper=.72,capch=.01*U,**g)
                for y in (a0,a1): s.bar(P(r1-.03,y),P(R,y),.055,.055,'board',ch=.006*U,**g)
                for x in (r1,R-.03): s.bar(P(x,a0-.03),P(x,a1+.03),.06,.065,'board',ch=.008*U,**g)
                for j in range(1,slats): x=r1+(R-.03-r1)*j/slats; s.bar(P(x,a0,.034),P(x,a1,.034),.032,.028,'board',ch=0.,**{**g,'lod2':False})
                xs=np.linspace(r1,R-.04,4); cv=lambda V:V-ax*(.05*U*np.sin(np.clip(((V-X(c))@d/U-r1)/(R-r1),0,1)*np.pi))[...,None]*0
                for y0,y1 in ((a0+.02,-.03),(.03,a1-.02)): s.add(loft(s.mat('canvas'),X(c),np.array([d,e,ax]),[(x*U,np.array([[y0,-.012],[y1,-.012],[y1,.012],[y0,.012]])*U) for x in (r1,R-.04)],0.,group='canvas',cap=(False,False)))
                if k:
                    for j,p in enumerate(s.parts[i0:]): o=s.parts[first+j]; p.like=o.id; p.seed=o.seed; p.tone=o.tone
                else: first=i0
                s.rng=rs
            hub=lambda x0,x1,ra,rb,m:s.add(loft(s.mat(m),X(c),frame(ax),[(x0*U,ngon(8,ra*U,np.pi/8)),(x1*U,ngon(8,rb*U,np.pi/8))],0.,capch=(0,min(.02,abs(x1-x0)*.4)*U),puff=.2,group='hub'))
            hub(-.07,.075,.125,.115,'beam'); hub(.07,.11,.075,.06,'iron'); hub(.10,.15,.04,.025,'honey')
    def flag_(s,foot,H,to=(.62,0,-.78)): s.flag(X(foot),H*U,to,size=(.38*U,.24*U),r=.020*U)
def finish(b,name,G,proxy,keep,quick,shift=(0,0),sketch=False,scale=1.):
    """bake and write all levels in tiles, centred by 'shift'; the moving parts get a node of their own"""
    from . import bake as K,far as F
    K.OUT=dict(scale=scale/U,k=scale,shift=shift,move=b.move_,ids={p.id for p in b.parts if p.move})
    if sketch: S=K.soup(b.parts,0); uv=np.ones((len(S['P']),3,2)); K.write('out',name,S,uv,1,material='x',node='Mesh_0'); V=S['P'].reshape(-1,3)/U; print('bbox',V.min(0).round(2),V.max(0).round(2)); return
    F.export(b,G*U,name,'farm',proxy,keep,quick=quick,low=.0,lights=b.lights)
