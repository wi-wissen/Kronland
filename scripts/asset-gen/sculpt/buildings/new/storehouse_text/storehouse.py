"""storehouse level 1: a barn roofed like a boat turned keel up; the keel runs out over the open mouth and is the loading crane"""
import sys,numpy as np
from blib.store import *
G=-.1*S
XC,HW,YE,YR,Z0,Z1,KEEL=-.12,1.15,1.12,2.14,-1.24,.30,.56
PX=.96; PZ=(.12,-1.08)
SPOTS=[dict(x=.92,z=1.02,yaw=-np.pi/2,clip='hammer',what='nails the lid on a crate')]
def crane(b,z,y0,load,xc=XC,zw=None):
    """pulley under the keel, rope with hook, load = function(hook point)"""
    y=b.keely(z)-.09; b.T((xc,y-.06,z),(xc,y+.02,z),.10,.05,mat='iron',ch=.003,group='crane'); b.lathe(v3((xc-.045,y-.13,z)),(1,0,0),[(0,.085*S),(.02*S,.10*S),(.03*S,.075*S),(.06*S,.075*S),(.07*S,.10*S),(.09*S,.085*S)],10,'crate',cap=(True,True),round=False,group='crane')
    b.ropeT((xc,y-.12,z+.085),(xc,y0,z+.085)); load(np.array([xc,y0,z+.085]))
    if zw: b.ropeT((xc,y-.05,z-.08),(xc,b.keely(zw)-.18,zw))
def sling(b,a,h,mat='crate',yaw=.35):
    def f(p):
        c=p-Y*(.26+h); b.crateT(c,a,yaw,mat,h=h); R=rotY(yaw)
        for sx in (-1,1):
            for sz in (-1,1): e=c+R[0]*sx*a*.5+R[2]*sz*a*.5+Y*h; b.ropeT(e,p-Y*.02,.03)
        b.Bx(p-Y*.01,(.07,.07,.07),'iron',ch=.003,group='crane')
    return f
def timbers(b,xc=XC,px=PX,pz=PZ,ye=YE,z0=Z0,z1=Z1,w=.22):
    for sd in (-1,1):
        for z in pz: b.P(xc+sd*px,z,ye+.02,w=w)
        b.T((xc+sd*px,ye,z0+.02),(xc+sd*px,ye,z1-.03),.18,.17,mat='beam',ch=.008,group='frame')
        for z,d in ((pz[0],-1),(pz[-1],1)): b.T((xc+sd*px,ye-.40,z),(xc+sd*px,ye-.04,z+d*.34),.11,mat='beam',up=(1,0,0),ch=.004,group='brace')
def build(seed=7):
    b=TB(seed); b.hull(XC,HW,YE,YR,Z0,Z1,bulge=.27,rows=7,tw=.43,sag=.07,ends=.05,keel=KEEL)
    timbers(b)
    b.T((XC-.62,1.80,PZ[0]),(XC+.62,1.80,PZ[0]),.15,.16,mat='beam',ch=.008,group='frame'); b.T((XC,YE+.12,PZ[-1]),(XC,YR-.02,PZ[-1]),.15,mat='beam',ch=.006,group='frame')
    # back: planks up to the ridge, loading hatch with a ladder
    w=b.gable(XC,PZ[-1]-.05,-1,-.08,-PX-.05,PX+.05,9); b.strip(w,(-.02*S,YE*S),((2*PX+.14)*S,YE*S),.16*S,.055,.07,group='frame')
    u=(PX+.05)*S; b.strip(w,(u-.27*S,.22*S),(u+.27*S,.22*S),.10*S,.03,.05,group='win'); 
    for i in range(3): b.strip(w,(u+(i-1)*.17*S,1.12*S),(u+(i-1)*.17*S,1.62*S),.165*S,.020,.03,mat='crate2',mid=False,ch=.004,group='win')
    for y in (1.24,1.50): b.strip(w,(u-.25*S,y*S),(u+.25*S,y*S),.05*S,.032,.02,mat='iron',mid=False,ch=0.,group='win')
    for sd in (-1,1): b.T((XC+sd*.14,-.1,PZ[-1]-.27),(XC+sd*.14,1.12,PZ[-1]-.10),.06,mat='frame2',up=(1,0,0),group='ladder')
    for i in range(7): t=.12+i*.135; b.T((XC-.16,-.1+1.22*t,PZ[-1]-.27+.17*t),(XC+.16,-.1+1.22*t,PZ[-1]-.27+.17*t),.04,mat='crate',ch=0.,capch=0,group='ladder')
    # low boards on the west side, the east side stays open
    wl=Wall(v3((XC-PX-.02,0,PZ[-1])),(0,0,1)); b.plank_wall(wl,0,1.18*S,-.08*S,.60*S,7,d=.0,uneven=0.)
    b.strip(wl,(0,.60*S),(1.20*S,.60*S),.10*S,.030,.10*S,group='frame')
    wr=Wall(v3((XC+PX+.02,0,PZ[1]+.62)),(0,0,-1)); b.plank_wall(wr,0,.62*S,-.08*S,(YE-.06)*S,4,d=.0)
    goods(b)
    y=b.keely(-.80); b.Bx((XC,y+.11,-.80),(.12,.05,.18),'iron',ch=.005,group='strap'); b.flag(v3((XC,y+.10,-.80)),.52*S,(.62,0,-.78),size=(.38*S,.24*S),r=.0105); b.knob(v3((XC,b.keely(Z1+KEEL-.02),Z1+KEEL-.02)),(0,0,1),.25*S,.15*S,mat='honey')
    b.strap(v3((XC,b.keely(Z1+.12),Z1+.12)),(0,0,1),.21*S,.19*S,.03)
    return b
def goods(b):
    # inside: the pile climbs towards the back and spills out of the mouth on the west side
    for x,y,z,a,yaw,m in ((-.84,0,-.42,.46,.04,'crate'),(-.36,0,-.46,.44,-.05,'crate2'),(-.62,.46,-.46,.44,.10,'crate'),(-.84,0,.10,.44,-.06,'crate2'),(-.36,0,.02,.42,.08,'crate'),(-.66,.44,.02,.36,-.20,'crate2')): b.crateT((x,y,z),a,yaw,m)
    b.crateT((-.74,0,.56),.42,.12,'crate',open=True,h=.26,fill='apple')
    b.barrelT((.14,0,-.40),.46,.19); b.barrelT((.55,0,-.42),.46,.19); b.barrelT((.34,.46,-.42),.42,.175)
    b.bagheap((.50,0,.08),.10,(2,1),L=.46,w=.28,h=.19); b.sackT((.34,0,.46),.18,.38,(.05,.05)); b.sackT((.66,0,.44),.17,.36,(-.08,.05))
    # yard
    crane(b,Z1+KEEL-.22,1.16,sling(b,.36,.32),zw=-.3)
    b.crateT((.58,0,1.02),.40,.10,'crate',h=.32); b.hammer(v3((.60,.345,1.10)),(-.8,.1,-.5),(0,0,1),.11,1.1)
    b.crateT((-1.03,0,1.05),.50,.28,'crate',open=True,h=.24,fill='cabbage')
    b.barrelT((1.17,0,-.34),.40,.17); b.barrelT((1.19,0,-.78),.40,.17,fill='apple')
KEEP=lambda q:q.group not in ('cratef','ball','hoop','brace','ladder','win','strap','nail','rope','tool','foot','stone','core','tile','inner','pole','band','loft','plank','table')
def proxies():
    p=TB(3); roofproxy(p,XC,HW,YE,YR,Z0,Z1); wall=lambda *a:p.box(v3(((a[0]+a[1])/2,(a[2]+a[3])/2,(a[4]+a[5])/2)),(np.array([a[1]-a[0],a[3]-a[2],a[5]-a[4]])*S),'stone',ch=0)
    wall(XC-PX,XC+PX,-.1,1.7,-1.14,-1.10); wall(XC-PX-.04,XC-PX,-.1,.6,-1.1,.1); wall(XC+PX,XC+PX+.04,-.1,1.06,-1.1,-.46)
    for x in (XC-PX,XC+PX):
        for z in PZ: wall(x-.17,x+.17,-.1,.2,z-.17,z+.17)
    return p
def roofproxy(p,xc,hw,ye,yr,z0,z1):
    q=TB(3); f=q.hull(xc,hw,ye,yr,z0,z1,bulge=.27,ribs=False,sag=.07 if yr<2.3 else .05); h=yr-ye
    for sd in (1,-1): p.sheet('tile',lambda u,v,sd=sd:f(v3((xc+sd*hw*(1-v),ye+h*v+.075,z0+(z1-z0)*u)))/S,2,5,flip=sd>0,size=(z1-z0,1.6),group='hull')
def draft(b,n):
    import json
    from blib import bake as K
    for d,e in ((0,n),(1,n+'.lod1')):
        Q=K.soup(b.parts,d); v=np.concatenate([Q[k].reshape(-1,m).astype('<f4').ravel() for k,m in (('P',3),('N',3),('U',2))]); open(f'out/{e}.bin','wb').write(v.tobytes()); json.dump(dict(n=len(Q['P'])*3,material='x',node='x'),open(f'out/{e}.json','w')); V=Q['P'].reshape(-1,3)/S; print(e,len(Q['P']),V.min(0).round(2),V.max(0).round(2))
if __name__=='__main__':
    b=build()
    if 'draft' in sys.argv: draft(b,'d1'); sys.exit()
    from blib import far
    far.export(b,G,'storehouse','storehouse',proxies().parts,KEEP,quick='quick' in sys.argv,low=.0,lights=b.lights)
