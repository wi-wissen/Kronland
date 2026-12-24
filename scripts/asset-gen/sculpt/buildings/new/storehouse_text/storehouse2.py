"""storehouse level 2: the barn stands taller, carries a lantern turret and has spread out into a market of four striped stalls"""
import sys,numpy as np
from storehouse import *
import storehouse as L1
G=-.1*S
XC,HW,YE,YR,Z0,Z1,KEEL=-.27,.98,1.42,2.52,-1.26,-.10,.50
PX=.84; PZ=(-.24,-1.14); FL=1.46
SPOTS=[dict(x=-.24,z=.24,yaw=0.,clip='idle',what='sells cheese behind the counter in the mouth of the hall'),dict(x=.87,z=-.68,yaw=np.pi/2,clip='idle',what='sells cloth on the east side'),dict(x=-1.02,z=.72,yaw=0.,clip='idle',what='sells cabbages and apples at the front left stall')]
def build(seed=9):
    b=TB(seed); b.hull(XC,HW,YE,YR,Z0,Z1,bulge=.27,rows=7,tw=.42,sag=.05,ends=.05,keel=KEEL); L1.timbers(b,XC,PX,PZ,YE,Z0,Z1)
    for sd in (-1,1): b.T((XC+sd*PX,YE-.46,PZ[0]),(XC+sd*(PX-.34),YE+.02,PZ[0]),.13,mat='beam',up=(0,0,1),ch=.005,group='brace')
    b.T((XC-PX-.12,FL,PZ[0]),(XC+PX+.12,FL,PZ[0]),.18,.19,mat='beam',ch=.008,group='frame')
    # loft
    b.Bx((XC,FL+.06,(PZ[0]+PZ[-1])/2),(2*PX,.06,PZ[0]-PZ[-1]),'crate2',group='loft')
    f=FL+.09; b.crateT((XC-.52,f,-.36),.36,.1,'crate',h=.30); b.crateT((XC-.13,f,-.40),.36,-.08,'crate',open=True,h=.20,fill='apple'); b.sackT((XC+.24,f,-.32),.16,.34); b.barrelT((XC+.56,f,-.44),.36,.15); b.crateT((XC-.05,f,-.86),.42,0,'crate2',h=.42)
    for i,m in enumerate(('rollr','rollo')): b.roll((XC-.60+i*.15,f+.37,-.55),(XC-.60+i*.15,f+.37,-.16),.072,m)
    # walls
    w=b.gable(XC,PZ[-1]-.05,-1,-.08,-PX-.05,PX+.05,8); b.strip(w,(-.02*S,FL*S),((2*PX+.14)*S,FL*S),.17*S,.055,.07,group='frame')
    door(b,w,(PX+.05)*S)
    wl=Wall(v3((XC-PX-.03,0,PZ[-1])),(0,0,1)); b.plank_wall(wl,0,.9*S,-.08*S,(YE-.06)*S,6,d=.0); b.stones(wl,.10*S,.80*S,-.1*S,.42*S,2,size=(.16,.22),proud=(.028,.040),depth=.0)
    b.window(wl,.46*S,.88*S,.34*S,.34*S,shutters=False)
    wr=Wall(v3((XC+PX+.02,0,PZ[0])),(0,0,-1)); b.plank_wall(wr,0,.9*S,-.08*S,(YE-.06)*S,6,d=.0)
    turret(b); stalls(b)
    L1.crane(b,Z1+KEEL-.18,2.08,L1.sling(b,.30,.24),XC); b.knob(v3((XC,b.keely(Z1+KEEL-.02),Z1+KEEL-.02)),(0,0,1),.25*S,.15*S,mat='honey')
    return b
def door(b,w,u):
    a=.5*S; h=1.28*S
    for i in range(6): b.strip(w,(u+(i-2.5)*2*a/6,-.05*S),(u+(i-2.5)*2*a/6,h),2*a/6-.004,.018,.03,mat='crate2',mid=False,ch=.004,group='win')
    for sd in (-1,1):
        b.strip(w,(u+sd*(a+.05*S),-.1*S),(u+sd*(a+.05*S),h+.02),.13*S,.036,.06,mid=False,group='win')
        for y in (.3,.95): b.strip(w,(u+sd*.04*S,y*S),(u+sd*(a-.02*S),y*S),.06*S,.028,.02,mat='iron',mid=False,ch=0.,group='win')
    b.strip(w,(u-a-.14*S,h+.04),(u+a+.14*S,h+.04),.15*S,.045,.07,mid=False,group='win')
def turret(b):
    z=-.74; y=b.keely(z)-.02; r=.20; c=np.array([XC,0,z])
    b.box(v3((XC,y+.02,z)),(.60*S,.20*S,.60*S),'under',ch=.010,group='turret')
    for sx in (-1,1):
        for sz in (-1,1): b.T((XC+sx*r,y+.08,z+sz*r),(XC+sx*r,y+.68,z+sz*r),.10,mat='beam',up=(1,0,0),ch=.004,group='turret')
    b.box(v3((XC,y+.14,z)),(.56*S,.07*S,.56*S),'beam',ch=.006,group='turret'); b.box(v3((XC,y+.68,z)),(.56*S,.08*S,.56*S),'beam',ch=.006,group='turret')
    for g in range(4):
        n=np.array([np.sin(g*np.pi/2),0,np.cos(g*np.pi/2)]).round(); u=np.array([n[2],0,-n[0]]); w=Wall(v3(c+n*(r-.01)-u*.2+Y*0),u); w.O[1]=0; q=[[.05*S,(y+.17)*S],[.35*S,(y+.17)*S],[.35*S,(y+.65)*S],[.05*S,(y+.65)*S]]; b.slab(w,q,-.02,.0,'lamp',group='lamp',dens=1.3); b.strip(w,(.2*S,(y+.17)*S),(.2*S,(y+.65)*S),.03*S,.008,.012,mid=False,ch=0.,group='lampf'); b.strip(w,(.05*S,(y+.42)*S),(.35*S,(y+.42)*S),.03*S,.007,.012,mid=False,ch=0.,group='lampf')
    b.tower_roof(v3((XC,y+.73,z)),.27*S,.36*S,4,over=.05*S,rows=3,tw=.20*S,finial=.07*S*1.3,hip=.040,th=.018,wild=1.4); t=y+1.09
    b.lights.append((v3((XC,y+.32,z)),.30*S,(255,190,80))); b.flag(v3((XC,t-.02,z)),.42*S,(.62,0,-.78),size=(.38*S,.24*S),r=.0105); b.turret_y=y+.68
def stalls(b):
    # 1 in the mouth of the hall: cheese and bread-coloured pots
    x0,x1=-.86,.24; b.awning2((x0,1.42,-.12),(x1,1.42,-.12),(x0,1.16,.32),(x1,1.16,.32),7); [b.pole(x,.30,1.07) for x in (x0+.03,x1-.03)]
    c=b.counter((-.24,0,.64),.98,.36); 
    for x,z,y,r in ((-.34,-.04,0,.16),(-.30,-.04,.115,.15),(.02,.02,0,.16)): b.cheeseT(c(x,z,y),r,.115,mat='cheese' if y==0 else 'rind')
    b.potT(c(.27,-.06),.30,'pot'); b.potT(c(.41,.06),.22,'pot2')
    # 2 lean-to on the east side: cloth
    z0,z1=-.12,-1.22; b.awning2((XC+PX+.06,1.42,z0),(XC+PX+.06,1.42,z1),(1.01,1.24,z0),(1.01,1.24,z1),7); [b.pole(.99,z,1.15) for z in (z0-.03,z1+.03)]
    c=b.counter((1.21,0,-.67),1.04,.32,np.pi/2); 
    for i,m in enumerate(('rollr','rollc','rollg','rollo','rollr')): x=-.40+i*.165; b.roll(c(x,-.15,.075),c(x,.17,.075),.075,m)
    b.roll(c(-.32,-.13,.21),c(-.32,.15,.21),.075,'rollg'); b.roll(c(-.15,-.14,.21),c(-.15,.16,.21),.075,'rollo')
    # 3 front left: greens
    x0,x1=-1.38,-.62; b.awning2((x0,1.36,.34),(x1,1.36,.34),(x0,1.12,.78),(x1,1.12,.78),5); [b.pole(x,z,y) for x in (x0+.05,x1-.05) for z,y in ((.37,1.25),(.76,1.03))]
    c=b.counter((-1.0,0,1.16),.76,.38); b.crateT(c(-.18,.0),.36,0,'crate',h=.14,open=True,fill='greens'); b.crateT(c(.19,.0),.34,0,'crate',h=.14,open=True,fill='apple')
    # 4 front right
    x0,x1=.52,1.36; b.awning2((x0,1.36,.62),(x1,1.36,.62),(x0,1.12,1.06),(x1,1.12,1.06),5); [b.pole(x,z,y) for x in (x0+.05,x1-.05) for z,y in ((.65,1.25),(1.04,1.03))]
    c=b.counter((.94,0,1.18),.82,.38); b.potT(c(-.28,-.02),.32,'pot'); b.potT(c(-.06,.04),.24,'pot3'); b.potT(c(.10,-.06),.30,'pot2'); b.crateT(c(.28,.0),.28,0,'crate2',h=.12,open=True,fill='apple')
KEEP2=lambda q:KEEP(q) and q.group not in ('lampf','sack','apole')
def proxies2(b):
    p=TB(3); L1.roofproxy(p,XC,HW,YE,YR,Z0,Z1); wall=lambda *a:p.box(v3(((a[0]+a[1])/2,(a[2]+a[3])/2,(a[4]+a[5])/2)),(np.array([a[1]-a[0],a[3]-a[2],a[5]-a[4]])*S),'stone',ch=0)
    wall(XC-PX,XC+PX,-.1,2.1,-1.20,-1.16); wall(XC-PX-.05,XC-PX,-.1,1.36,-1.14,-.24); wall(XC+PX,XC+PX+.04,-.1,1.36,-1.14,-.24)
    for x in (XC-PX,XC+PX):
        for z in PZ: wall(x-.17,x+.17,-.1,.2,z-.17,z+.17)
    for a,c,e,f in ((-.73,.25,.46,.82),(1.05,1.37,-1.19,-.15),(-1.38,-.62,.97,1.35),(.53,1.35,.99,1.37)): wall(a,c,0,.34,e,f)
    for x,z,y in ((-.83,.30,1.1),(.21,.30,1.1),(.99,-.15,1.2),(.99,-1.19,1.2),(-1.33,.36,1.3),(-.67,.36,1.3),(-1.33,.76,1.08),(-.67,.76,1.08),(.57,.64,1.3),(1.31,.64,1.3),(.57,1.04,1.08),(1.31,1.04,1.08)): wall(x-.042,x+.042,-.05,y,z-.042,z+.042)
    y=b.turret_y; r=.35; q=lambda k:np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*k*S; p.add(loft(p.mat('stone'),v3((XC,y,-.74)),frame(Y),[(0,q(r)),(.44*S,q(.02))],0.))
    return p
if __name__=='__main__':
    b=build()
    if 'draft' in sys.argv: draft(b,'d2'); sys.exit()
    from blib import far
    far.export(b,G,'storehouse2','storehouse2',proxies2(b).parts,KEEP2,quick='quick' in sys.argv,low=.0,lights=b.lights)
