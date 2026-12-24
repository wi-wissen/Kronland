"""Archery parts: coiled straw targets, arrows, bows, walnut shake roofs shaped like an arrow head, trodden shooting lanes.
Arguments in TILES like farmkit; internally 1 tile = U units."""
from .farmkit import *
RED,CREAM=(188,40,28),(246,232,200)
def face(coils=11):
    """front of a target: painted rings over a coiled straw rope. info R = radius"""
    def rad(L,c): return np.hypot(L[:,1],L[:,2])/c.info['R']
    def col(c):
        r=rad(c.L,c); a=np.arctan2(c.L[:,2],c.L[:,1]); z=np.c_[r*4,a*6,a*0]; w=r+.030*(vn(c.P,24,c.seed)-.5); o=np.tile(A(224,172,84),(len(r),1)); o=mix(o,A(150,98,38),ss(.5,.8,vn(np.c_[a*60*r,r*20,r*0],1.,c.seed+1))*.5)
        e=.012
        for lo,hi,k in ((.66,.88,CREAM),(.44,.66,RED),(.21,.44,CREAM),(-1,.21,RED)): o=mix(o,A(*k),ss(lo-e,lo+e,w)*ss(hi+e,hi-e,w))
        o=mix(o,A(214,160,82),ss(.66,.78,fbm(c.P,(17,17,17),c.seed+4))*.55)              # paint rubbed off
        g=np.abs(np.modf(r*coils)[0]-.5)*2; o=o*(1-.26*ss(.72,1.,g))[:,None]; return o*(1+.12*(vn(c.P,40,c.seed+6)-.5))[:,None]
    return Mat(col,lambda c,L:-.012*ss(.6,1.,np.abs(np.modf(rad(L,c)*coils)[0]-.5)*2),A(255,240,200),.5,.008,(.66,.48,.34),.72)
def rim(n=9):
    """wound straw edge with rope lashings"""
    def col(c):
        a=np.arctan2(c.L[:,2],c.L[:,1])/2/np.pi*n; t=np.abs(np.modf(np.abs(a+20))[0]-.5); z=np.c_[c.L[:,0],a,a*0]; o=mix(np.tile(A(218,164,76),(len(a),1)),A(140,88,32),ss(.46,.76,vn(z,(75,9,1),c.seed))*.65); o=mix(o,A(250,212,122),ss(.6,.85,vn(z,(60,14,1),c.seed+3))*.5); return mix(o,A(112,66,34)*1.,ss(.085,.055,t))
    return Mat(col,None,A(250,214,130),.5,.008,(.62,.44,.26),.8)
def shake(tones=((116,80,52),(100,68,44),(132,94,62),(88,60,40),(110,82,58)),light=(188,148,104),dark=(50,34,24),moss=(108,114,46)):
    """split walnut board: footprint like tile()"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*tones[int(r.integers(len(tones)))])*(1+.14*(r.random()-.5)); q=c.L; o=np.tile(b,(len(q),1)); s=vn(q,(8,85,6),c.seed+1); m=fbm(q,(9,30,6),c.seed+2)
        o=mix(o,A(*dark),ss(.5,.82,m)*.55); o=mix(o,A(*light),ss(.55,.9,s)*.32); o=mix(o,A(*dark),ss(.76,.84,vn(q,(8,110,4),c.seed+5))*.5); v=ss(0,1,(q[:,2]-c.info['v0'])/max(c.info['v1']-c.info['v0'],1e-6)); o=mix(o,A(*light),(1-v)**2*.28); o=mix(o,A(*dark),ss(.45,1.,v)*.5); g=fbm(c.P,(6,6,6),91); return mix(o,A(*moss),ss(.60,.74,g)*.42)
    return Mat(col,lambda c,L:.006*(vn(L,(8,85,6),c.seed+1)-.5)+.004*(fbm(L,(9,30,6),c.seed+2)-.5),A(*light),.95,.010,(.60,.46,.36),.66)
def feather(c0,c1):
    """vane: barbs slanting from the shaft"""
    def col(c): q=c.L; s=vn(np.c_[(q[:,0]*0+q[:,1]*1.+q[:,2]*.8),q[:,0]*0,q[:,0]*0],(95,1,1),c.seed); return mix(np.tile(A(*c0),(len(q),1)),A(*c1),ss(.45,.8,s)*.7)
    return Mat(col,None,A(255,250,230),.5,.006,(.72,.58,.44),.7)
class AB(HB):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood
        s.m.update(tile=shake(),deck=M.flat((52,36,26)),face=face(),rim=rim(),white=feather((250,240,214),(206,182,140)),redf=feather((200,48,32),(140,26,20)),track=M.dust((178,146,94),(140,108,64),(206,176,122)),bow=W((156,74,34),(100,42,20),(222,140,78)))
        s.m.update(wicker=M.hay((156,104,52),(92,56,26),(206,154,92)),plank=M.worn(W((156,108,68),(104,68,40),(212,166,116)),k=.40,lo=.56),grey=M.worn(W((178,130,80),(122,84,48),(228,186,130)))); s.m['plank'].st=s.m['grey'].st=.86; s.m['tile'].st=.62; s.m['tile'].cav=A(.60,.46,.36); s.m['track'].st=.45
    # ---- target
    def target(s,c,n,r=.45,t=.15,seg=26):
        """straw boss with painted rings; c = middle of the face"""
        c=np.asarray(c,float); n=N(n); g=dict(group='target'); ph=np.pi/seg
        s.lathe(X(c),-n,[(0,.955*r*U),(t*.18*U,1.0*r*U),(t*.6*U,1.0*r*U),(t*U,.86*r*U)],seg,'rim',ph=ph,cap=(False,True),thin=(1,),lod2=False,**g)
        p=s.add(loft(s.mat('face'),X(c-n*.02),frame(n),[(0,ngon(seg,r*.955*U,ph)),(.032*U,ngon(seg,r*.955*U,ph))],0.,capch=(0,.012*U),cap=(False,True),dens=1.35,lod2=False,**g)); p.info['R']=r*.955*U
    def ptarget(s,c,n,r=.45,t=.15):
        """coarse stand-in for the far level"""
        c=np.asarray(c,float); n=N(n); s.add(loft(s.mat('face'),X(c-n*t),frame(n),[(0,ngon(12,r*.98*U)),((t+.012)*U,ngon(12,r*.98*U))],0.,cap=(True,True),group='ptarget'))
    def uv(s,n): n=N(n); u=N(np.cross(Y,n)); return u,np.cross(n,u)
    def standing(s,c,n,r=.45,back=.26,spread=.80):
        """target on a three-legged easel"""
        c=np.asarray(c,float); n=N(n); u,v=s.uv(n); s.target(c,n,r); h=N([n[0],0,n[2]]); top=c-n*.20+v*r*.86
        for k in (-1,1): f=c+u*k*r*spread-n*.12; f=f-v*(f[1]+.06)/v[1]; s.bar(f,top+u*k*.06+v*.06,.125,.11,up=n,capch=.012*U)
        s.bar(top-n*.04+v*.02,np.array([top[0],-.06,top[2]])-h*back,.10,up=u)
        q=c-v*(r+.035)-n*.06; s.bar(q-u*r*.80,q+u*r*.80,.10,.22,mat='board',up=v,capch=.012*U)
    def arrow(s,tip,d,L=.44,k=1.,red=False,w=.030,sink=.05):
        """arrow stuck at 'tip'; d points from the tip to the feathers"""
        tip=np.asarray(tip,float); d=N(d); s.bar(tip-d*sink,tip+d*L,w*k,mat='honey',ch=0.,group='arrow',lod2=False); u,v=s.uv(d) if abs(d[1])<.95 else (np.array([1.,0,0]),np.array([0,0,1.]))
        for j,a in enumerate((u*.7+v*.7,u*.7-v*.7)): q=tip+d*(L-.09*k); s.bar(q-d*.075*k,q+d*.075*k,.012*k,.115*k,mat='redf' if red else 'white',up=a,ch=0.,group='arrow',lod2=j==0)
    def hits(s,c,n,r,P,seed=0):
        """arrows in a target at (u,v) in shares of the radius"""
        u,v=s.uv(n)
        for i,(a,b) in enumerate(P): s.arrow(np.asarray(c,float)+u*a*r+v*b*r,N(n)+u*s.r(.16)+v*(.10+s.r(.10)),.38,red=i%2==1)
    def bigarrow(s,foot,top,flag=.06,w=.075):
        """giant arrow shot into the roof: carries the flag below its feathers"""
        a,b=np.asarray(foot,float),np.asarray(top,float); d=N(b-a); g=dict(group='pole'); L=np.linalg.norm(b-a)
        s.add(loft(s.mat('honey'),X(a),frame(d),[(0,ngon(7,w*.55*U)),(L*U,ngon(7,w*.48*U))],round=True,cap=(False,True),**g))
        s.lathe(X(b-d*.035),d,[(0,w*.5*U),(.01*U,w*.8*U),(.05*U,w*.8*U),(.07*U,w*.3*U)],7,'rope',cap=(False,True),lod2=False,**g)
        for i in range(3):
            t=i*2*np.pi/3+.5; F=frame(d); e=F[1]*np.cos(t)+F[2]*np.sin(t); q=np.array([[-.07,.02],[-.02,.15],[-.12,.18],[-.31,.15],[-.38,.02]]); m=np.cross(d,e); s.add(loft(s.mat('white' if i else 'redf'),X(b)-m*.011*U,np.array([m,d,e]),[(0,q*U),(.022*U,q*U)],0.,capch=(0,0),group='feather'))
        s.lathe(X(b-d*.41),d,[(0,w*.5*U),(.008*U,w*.74*U),(.04*U,w*.74*U),(.048*U,w*.5*U)],7,'rope',lod2=False,**g)
        to=N([.62,0,-.78]); sd=np.cross(to,Y); W_,h=.38*U,.24*U; y1=b-d*.43; c=X(y1-d*.12); n=7; xs=np.linspace(0,W_,n)
        def warp(V): x=(V-c)@to; y=(V-c)@Y; z=(V-c)@sd; t=x/W_; return c+to*(x*(1-.06*t)+y*(d@to))[...,None]+Y*(y*(1-.10*t)-.10*h*t*t)[...,None]+sd*(z+.017*np.sin(t*2*np.pi*1.25+y/h*.7)*np.minimum(t*2.2,1))[...,None]
        s.add(loft(s.mat('team'),c,np.array([to,Y,np.cross(to,Y)]),[(x+.02*U,rect(h,.007)) for x in xs],0.,warp=warp,group='flag',flag=True,dens=1.25))
    # ---- roofs
    def hat(s,c,E,r,H,over=.20,rows=3,tw=.40,flare=.10,upto=1.,hip=.13):
        """four-sided shake roof with swept eaves, like an arrow head; upto<1: only the lower part (skirt round a tower)"""
        i0=len(s.parts); c=X(c[0],E,c[1]); r,H,ov_,tw=r*U,H*U,over*U,tw*U; tl=np.hypot(r,H); co,si=r/tl,H/tl; ov=ov_/co; t1=tl*upto
        for i in range(4):
            a=np.pi/2*i; o=np.array([np.sin(a),0,np.cos(a)]); u=np.array([np.cos(a),0,-np.sin(a)]); O=c+o*r; T=-o*co+Y*si; e=r+ov_; m=r/tl
            s.tiles(O,u,T,t1=t1-.01,rows=rows,tw=tw,s0=-e,s1=e,over=ov,cuts=(((1,m),r-.004),((-1,m),r-.004)),th=.026,wild=1.9,gap=.005,lap=1.2,yaw=.03); w1=r*(1-upto); s.deck(O,u,T,[[-e+.012,-ov+.012],[e-.012,-ov+.012],[w1,t1],[-w1,t1]] if upto<1 else [[-e+.012,-ov+.012],[e-.012,-ov+.012],[0,tl-.004]],mat='deck')
            d=o*r+u*r; b=c+d*(1+ov_/r)-Y*(ov_*H/r); t=c+d*(1-upto)+Y*H*upto; n=N(N(d)*si+Y*co); s.beam(b+n*.022-N(t-b)*.02,t+n*.018,hip*U,hip*.75*U,up=n,mat='beam',mid=True,capch=.010,group='ridge')
        def f(V): q=np.maximum(np.abs(V[...,0]-c[0]),np.abs(V[...,2]-c[2]))/(r+ov_); o=V.copy(); o[...,1]+=flare*U*np.clip((q-.45)/.55,0,1.1)**2-.035*U*np.sin(np.clip(q,0,1)*np.pi); return o
        s.settle(f,s.parts[i0:])
    def gable(s,x0,x1,zf,yf,zr,yr,zb,yb,rows=(2,2),tw=.42,sag=.05,barge=(True,True)):
        """long shake roof, ridge along x; eaves zf (front) and zb (back)"""
        i0=len(s.parts); q=lambda *v:X(*v); s.slope(q(x0,yf,zf),q(x1,yf,zf),q(x0,yr,zr),None,rows[0],tw=tw*U); s.slope(q(x1,yb,zb),q(x0,yb,zb),q(x1,yr,zr),None,rows[1],tw=tw*U)
        s.beams([q(x,yr+.03,zr) for x in np.linspace(x0-.05,x1+(.05 if barge[1] else 0),5)],.14*U,.12*U,mat='beam',capch=.01,group='ridge')
        for x,o,on in ((x0+.02,-1,barge[0]),(x1-.02,1,barge[1])):
            if on:
                for z,y in ((zf+.03,yf-.03),(zb-.03,yb-.03)): s.barge(q(x,yr,zr),q(x,y,z),(o,0,0),w=.13*U,T=.075*U,lift=.035*U)
        s.swag(i0,x0*U,x1*U,yr*U,min(yf,yb)*U,sag*U,ends=.02*U,kick=.03*U)
    # ---- ground
    def track(s,x0,x1,z,w=.42,h=.022,n=7):
        """trodden strip with a ragged edge"""
        xs=np.linspace(x0,x1,n); up=[(x+s.r(.05),z+w/2*(s.u(.70,1.15))) for x in xs]; dn=[(x+s.r(.05),z-w/2*(s.u(.70,1.15))) for x in xs]; m=z+s.r(.02)
        for i in range(n-1):
            q=np.array([dn[i],up[i],up[i+1],dn[i+1]]); e0=.35 if i==0 else 1; e1=.35 if i==n-2 else 1; q[:2,1]=z+(q[:2,1]-z)*e0; q[2:,1]=z+(q[2:,1]-z)*e1
            zx=q[:,::-1]*U; a=(zx[:,0]*np.roll(zx[:,1],-1)-zx[:,1]*np.roll(zx[:,0],-1)).sum(); zx=zx if a>0 else zx[::-1]; s.add(loft(s.mat('track'),(0,0,0),ZX,[(-.02*U,zx),(h*U,zx)],0.,cap=(False,True),group='track',dens=.55))
    # ---- gear
    def divider(s,x0,x1,z,n=3,H=.24):
        """low split rail between two lanes"""
        for i in range(n): x=x0+(x1-x0)*i/(n-1); s.bar((x,-.08,z),(x+s.r(.02),H+s.u(0,.04),z+s.r(.02)),.12,up=(1,0,0),capch=.02*U,puff=.1,group='fence')
        s.bar((x0-.10,H-.05,z+.075),(x1+.10,H-.04,z+.075),.075,.12,mat='board',mid=True,wob=2,capch=.01*U,group='fence')
    def bowp(s,c,u,v,H=.72,r=.026,arch=.16):
        """hanging or standing bow: middle of the grip c, u = direction of the belly, v = along the string"""
        c,u,v=np.asarray(c,float),N(u),N(v); t=np.linspace(-1,1,7); P=[c+v*H/2*x-u*arch*(x*x)+u*(.05*abs(x)**6) for x in t]; s.pipe([X(p) for p in P],r*U,5,'bow',bend=.01,k=1,cap=(True,True),group='bow',lod2=False); s.bar(P[0],P[-1],.014,mat='white',ch=0.,group='bow',lod2=False); s.bar(c-v*.06,c+v*.06,.065,mat='leather',ch=.01*U,group='bow',lod2=False)
    def quiver(s,c,r=.14,H=.36,n=6):
        """wicker basket full of arrows, feathers up"""
        c=np.asarray(c,float); s.lathe(X(c-Y*.03),Y,[(0,r*.78*U),(H*.5*U,r*U),((H+.03)*U,r*1.0*U)],10,'wicker',group='quiver'); s.lathe(X(c+Y*H),Y,[(0,r*1.0*U),(.001*U,r*.88*U),(-.10*U,.004)],10,'dark',group='quiver',lod2=False)
        for y,q in ((.03,.90),(H*.5,1.02),(H-.05,1.02)): s.lathe(X(c+Y*y),Y,[(0,r*q*U),(.005*U,r*(q+.10)*U),(.045*U,r*(q+.10)*U),(.05*U,r*q*U)],10,'rope',group='quiver',lod2=False)
        for i in range(n): a=i*2.4+.4; k=.55*r if i else 0; e=np.array([np.cos(a),0,np.sin(a)]); s.arrow(c+e*k+Y*(H-.06),Y+e*.22,.30,k=1.12,red=i%2==1)
    def bench(s,c,yaw,L=.62,W=.32,H=.34): return s.table(X(c),yaw,L*U,W*U,H*U)
    def pstand(s,c,n=(1.,0,0)):
        """arrow rest on the shooting line: forked post, arrows stuck in a straw block"""
        c=np.asarray(c,float); s.beam(X(c+[0,.13,-.17]),X(c+[0,.13,.17]),.22*U,.26*U,mat='hay',ch=.03*U,capch=.03*U,mid=False,puff=.15,group='hay')
        for z in (-.09,.09): s.beam(X(c+[0,.13,z-.02]),X(c+[0,.13,z+.02]),.235*U,.275*U,mat='rope',ch=.03*U,mid=False,wob=0,group='hay')
        for z,k in ((-.12,0),(0,1),(.11,0)): s.arrow(c+[s.r(.03),.24,z],[.25+s.r(.12),1,s.r(.25)],.34,k=1.1,red=k==1)
def save_(b,name,p,SP,keep,mat='archery'):
    from . import bake as K,far as F
    V=np.concatenate([q.arr(1)[0].reshape(-1,3) for q in b.parts if len(q.arr(1)[0])])/U; lo,hi=V.min(0),V.max(0); sh=(-(lo[0]+hi[0])/2,-(lo[2]+hi[2])/2); print('shift',np.round(sh,3),'size',(hi-lo).round(2))   # the game centres a model on its plot by its box
    json.dump([dict(x=round(x+sh[0],3),z=round(z+sh[1],3),y=0,yaw=round(w,3),clip=c,what=t) for x,z,w,c,t in SP],open(f'final/{name}.spots.json','w'),indent=1)
    K.OUT=dict(scale=1/U,k=1.,shift=sh,move=None,ids=set())
    F.export(b,G*U,name,mat,p.parts,keep,quick='quick' in sys.argv,low=.0,lights=b.lights)
import sys,json
G=-.10
KEEP=lambda q:q.group not in ('core','nail','inner','strap','tool','tile','deck','foot')
