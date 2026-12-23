"""Parts for the tower and castle series: painted cones, round drums with battlements, corbels, parapets, cannons, galleries,
arrow slits, palisade, gold tips. KB = LB (alchemist) + everything below it. Models are built in handy units (y = 0 is the ground)
and brought to the size of the old files when they are written (see far.export, norm=True)."""
import numpy as np
from .lab import *
from . import mats as M
def cone_tiles(tones=((190,84,45),(178,73,39),(200,95,53),(166,65,35),(184,79,43)),light=(228,136,84),dark=(152,62,34)):
    """one ring of a tiled cone (made by KB.cone): tiles and joints painted around the axis; info nb = tiles in the ring, H = slope length, lip = length of the underside"""
    T=A_(*tones)
    def cell(c,L):
        nb=c.info['nb']; th=np.arctan2(L[:,2],L[:,1])/2/np.pi+.5; h=lambda i,k:np.modf(np.abs(np.sin((np.mod(i,nb)+1)*12.9898+c.seed*.7131+k*37.7))*43758.5453)[0]
        u=th*nb+c.seed%1000/77.; i=np.floor(u).astype(int); b=lambda i:i+(h(i,0)-.5)*.34; i=np.where(u<b(i),i-1,i); i=np.where(u>b(i+1),i+1,i); r=np.hypot(L[:,1],L[:,2]); return np.minimum(u-b(i),b(i+1)-u)*2*np.pi*r/nb,h(i,1),h(i,2)
    def col(c):
        e,a,b=cell(c,c.L); q=c.P; v=np.clip((c.L[:,0]-c.info['lip'])/c.info['H'],0,1); o=T[(a*len(T)).astype(int)%len(T)]*(1+.22*(b-.5))[:,None]; o=M.mix(o,A_(*dark),M.ss(.5,.85,M.fbm(q,(9,9,9),c.seed+2))*.42); o=M.mix(o,A_(*light),M.ss(.55,.9,M.vn(q,(14,14,14),c.seed+1))*.22)
        o=M.mix(o,A_(*light),np.exp(-((v-.03)/.07)**2)*.55+(1-v)**2*.18); o=M.mix(o,A_(*dark),M.ss(.7,1.,v)*.42); o=M.mix(o,A_(*light),np.exp(-((e-.0145)/.006)**2)*.32*(1-v)); return M.mix(o,A_(92,32,18),M.ss(.0085,.0030,e)*.85)
    def rel(c,L): e,a,b=cell(c,L); return .012*M.ss(.002,.012,e)+.003*(M.fbm(L,(20,20,20),c.seed)-.5)+.006*(a-.5)
    return M.Mat(col,rel,None,0.,.01,(.80,.62,.50),.42)
A_=lambda *c:np.array(c,float)
FOUR=[(H_(0,0,1),H_(1,0,0)),(H_(1,0,0),H_(0,0,-1)),(H_(0,0,-1),H_(-1,0,0)),(H_(-1,0,0),H_(0,0,1))]     # outwards, along (left to right seen from outside): S E N W
FLAG=M.Mat(lambda c:A_(212,0,212)*(.90+.22*M.vn(c.P,(16,7,16),c.seed)-.12*M.ss(.55,.8,M.vn(c.L,(18,4,4),c.seed+2)))[:,None],None,None,0.,.01,(.72,0,.72),.45)
class KB(LB):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood
        stone=M.stone(((141,126,113),(127,113,101),(154,137,121),(135,121,109)),(212,195,174),(76,63,55)); stone.st=.80; stone.w=.012; stone.wear=.72
        s.m.update(stone=stone,cone=cone_tiles(),team=FLAG,gold=M.copper((232,170,40),(166,100,18),(255,226,120),green=0.),bronze=M.copper((112,88,46),(44,32,18),(250,224,150),(84,116,96),green=.45),gun=M.iron((62,60,66),(142,140,148)),
            tile=M.worn(M.tile(((168,66,37),(154,56,32),(180,77,45),(139,49,30),(162,61,35)),(212,116,72),(112,36,21)),(214,130,88),.35,(5,5,5),.58),slit=M.flat((38,28,24)),curb=M.rubble(.075,.12))
        s.m['bronze'].cav=A_(.50,.44,.32); s.m['bronze'].st=1.05; s.m['tile'].st=.5; s.m['tile'].w=.013; s.m['tile'].wear=.95; s.m['tile'].cav=A_(.68,.44,.35)
    def rows(s,h,rows,nb,light=1.):
        """painted courses for drums and collars: rows per ring, nb blocks around"""
        k=f'cr{rows}_{nb}'; s.m.setdefault(k,M.courses(((141,126,113),(127,113,101),(154,137,121),(135,121,109)),(212,195,174),(76,63,55),(78,65,56),nb=nb,sub=rows,j=.22,jw=.0048)); return k
    # ---- round towers
    def drum(s,c,prof,rows,nb=9,n=10,mat=None,**k):
        q=1/np.cos(np.pi/n); return s.lathe(c,Y,[(h,r*q) for h,r in prof],n,mat or s.rows(0,rows,nb),ph=np.pi/2+np.pi/n,**{'group':'drum',**k})
    def ring(s,c,r,h,n=10,nb=9,b=.010,depth=.05,rows=1,**k):
        """projecting ring of stones with soft edges"""
        q=1/np.cos(np.pi/n); return s.lathe(c,Y,[(0,(r-depth)*q),(b*.4,r*q),(h-b*.4,r*q),(h,(r-depth)*q)],n,s.rows(0,rows,nb),ph=np.pi/2+np.pi/n,group='ring',info=dict(h0=depth-b,H=1.414*b*2+h-2*b),**k)
    def crown(s,c,r,h=.07,T=.05,mh=.055,m=None,n=10,nb=9,out=.045,mw=None,flare=.06):
        """parapet of a round tower: flare on painted corbels, ring wall with inside face, merlons. c on top of the shaft (radius r); returns the outer radius"""
        c=np.asarray(c,float); R=r+out; q=1/np.cos(np.pi/n); hl=R*np.tan(np.pi/n); m=m or n; ph=np.pi/2+np.pi/n
        s.lathe(c-Y*flare,Y,[(0,r*q),(flare,(R-.006)*q)],n,s.rows(0,1,nb*2),ph=ph,group='ring')
        s.lathe(c,Y,[(0,(R-.004)*q),(h-.004,R*q),(h,(R-T)*q),(h-.05,(R-T)*q)],n,s.rows(0,1,nb+3),ph=ph,group='ring',info=dict(h0=0,H=h+.01))
        w=mw or 2*hl*.62*n/m
        for i in range(m):
            a=2*np.pi*(i+.5 if m!=n else i)/m; o=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a))
            with s.share('merl',i%3,round(w,3)): s.box(c+o*(R-T/2)+Y*(h+mh/2-.003),(w,mh*s.u(.9,1.1),T*.94),'stone',R=np.array([u,Y,o]),ch=0.,capch=(0.,.010),puff=.24,jit=.004,group='merlon',tm=True)
        return R
    def cone(s,c,r,H,rows=5,n=10,nb=9,over=.05,lip=.016,tip=.10,flare=.0,gold=True,ph=None):
        """tiled cone: one ring per row, each a little wider than the foot of the next; c = middle on eaves height, r = radius of the wall, returns the height of the tip"""
        c=np.asarray(c,float); R=r+over; y0=-H*over/r*.5; ph=np.pi/2+np.pi/n if ph is None else ph; ys=np.linspace(0,1,rows+1)
        for i in range(rows):
            a,b=ys[i],ys[i+1]; f=lambda t:R*(1-t)*(1+flare*(1-t)**3)+.004; ya,yb=y0+(H-y0)*a,y0+(H-y0)*b; r0=f(a)*(1.035 if i else 1.)+.007; r1=max(f(b),.004); hs=ya-.004; L=np.hypot(r0-r1,yb-hs); k=max(3,round(nb*(r0/R)**.8)); jt=1+(s.rng.random((n,1))-.5)*.045; o=s.rng.random((n,1))-.5
            u=1/np.cos(np.pi/n); rn=[(0,ngon(n,max(r0-lip,.002)*u,ph)),(lip,ngon(n,r0*u,ph)*jt),(lip+.0001,ngon(n,r0*u,ph)*jt),(lip+.0002+L,ngon(n,r1*u,ph))]; h=[0,.0,.0,yb-hs+.004]
            p=s.add(loft(s.mat('cone'),c+Y*hs,frame(Y),rn,0.,round=True,cap=(i==0,False),warp=lambda V,h=h,x=[q[0] for q in rn],hs=hs:V+Y*(np.interp((V-c)@Y-hs,x,h)-((V-c)@Y-hs))[...,None],group='cone')); p.info.update(nb=k,H=L,lip=lip)
        if gold: s.finial(c+Y*(H-tip*.18),tip); return c[1]+H-tip*.18+tip
        return c[1]+H
    def finial(s,c,h=.1,mat='gold'):
        """small golden ball and spike"""
        r=h*.21; return s.lathe(c,Y,[(0,r*1.25),(h*.14,r*.62),(h*.26,r*1.05),(h*.42,r*1.05),(h*.56,r*.40),(h,.002)],5,mat,group='finial',dens=1.2,thin=(1,3,4))
    def slit(s,w,u,v,a=.035,h=.15,lit=False,t=.026,proud=.012):
        """narrow pointed window in a stone frame"""
        f=lambda k,z:np.array([[u-a/2-k,v-h/2-k],[u+a/2+k,v-h/2-k],[u+a/2+k,v+h/2-a*.4+k*.4],[u,v+h/2+k*1.15+a*.3],[u-a/2-k,v+h/2-a*.4+k*.4]]); s.slab(w,f(t,0),-.02,proud,'stone',puff=.12,group='slit'); s.slab(w,f(0,0),0,proud+.0015,'glass' if lit else 'slit',group='slit')
    def back(s,w,u0,u1,v0,v1,d=-.003,arched=False): """stone sheet behind an opening: closes the gaps between coursed stones and an arch"""; r=(u1-u0)/2; k=np.linspace(0,np.pi,7); s.slab(w,np.r_[[[u0,v0],[u1,v0]],np.stack([(u0+u1)/2+r*np.cos(k),v1-r+r*np.sin(k)],1)] if arched else [[u0,v0],[u1,v0],[u1,v1],[u0,v1]],d-.02,d,'stone',group='stone',dens=.6)
    # ---- square crowns
    def corbel(s,w,u,v,wd=.07,d=.10,h=.16,mat='stone',**k):
        """bracket stone under a projecting parapet: v = its top"""
        return s.add(loft(s.mat(mat),w.at(u-wd/2,v-h),np.array([w.U,w.V,w.N]),[(0,np.array([[0,-.012],[h,-.012],[h,d],[h*.52,d],[0,d*.30]])),(wd,np.array([[0,-.012],[h,-.012],[h,d],[h*.52,d],[0,d*.30]]))],.008,capch=(.006,.006),puff=.12,**{'group':'corbel',**k}))
    def parapet(s,w,u0,u1,v,h=.12,T=.08,merl=(),mh=.12,seg=.24,mat='stone',proud=0.,share=None):
        """stone parapet on wall plane w (its outer face lies 'proud' in front of the plane): a course of blocks with merlons [(u,width),…] on top"""
        n=max(1,round((u1-u0)/seg)); ws=np.array([s.u(.85,1.15) for _ in range(n)]); ws*=(u1-u0)/ws.sum(); x=u0; R=np.array([w.U,w.V,w.N])
        for d in ws: s.box(w.at(x+d/2,v+h/2,proud-T/2),(d-.004,h,T),mat,R=R,ch=.012,capch=(.006,.012),puff=.14,jit=.002,group='batt'); x+=d
        for u,a in merl: y=mh*s.u(.94,1.08); s.box(w.at(u+s.r(.003),v+h+y/2-.004,proud-T/2),(a,y,T*.94),mat,R=R,ch=.015,capch=(0.,.015),puff=.18,jit=.003,group='merlon')
    def course(s,a,b,y,h,T,n=3,c=(0,0),skip=(),**k):
        """ring of long blocks round a square or rectangle: half sizes a (x), b (z) to the outer face"""
        for i,(o,u) in enumerate(FOUR):
            if i in skip: continue
            d,l=(b,a) if i%2==0 else (a,b); l=l if i%2==0 else l-T+.002; ws=np.array([s.u(.8,1.2) for _ in range(n)]); ws*=2*l/ws.sum(); x=-l
            for q in ws: s.box(H_(c[0],y+h/2,c[1])+o*(d-T/2)+u*(x+q/2),(q-.004,h,T),'stone',R=np.array([u,Y,o]),ch=.012,puff=.14,jit=.002,**{'group':'ring',**k}); x+=q
    # ---- guns
    def cannon(s,c,d,L=.40,r=.05,mat='bronze',carriage=True,n=10,foot=.12):
        """muzzle-loader with its breech at c (axis height) pointing along d, on a truck carriage standing 'foot' below the axis"""
        c=np.asarray(c,float); d=N(d); sd=N(np.cross(Y,d)); g=dict(group='gun')
        P=[(0,.10*r),(.18*r,.42*r),(.55*r,.42*r),(.70*r,.26*r),(.95*r,1.0*r),(1.2*r,1.22*r),(1.6*r,1.22*r),(1.8*r,1.04*r),(.52*L,.94*r),(.53*L,1.08*r),(.58*L,1.08*r),(.59*L,.86*r),(.86*L,.76*r),(.91*L,1.06*r),(L-.006,1.10*r),(L,1.0*r),(L,.62*r),(L-.05,.58*r)]
        s.lathe(c,d,P,n,mat,dens=1.15,thin=(1,2,3,6,7,9,11,12,14,17),**g); s.lathe(c+d*(L-.035),d,[(0,.61*r),(.001,.002)],n,'slit',group='gun',lod2=False)
        if not carriage: return
        with s.opts(group='carr'):
            for e in (-1,1):
                o=sd*e*r*1.28; W_=Wall(c+o*1.+sd*e*.012,-d if e>0 else d); q=np.array([[-.02,-foot*.62],[L*.56,-foot*.62],[L*.56,-r*.1],[L*.36,-r*.1],[L*.30,-r*.62],[-.02,-r*.9]]); q=q*[-1,1] if e>0 else q; W_=Wall(c+o,sd,Y) if 0 else W_
                s.slab(W_,q[:4] if 0 else convex(q),-.026,.0,'board',capch=.005)
                for x in (.05,L*.44): s.lathe(c+o+sd*e*.008+d*x-Y*(foot-.040),sd*e,[(0,.040),(.024,.040),(.026,.012)],8,'beam',cap=(False,True),round=False,lod2=False)
            s.beam(c-d*.0-Y*foot*.66,c+d*L*.56-Y*foot*.66,r*2.4,.020,mat='board',ch=0.,mid=False)
            for e in (-1,1): s.lathe(c+d*L*.44+sd*e*(r*.9),sd*e,[(0,r*.34),(r*.75,r*.34)],6,mat,cap=(False,True),lod2=False)
    def balls(s,c,r=.034,n=6,base=3,mat='gun'):
        """pyramid of cannonballs"""
        c=np.asarray(c,float); P=[H_(np.cos(a),0,np.sin(a))*r*1.17 for a in np.arange(3)*2*np.pi/3+.4]
        for i,p in enumerate([p+Y*r for p in P]+[Y*r*2.62]):
            with s.share('ball',round(r,3)): s.lathe(c+p-Y*r,Y,[(0,.004),(r*.3,r*.72),(r,r),(r*1.7,r*.72),(2*r,.002)],n,mat,group='ball')
    def bands(s,a,b,y,h=.05,T=.02,rivets=4,c=(0,0),mat='iron'):
        """iron band round a square shaft (half sizes a, b)"""
        for i,(o,u) in enumerate(FOUR):
            d,l=(b,a) if i%2==0 else (a,b); m=H_(c[0],y,c[1])+o*(d+T/2-.012); s.beam(m-u*(l+T-.012),m+u*(l+T-.012),T+.024,h,mat=mat,ch=.006,mid=False,wob=.2,group='iband')
            for j in range(rivets): s.lathe(m+u*l*(2*(j+.5)/rivets-1)+o*(T/2+.010),o,[(0,.013),(.008,.007)],5,'iron2',cap=(False,True),group='nail',lod2=False,lod1=False)
def convex(q):
    """convex hull, counter-clockwise"""
    from scipy.spatial import ConvexHull
    q=np.asarray(q,float); return q[ConvexHull(q).vertices]

def _chim(s,c,size,H,rows,mat='stone'):
    """square hollow stack without bevels, wider crown"""
    c=np.asarray(c,float); h=H/rows; s.box(c+Y*(H/2-.02),(size*.62,H-.04,size*.62),'dark',ch=0.,group='chim')
    for r in range(rows):
        top=r==rows-1; a=size*(1.20 if top else 1.); t=a*.33; fl=r%2
        for i in range(4): g=i*np.pi/2; e=H_(np.cos(g),0,np.sin(g)); f=H_(-np.sin(g),0,np.cos(g)); L=a-t; s.box(c+Y*(h*(r+.5))+e*(a/2-t/2)+f*(t/2)*(1 if fl else -1),(t*s.u(.95,1.04),h-.004,L-.004),mat,R=np.array([e,Y,np.cross(e,Y)]),ch=0.,capch=(0.,.009 if top else 0.),puff=.16,jit=.003,group='chim')
def rooted(b,depth,eps=.021):
    """everything that stands on the ground reaches 'depth' below it, nothing else lies lower"""
    def f(V): y=np.maximum(V[...,1],0); return np.stack([V[...,0],np.where(y<eps,-depth,y),V[...,2]],-1)
    b.settle(f); return b
