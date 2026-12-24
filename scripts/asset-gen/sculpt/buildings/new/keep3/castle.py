"""castle level 1 (keep): stout stone keep with timber gallery and battlements, two round towers with tiled cones, timbered hall, open yard behind a palisade"""
import sys
from blib.burg import *
HT=2.60; C=H_(-.08,0,-.10); A=.36; P=.985
def build(seed=4): b=CB(seed); keep(b); hall(b); fence(b); return rooted(b,DEPTH)
def keep(b):
    a=A; g=1.44; t=1.80; b.course(a+.045,a+.045,0,.13,.12,4,c=(C[0],C[2])); W=b.shaft(C,a,.10,g+.02,9,wins=(1.12,),slits=((-.19,.86),(.19,.86)))
    w=W[1]; dr=.085; ds=.24; b.back(w,a-.125,a+.125,.0,ds+.125,.040,arched=True); b.arch(w,a,ds,dr,.0,t=.046,n=7,jambs=2,proud=.066); b.door(w,a,0,2*dr,ds+dr,planks=5,rec=.040)
    b.box(C+H_(a+.12,.024,0),(.12,.048,.30),'stone',ch=0.,capch=(0.,.009),jit=.003,group='foot')
    b.course(a+.022,a+.022,.70,.045,.06,3,c=(C[0],C[2])); b.gallery(C,a,.445,g,.215); b.shaft(C,a+.004,g+.10,t,2,key='top',quoin=.12); b.crenels(C,a+.022,t,.085,.105)
    b.box(C+Y*(t+.065),(.15,.13,.15),'stone',ch=.012,puff=.14,group='ped'); b.beam(C+Y*(t+.12),C+Y*(t+.150),.10,.10,up=(0,0,1),mat='iron',ch=.01,capch=.01,mid=False,taper=.8,group='strap'); b.flag(C+Y*(t+.14),HT-t-.14-.030,(.80,0,-.60),size=(.36,.23),r=.0175)
    x,y,z=b.smoke(HT); b.stack(x,z,t+.01,y,.125,4)
    for x,z in ((-1,1),(1,-1)): b.round_tower(C+H_(x*(a+.03),0,z*(a+.03)),.165,1.02,.42,foot=.040,slits=((0,.84),(3,.84),(8,.84)),key='kt',gold=False,crown=False,over=.055,band=.66)
def hall(b): b.hall((C[0]+.13,0,.475),.36,.215,0,.50,tan=1.02,wins=(-.20,.06),posts=(-.07,.20),sides='SEW')
def fence(b):
    q=P; gz=.18; gw=.17
    for a,c in (((-q,0,q),(q,0,q)),((q,0,q),(q,0,gz+gw+.03)),((q,0,gz-gw-.03),(q,0,-q)),((q,0,-q),(-q,0,-q)),((-q,0,-q),(-q,0,q))): b.palisade(a,c)
    for x in (-q,q):
        for z in (-q,q): b.box((x,.055,z),(.15,.11,.15),'stone',ch=0.,capch=(0,.012),puff=.14,jit=.004,group='foot'); b.beam((x,.08,z),(x,.47,z),.095,.095,up=(1,0,0),mat='beam',mid=False,ch=0.,group='post'); b.beam((x,.47,z),(x,.50,z),.125,.125,up=(1,0,0),mat='honey',mid=False,capch=.012,ch=.014,taper=.8,group='post')
    # gate: posts with a small tiled roof, open leaves
    H=.62
    for s in (-1,1):
        p=H_(q,0,gz+s*gw)
        for x in (-.165,-.02): b.beam(p+H_(x,0,0),p+H_(x,H,0),.062,.062,up=(1,0,0),mat='beam',mid=False,group='post')
        b.beam(p+H_(-.20,H*.62,0),p+H_(.01,H*.62,0),.044,.05,mat='board',mid=False,ch=0.,group='post')
        w=Wall(p+H_(-.19,0,-s*.02),(-1,0,-s*.25))
        for k in range(4): b.slab(w,[[.042*k+.002,.03],[.042*k+.040,.03],[.042*k+.040,.36+b.u(-.012,.012)],[.042*k+.002,.36+b.u(-.012,.012)]],-.012,.012,'board',grain='v',group='leafs'); 
        W2=Wall(w.at(.17,0,0),-w.U); b.slab(W2,[[0,.03],[.168,.03],[.168,.355],[0,.355]],0,.0125,'board',grain='v',group='leafs')
        for v in (.10,.28): b.strip(w,(.0,v),(.165,v),.026,.020,.040,'iron',ch=0.,mid=False,group='leafs')
    for x in (-.165,-.02): b.beam((q+x,H-.02,gz-gw-.10),(q+x,H-.02,gz+gw+.10),.052,.056,mat='board',mid=False,capch=.006,group='post')
    T=.85; w2=.135; L=gw+.115; co=1/np.hypot(1,T); si=T*co; tl=w2/co
    for S,V,sx in ((H_(0,0,-1),H_(-co,si,0),1),(H_(0,0,1),H_(co,si,0),-1)): O=H_(q-.10+sx*w2,H-.015,gz); b.tiles(O,S,V,t1=tl-.006,rows=2,tw=.16,s0=-L,s1=L,over=.02,th=.020,wild=1.6); b.deck(O,S,V,[[-L+.008,-.012],[L-.008,-.012],[L-.008,tl],[-L+.008,tl]])
    y=H-.015+w2*T+.014; b.m['ridgewood']=b.m['ridge']; b.ridge_beam((q-.10,y,gz-L-.014),(q-.10,y,gz+L+.014),w=.060,h=.050,n=2,knobs=(.078,.078))
    # yard: everything stands on the grass
    g=lambda x,z:H_(x,0,z)

    b.crate(g(.62,-.55),(.115,.09,.105),yaw=.2); b.bale(g(.42,.80),.15,(.16,.085,.10)); b.log_pile(g(-.74,-.20),np.pi/2,L=.34,r=.045,rows=(3,2),n=6,stakes=False,mid=False)
    b.weapon_rack(g(.62,.52),yaw=.5,L=.28,H=.13,spears=2,shields=2)
def proxies(b,p,l):
    i=.008; c=C; q=A+i; bx=lambda x0,x1,y0,y1,z0,z1,m='stone':p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),m,ch=0)
    bx(c[0]-q,c[0]+q,0,1.80,c[2]-q,c[2]+q); b.far_towers(p,10 if l==1 else 8,l==2); b.far_pal(p,.082 if l==1 else .16)
    if l==2:
        b.far_halls(p); T=.85; w2=.135; L=.17+.115; co=1/np.hypot(1,T); y=.62-.015
        for sx in (-1,1): p.slab(Wall(H_(P-.10+sx*w2,y,.18),H_(0,0,-sx),H_(-sx*co,T*co,0)),[[-L,-.02],[L,-.02],[L,w2/co],[-L,w2/co]],0,.026,'tile')
        p.box((P-.10,y+w2*T+.016,.18),(.060,.052,2*L+.03),'board',ch=0)
if __name__=='__main__': b=build(); make('castle','burgw',b,proxies,lambda T,n:T[...,1].min()>.9,quick='quick' in sys.argv)
