"""smithy level 2: the square chimney has swallowed the old round forge - its bowl of embers sticks out of the arched mouth like a tongue"""
import sys,numpy as np
from blib.forge import *
from blib import mats as M
G=-.055; CX=-.36; ZC=.12; BX,BZ=.33,.22; HB=.68                                  # hearth block
X0,X1,Z0,Z1,E=-.64,.42,-.62,.08,.52                                             # house
ZR,YR,ZF,YF,ZB,YB=-.27,1.20,.175,.475,-.735,.40                                 # ridge, front and back eaves
R0,R1=-.735,.505
def prof(y):
    """hood and stack: half sizes and centre at height y"""
    t=np.clip((y-.745)/.43,0,1); k=(1-t)**1.55; u=np.clip((y-1.175)/1.0,0,1); return np.array([.155-.018*u+(BX-.155)*k,.150-.016*u+(BZ-.150)*k]),np.array([CX+.035*u+.02*np.sin(u*3),ZC-.03*(1-k)-.02*u])
def build(seed=5):
    b=SB(seed); house(b); roofs(b); hearth(b); shed(b); yard(b); return b
def house(b):
    b.stone_base(X0,X1,Z0,Z1,G,E,5,dict(S=dict(size=(.12,.18),holes=[(0,.60,G-1,E+1)]),N=dict(size=(.26,.38),holes=[(.20,.36,.24,.42)]),W=dict(size=(.22,.32)),E=dict(size=(.18,.26),holes=[(.22,.44,G-1,.36)])),quoin=.105)
    W=dict(S=Wall((X0,0,Z1),(1,0,0)),E=Wall((X1,0,Z1),(0,0,-1)),N=Wall((X1,0,Z0),(-1,0,0)),W=Wall((X0,0,Z0),(0,0,1))); D=Z1-Z0
    b.window(W['N'],.28,.33,.10,.12,shutters=True); b.door(W['E'],.33,0,.20,.36,arch=False,rec=.004)
    for z in (Z0,Z1): b.beam((X0-.06,E-.01,z),(X1+.07,E-.01,z),.075,.070,mat='beam',group='frame')
    hr=(Z1-ZR); hl=(ZR-Z0)
    for n in 'EW':
        w=W[n]; r=(Z1-ZR) if n=='E' else (ZR-Z0); top=lambda u,r=r:E+(YR-.05-E)*np.clip(np.minimum(u/r,(D-u)/(D-r)),0,1)+.004
        b.plank_wall(w,0,D,E,top,6 if n=='E' else 4,d=.012,back=False); b.strip(w,(-.02,E+.03),(D+.02,E+.03),.075,.040,.07,group='frame')
        b.strip(w,(r,E+.05),(r,YR-.05),.06,.036,.05,group='frame',mid=False)
        if n=='E':
            b.oculus(Wall(w.at(0,0,.016),w.U),r,.86,.066,'glass',proud=.03)
            for sd in (-1,1): b.strip(w,(r+sd*.20,E+.06),(r+sd*.015,E+.32),.045,.030,.04,group='frame',mid=False)
def roofs(b):
    i0=len(b.parts); a=b.slope((R0,YF,ZF),(R1,YF,ZF),(R0,YR,ZR),None,6,tw=.150,over=.0); c=b.slope((R1,YB,ZB),(R0,YB,ZB),(R1,YR,ZR),None,5,tw=.200)
    P=lambda q,*k,**o:b.patch(*q[:3],*k,**o)
    P(a,.74,.40,.20,.17,.10); P(a,1.02,.62,.15,.20,-.12); P(a,1.13,.20,.17,.13,.07); P(c,.30,.35,.22,.19,.1,rivets=False); P(c,.80,.60,.19,.16,-.1,rivets=False)
    b.ridge_beam((R0-.03,YR+.010,ZR),(R1+.03,YR+.010,ZR),w=.080,h=.062,n=7,knobs=(.105,.105),mat='beam',straps=(.60,.86))
    for x,o in ((R0+.006,-1),(R1-.006,1)):
        for z,y in ((ZF+.012,YF-.02),(ZB-.012,YB-.02)): b.barge((x,YR-.005,ZR),(x,y,z),(o,0,0),w=.070,T=.042,lift=.022)
    b.swag(i0,R0,R1,YR,YF,.095,ends=.035,kick=.035)
    x=R1-.10; b.box((x,YR+.055,ZR),(.062,.026,.10),'iron',ch=.006,group='strap'); b.flag((x,YR+.05,ZR),.27,(.62,0,-.78),size=(.215,.140),r=.0115)
def hearth(b):
    x0,x1,z0,z1=CX-BX,CX+BX,ZC-BZ,ZC+BZ; r=.205; sp=.345; n0=len(b.parts); m=BX
    b.m['hearth']=M.hearth(.20,.62); W=b.stone_base(x0,x1,z0,z1,G,HB,5,dict(S=dict(rounds=[(m,sp,r+.062)],holes=[(m-r-.062,m+r+.062,G-1,sp)],size=(.10,.15)),N=dict(size=(.3,.4)),W=dict(size=(.13,.20)),E=dict(size=(.16,.24))),quoin=.105)
    b.parts=[p for i,p in enumerate(b.parts) if not (i>=n0 and p.group=='core')]
    for i,p in enumerate(b.parts): p.id=i
    B=lambda a,c,y0,y1,e,f,mat:b.box(((a+c)/2,(y0+y1)/2,(e+f)/2),(c-a,y1-y0,f-e),mat,ch=0.,group='core',dens=.5)
    zi=z1-.021
    for s in (-1,1):
        a,c=sorted((CX+s*(r+.03),CX+s*(BX-.021))); B(a,c,G,HB,z0+.02,zi,'mortar'); a,c=sorted((CX+s*(r+.002),CX+s*(r+.03))); B(a,c,.10,sp+.02,z0+.06,zi-.004,'hearth')
    B(x0+.021,x1-.021,G,HB,z0+.02,z0+.06,'mortar'); B(CX-r-.03,CX+r+.03,.10,HB-.01,z0+.06,z0+.09,'hearth'); B(x0+.021,x1-.021,sp+r+.012,HB,z0+.06,zi,'mortar'); B(CX-r-.02,CX+r+.02,G,.20,z0+.06,z1-.02,'sooty')
    w=W['S']; n=9
    for i in range(n):                                                          # deep voussoirs, the keystone bigger
        a,c=np.pi*i/n+.014,np.pi*(i+1)/n-.014; key=i==n//2; R=r+.066*(1.35 if key else b.u(.95,1.10)); q=np.array([[m+l*np.cos(t),sp+l*np.sin(t)] for t,l in ((a,R),(c,R),(c,r),(a,r))]); b.slab(w,q,-.10,.030+(.016 if key else b.u(-.003,.006)),'cap',capch=.009,puff=.14,group='arch')
    for sd in (-1,1):
        for j in range(3): y0,y1=sp-(sp-G)*(j+1)/3,sp-(sp-G)*j/3; u0,u1=sorted((m+sd*r,m+sd*(r+.066*b.u(.92,1.12)))); b.slab(w,[[u0,y0+.003],[u1,y0+.003],[u1,y1-.003],[u0,y1-.003]],-.10,.028+b.r(.005),'cap',capch=.009,puff=.14,group='arch')
    i0=len(b.parts); b.course((CX,ZC),(BX+.045,BZ+.045),(CX,ZC),(BX+.040,BZ+.040),HB,.745,t=.14,n=(3,2),mat='cap')
    ys=[.745,.815,.89,.97,1.055,1.14]; ys+=list(np.linspace(1.14,2.155,8)[1:])
    for i,(y0,y1) in enumerate(zip(ys[:-1],ys[1:])):
        h0,c0=prof(y0); h1,c1=prof(y1); k=(3,2) if i<2 else (2,2) if i<5 else (1,1) if i%2 else (2,2); b.course(c0,h0,c1,h1,y0,y1,t=.095,n=k,turn_=i%2,mat='stone' if i<7 else 'sooty')
    for y0,y1 in ((.70,1.175),(1.175,2.11)):
        q=[]
        for y in (y0,y1): h,c=prof(y); h=h-(.022 if y>1 else .05); q.append([c+h*s for s in ([-1,-1],[1,-1],[1,1],[-1,1])])
        b.blk(q[0],q[1],y0,y1,'mortar',cc=0.,group='core',dens=.5)
    h,c=prof(2.155); b.course(c,h+.042,c,h+.046,2.155,2.235,t=.085,n=(2,2),mat='sooty'); b.course(c,h+.018,c,h+.010,2.235,2.29,t=.075,n=(1,1),turn_=1,mat='sooty')
    q=[c+(h-.03)*s for s in ([-1,-1],[1,-1],[1,1],[-1,1])]; b.blk(q,q,2.11,2.20,b.m['dark'],cc=0.,group='core')
    for y in (1.275,1.75): h,c=prof(y); q=[c+(h+.017)*s for s in ([-1,-1],[1,-1],[1,1],[-1,1])]; b.blk(q,q,y,y+.030,'iron2',cc=.004,group='hoop')
    # crooked: the whole stack leans a little
    def lean(V): t=np.clip((V[...,1]-.75)/1.35,0,1.2); o=V.copy(); o[...,0]-=.055*t*t; o[...,2]-=.02*t; return o
    # horseshoe on the hood
    ya,yb=.80,1.02; pa,pb=[(lambda h,c:np.array([c[0],y,c[1]+h[1]]))(*prof(y)) for y in (ya,yb)]; b.horseshoe(Wall(pa,(1,0,0),pb-pa),0,.130,r=.120,t=.044,T=.034,n=7,mat='iron')
    b.settle(lean,b.parts[i0:])
    # the old round forge
    c=(CX,.475); r0=.238
    for y0,y1,rr in ((G,.075,.012),(.075,.165,.004)): b.round_course(c,r0+rr,r0+rr-.004,y0,y1,n=9,t=.08,ph=b.u(0,1),open=(np.pi,1.05))
    b.round_course(c,r0+.016,r0+.012,.165,.232,n=9,t=.075,ph=.3,open=(np.pi,1.05),mat='cap')
    b.lathe((c[0],.10,c[1]),Y,[(0,r0-.03),(.10,r0-.03),(.105,.004)],12,'soot',group='core',dens=.4)
    b.bed((CX,.190,c[1]-.02),r0-.045,.075,lumps=10); b.bed((CX,.195,.22),.20,.10,lumps=1,hot=.9)
    for x,z,h,q in ((-.105,.20,.21,.050),(.0,.17,.29,.066),(.10,.21,.22,.052),(-.05,.30,.17,.044),(.055,.32,.19,.046),(-.01,.44,.115,.034),(.08,.46,.08,.027)): b.flames((CX+x,.225 if z<.35 else .235,z),h,q,lean=(b.r(.02),.02))
    b.lights+=[((CX,.42,.42),.52,(255,122,28)),((CX,.30,.62),.34,(255,122,28))]
def shed(b):
    """the timber shed of level 1 leans against the smithy now"""
    x=.755; y0,y1=.375,.63; za,zb=.075,-.66; i0=len(b.parts); a=b.slope((x+.045,y0,za),(x+.045,y0,zb),(X1-.02,y1,za),None,4,tw=.14); b.patch(*a[:3],.20,.17,.17,.15,.12); b.patch(*a[:3],.54,.24,.16,.13,-.1)
    for z,o in ((za-.006,1),(zb+.006,-1)): b.barge((X1+.02,y1-.03,z),(x+.055,y0-.014,z),(0,0,o),w=.058,T=.036,lift=.018)
    b.swag(i0,zb,za,y1,y0,.030,ends=.012,ax=2)
    for z in (.03,-.60): b.post(x,z,G,y0-.01,.062,foot=(.115,.11)); b.beam((X1-.02,.505 if z<0 else .47,z),(x+.03,y0-.028 if z<0 else .40,z),.05,.05,mat='beam',capch=.005,mid=False,group='frame')
    b.beam((x,y0-.012,.06),(x,y0-.012,-.64),.05,.05,mat='beam',capch=.005,group='frame'); b.knee((x,.24,-.0),(x,y0-.02,-.13),.032); b.plank_wall(Wall((x+.012,0,-.24),(0,0,-1)),0,.33,G,y0-.03,4,d=.0)
    # tools on the front beam
    w=Wall((X1,0,.078),(1,0,0)); b.beam(w.at(.02,.395,.0),w.at(.36,.375,.0),.040,.040,mat='beam',capch=.004,mid=False,group='frame')
    b.table((.60,0,-.40),np.pi/2,.34,.20,.17); b.box((.60,.195,-.42),(.10,.05,.10),'forged',ch=.006,group='tool')
    b.tongs(w.at(.085,.385,.032),w,.17); b.hammer(w.at(.16,.375,.034),-Y,w.U,.15,1.1); pass
def yard(b):
    top=b.bellows((-.115,.165,.330),(.350,.165,.385),W=.30,H=.24,y=.165)
    # rocking beam that works the bellows
    px,pz=.445,.300; b.post(px,pz,G,.60,.058,foot=(.105,.10)); 
    p0,p1=np.array([.235,.655,.375]),np.array([.80,.560,.170]); d=N(p1-p0); q=p0+d*((px-p0[0])/d[0]); 
    for sd in (-1,1): b.beam((px,.50,pz+sd*.036),(px,q[1]+.035,pz+sd*.036),.020,.050,up=(1,0,0),mat='beam',mid=False,capch=.004,group='post')
    b.beam(p0,p1,.044,.052,mat='board',capch=.007,group='lever'); b.shaft((px,q[1],pz-.055),(px,q[1],pz+.055),.012); t0=p0+d*.04; b.beam(t0-Y*.02,top,.012,.012,up=(1,0,0),mat='iron',ch=0.,mid=False,group='lever'); b.strap(t0,d,.044,.052,.022); e=p1-d*.03; b.beam(e,e-Y*.20,.012,.012,up=(1,0,0),mat='rope',ch=0.,mid=False,group='lever'); b.beam(e-Y*.20-H_(0,0,.045),e-Y*.20+H_(0,0,.045),.020,.020,mat='honey',capch=.003,mid=False,group='lever')
    b.anvil((.030,0,.690),-.30,.27,(.085,.135),hot=True); b.anvil((.285,0,.670),2.75,.215,(.070,.12),hot=False,hammer=True)
    # quenching barrel
    c=np.array([-.685,0,.475]); b.barrel(c,.078,.19); b.parts.pop(); b.lathe(c+Y*.165,Y,[(0,.066),(.003,.03),(.004,.002)],8,'water',group='water'); b.beam(c+H_(.02,.12,.0),c+H_(.075,.27,.05),.012,.012,mat='iron',ch=0.,mid=False,group='tool')
    rack(b); bunker(b)
def rack(b):
    c=np.array([.630,0,.600]); R=rotY(.42); w=.155; h=.345; P=lambda x,y,z:c+R[0]*x+Y*y+R[2]*z; n=R[2]
    for sd in (-1,1): b.beam(P(sd*w,G,.045),P(sd*w,h+.012,-.022),.034,.034,up=R[0],mat='beam',capch=.006,mid=False,group='rack'); b.beam(P(sd*w,G,-.085),P(sd*w,h-.03,-.022),.026,.026,up=R[0],mat='beam',mid=False,ch=0.,group='rack')
    b.beam(P(-w-.03,h-.028,.002),P(w+.03,h-.028,.002),.034,.040,mat='board',capch=.006,mid=False,group='rack'); b.beam(P(-w,.10,.040),P(w,.10,.040),.03,.03,mat='board',mid=False,ch=0.,group='rack')
    dn=N(P(0,0,.045)-P(0,h,-.022)); f=N(np.cross(R[0],-dn)); f=f if f@n>0 else -f
    for i,x in enumerate((-.115,-.045,.025)): b.sword(P(x,h+.004,.030),dn,f,.285,.032)
    b.horseshoe(Wall(P(.105,h-.115,.012),R[0],-dn),0,0,.046,.017,.012,n=6)
    b.round_shield(P(.085,.088,.085),N(n+Y*.45),.088); b.round_shield(P(-.105,.078,.105),N(n+Y*.55-R[0]*.1),.076,'brass')
def bunker(b):
    x0,x1,z0,z1=.520,.785,.125,.365; t=.05; h=.135
    for y0,y1,k in ((G,.045,0),(.045,h-.0,1)): b.course(((x0+x1)/2,(z0+z1)/2),((x1-x0)/2,(z1-z0)/2),((x0+x1)/2,(z0+z1)/2),((x1-x0)/2,(z1-z0)/2),y0,y1,t=t,n=(2,2),turn_=k,jit=.003)
    b.coal_heap(((x0+x1)/2,.075,(z0+z1)/2),(x1-x0)/2-.035,(z1-z0)/2-.035,.105,lumps=8,r=.033,n=8); b.shovel((.70,.13,.20),(.83,.40,.25),.06)
def proxies():
    p=SB(3); bx=lambda x0,x1,y0,y1,z0,z1:p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),'stone',ch=0); i=.010
    bx(X0-i,X1+i,G,E,Z0-i,Z1+i)
    for a,c,y0,y1,z in ((CX-BX-i,CX-.205,G,HB,0),(CX+.205,CX+BX+i,G,HB,0),(CX-.205,CX+.205,.54,HB,0)): bx(a,c,y0,y1,ZC-BZ,ZC+BZ+i)
    ys=[.745,.84,.98,1.175,2.155]; lean=lambda y:np.array([-.055,-.02])*np.array([np.clip((y-.75)/1.35,0,1.2)**2,np.clip((y-.75)/1.35,0,1.2)])
    sq=lambda y,g=.004:[prof(y)[1]+lean(y)+(prof(y)[0]+g)*s for s in ([-1,-1],[1,-1],[1,1],[-1,1])]
    for y0,y1 in zip(ys[:-1],ys[1:]): p.blk(sq(y0),sq(y1),y0,y1,'stone',cc=0.)
    p.blk(sq(HB,.045),sq(HB,.045),HB,.745,'stone',cc=0.); p.blk(sq(2.155,.045),sq(2.155,.045),2.155,2.26,'stone',cc=0.)
    p.lathe((CX,G,.475),Y,[(0,.255),(.287,.252),(.287,.18)],10,'stone'); bx(.520,.785,G,.13,.125,.365)
    return p
if __name__=='__main__':
    from blib import far
    b=build(); p=proxies(); far.export(b,G,'smithy2','smithy2',p.parts,lambda q:q.group not in ('stone','blk','core','arch','nail','lump','tool','ocu','band','hoop'),quick='quick' in sys.argv,low=.0,lights=b.lights)
