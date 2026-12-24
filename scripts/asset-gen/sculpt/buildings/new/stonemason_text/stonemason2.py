"""stonemason level 2: the yard is rigged like a ship - the treadwheel crane is the mast, its mainsail and two more hang from it and from pale stone piers; the lion has climbed out of his block"""
from sm_common import *
C0=np.array([-.31,0,-.52]); TA=np.radians(34); AX=D2(TA); J=np.array([-np.cos(TA),0,np.sin(TA)])     # crane: centre, axle direction (to the viewer), jib direction
WY,WR=1.86,.70; TOP=3.06
def build(seed=7):
    b=MB(seed); crane(b); hall(b); yard(b); return b
def at(a,j,y): return C0+AX*a+J*j+Y*y
def crane(b):
    w=.40
    for sa in (-1,1):
        for sj in (-1,1):
            f=at(sa*w,sj*.58,0); b.block(f-[0,.1,0],(.36,.24,.36),TA,ch=.035,group='pier'); b.tb(f+[0,.12,0],at(sa*(w-.02),sj*.055,TOP-.02),.17,.19,'crane',up=AX,capch=.01)
        b.tb(at(sa*w,-.50,.62),at(sa*w,.50,.62),.12,.14,'crane'); b.tb(at(sa*w,-.36,WY-.16),at(sa*w,.36,WY-.16),.15,.17,'cboard',capch=.006)
    b.tb(at(-w-.22,0,TOP),at(w+.24,0,TOP),.20,.20,'cboard',capch=.012)
    b.log(V3(at(-w-.16,0,WY)),V3(at(w+.20,0,WY)),.085*U,8,0,mid=False); b.treadwheel(at(0,0,WY),AX,WR,.50)
    # jib across the ridge, braced back
    b.tb(at(0,-.62,TOP+.10),at(0,1.00,TOP+.26),.19,.21,'crane',capch=.012); b.tb(at(0,.10,TOP-.32),at(0,.66,TOP+.12),.13,.14,'cboard'); b.strap(V3(at(0,0,TOP+.17)),J+Y*.1,.19*U,.21*U,.05); b.strap(V3(at(0,.90,TOP+.25)),J+Y*.1,.19*U,.21*U,.04)
    for sd in (-1,1): b.wheel(V3(at(sd*.0,.90,TOP+.09)),AX,.11*U,.035,.02,8,0,hub=.02) if sd>0 else None
    p=at(0,.90,TOP+.0); B=at(0,.90,1.72); b.cable([at(.31,.09,WY),at(.20,.18,TOP-.10),at(.0,.80,TOP+.10)],.026); b.cable([p,B+[0,.62,0]],.030,4,group='hang')
    h=(.46,.38,.46); b.block(B-[0,.10,0],h,.25,ch=.035)
    for s in (-1,1):
        r=rotY(.25)[0]*s; b.cable([B+[0,.62,0],B+r*.25+[0,.30,0],B+r*.255-[0,.06,0],B+r*.12-[0,.12,0]],.024,4,group='hang')
    b.knot(B+[0,.60,0],.06)
    b.flag(V3(at(0,-.42,TOP+.18)),.72*U,(.62,0,-.78),size=(.38*U,.25*U),r=.0135)
    # ladder at the back
    f=at(-w-.30,-.10,0); t=at(-w-.02,-.10,1.62)
    for s in (-1,1): b.tb(f+J*s*.15,t+J*s*.13,.06,.07,'cboard',up=J)
    for i in range(8): k=(i+.8)/8.4; q=f+(t-f)*k; b.tb(q-J*.17,q+J*.17,.045,.045,'honey',ch=0.,lod2=False)
def hall(b):
    for x,z,h in ((1.14,-1.12,2.08),(1.14,-.44,1.56),(1.14,.24,1.42),(.17,.22,1.62)): b.pier(x,z,h-.36,.36,4 if h<1.75 else 5)
    for (x,z,h),(cx,cy,cz) in zip(((1.14,-1.12,2.08),(1.14,-.44,1.56),(1.14,.24,1.42),(.17,.22,1.62)),((1.30,2.10,-1.28),(1.30,1.88,-.32),(1.30,1.46,.36),(.05,1.62,.34))): b.pole((x,h-.52,z),(cx,cy+.10,cz),.055,6,bow=0)
    # mainsail, hung on the tail of the jib
    T1=(.24,2.72,-.94); FL=(.30,2.14,-.22)
    b.sail([T1,(1.30,2.10,-1.28),(1.30,1.94,-.30),FL],pull=(.10,.06,.08,.10),esag=(.10,.08,.06,.08),sag=1.2,n=(12,11),patches=[(.66,.45,.28,.24,.3,(206,186,150))])
    b.cable([T1,at(0,-.55,TOP+.02)],.028,4,group='hang'); b.cable([FL,at(.40,-.24,2.20)],.028)
    b.sail([(.22,1.80,-.46),(1.30,1.62,-.50),(1.30,1.46,.36),(.05,1.62,.34)],pull=(.02,.06,.10,.10),esag=(.06,.06,.11,.10),sag=1.2,n=(12,10),patches=[(.30,.60,.26,.30,-.15,(246,238,216))])
    b.cable([(.22,1.80,-.46),at(.42,-.27,1.85)],.028)
    # the old patched sail on its crooked mast
    mx,mz=.72,.70; F=[(.14,1.26,.42),(1.24,1.22,.46),(1.33,1.34,.78),(.60,1.46,1.10)]
    b.sail(F,pull=(.02,.08,.12,.10),esag=(.05,.08,.09,.09),masts=[(mx,mz,1.86)],sag=1.4,n=(14,13),patches=[(.72,.72,.30,.26,.25,(214,190,140)),(.26,.70,.22,.24,-.2,(246,238,216))])
    b.pole((mx+.03,-.1,mz),(mx-.02,2.02,mz),.080,8,bow=.05); b.collar_((mx-.01,1.665,mz),.145); b.cable([F[0],(.09,1.50,.28)],.026); b.cable([F[1],(1.22,1.34,.30)],.026); b.cable([(1.30,1.62,-.50),(1.20,1.70,-.38)],.026)
    for x,y,z in F[2:]: b.pole((x,-.1,z),(x+.02,y+.12,z),.060,7,bow=.03)
def yard(b):
    b.gravel((-.62,0,.95),.72,.40,-.2); b.gravel((.72,0,.90),.50,.38,.1,flecks=16)
    b.lion((-.60,0,.68),.68,.86,2); tip=at(0,.90,0); b.column(tip,r=.215,drums=(.36,.34),top=.30)
    for d in (-.17,.17): b.tb((.98+d,.035,.34),(.98+d,.035,.84),.09,.08,'crane')
    b.block((.98,.07,.60),(.50,.33,.44),.06,ch=.035); b.mallet((.90,.47,.58),2.0); b.chisel((1.12,.42,.62),.4)
    b.rawblock((-1.0,-.05,-1.02),(.52,.44,.46),.2); b.rawblock((.62,-.05,-.86),(.46,.46,.44),.3); b.log_like((-1.12,.20,-.72),.20,.32,ax=(.1,0,1))
    b.scatter([(-.1,.66),(-1.2,.90),(-.95,1.30),(1.2,.9),(.55,1.3),(-.30,1.30),(-.18,1.0)])
SPOTS=[(-1.20,1.00,1.9,'hammer','rounds the paws of the lion'),(.98,1.09,np.pi,'hammer','squares a block under the front sail'),(.10,.66,-1.45,'hammer','finishes the mane of the lion')]
if __name__=='__main__': b=build(); finish(b,'stonemason2',[],lambda q:q.group not in ('tool','knot','rope','hem','strap'),SPOTS)
