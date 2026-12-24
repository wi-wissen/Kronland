"""stonemason level 1: one big patched sail on a crooked mast, under it a block from which a lion begins to look out"""
from sm_common import *
LION=(-.24,.10,.62)                                                              # x, z, yaw
def build(seed=4):
    b=MB(seed); tent(b); yard(b); return b
def tent(b):
    mx,mz=-.28,-.50
    C=[(-1.20,.84,-1.16),(.78,1.00,-1.20),(.80,1.66,.34),(-1.16,1.50,.62)]
    b.sail(C,pull=(.14,.13,.16,.13),esag=(.10,.12,.10,.10),masts=[(mx,mz,2.06)],sag=1.6,n=(18,18),n1=(9,9),patches=[(.74,.62,.36,.30,.25,(214,190,140)),(.25,.70,.24,.28,-.2,(246,238,216)),(.62,.24,.26,.22,.5,(206,186,150))])
    b.pole((mx+.03,-.1,mz+.02),(mx-.02,2.16,mz),.085,8,bow=.05); b.collar_((mx-.01,1.925,mz),.145); b.flag(V3(mx-.02,2.12,mz),.36*U,(.62,0,-.78),size=(.36*U,.235*U),r=.0125)
    for i,(p,peg) in enumerate(zip(C,[(-1.30,0,-1.30),(1.10,0,-1.30),None,None])):
        x,y,z=p; o=np.array([x+.02*np.sign(x),0,z])
        b.pole(o+[0,-.1,0],o+[.03*np.sign(x),y+.12,0],.062,7,bow=.03)
        if peg: b.cable([p,(np.array(p)+peg)/2-[0,.03,0],np.array(peg)+[0,.08,0]],.024); b.peg(peg,np.array(peg)-p)
    for p,peg in ((C[2],(1.28,0,-.02)),(C[3],(-1.30,0,1.08))): b.cable([p,(np.array(p)+peg)/2-[0,.04,0],np.array(peg)+[0,.08,0]],.024); b.peg(peg,np.array(peg)-p)
def yard(b):
    x,z,a=LION; b.gravel((x+.02,0,z+.12),.78,.62,.2); b.lion((x,0,z),a,.92,1)
    b.gravel((1.0,0,.72),.42,.36,.5,n=14,flecks=14)
    # block on two skids, being squared
    for d in (-.17,.17): b.tb((.82,.035,.70+d),(1.30,.035,.70+d),.09,.08,'crane')
    b.block((1.07,.07,.70),(.46,.33,.56),.06,'lime',ch=.035); b.mallet((1.03,.47,.64),2.0); b.chisel((1.12,.42,.84),1.1)
    b.sled((-.20,0,1.02),1.45,.92,.46,load=(.44,.36,.52))
    # raw stock
    b.rawblock((.98,-.05,-.68),(.62,.50,.58),.25); b.rawblock((.98,.44,-.70),(.46,.34,.42),-.20); b.rawblock((-.92,-.05,-.52),(.44,.40,.50),.3)
    b.scatter([(.34,.42),(.18,.80),(-.62,.72),(.62,.86),(-.80,.86),(.66,.02),(1.24,.80),(.52,-.50),(-.46,1.0),(.04,1.32)])
SPOTS=[(-.88,.32,1.35,'hammer','carves the lion out of the block'),(.56,.62,np.pi/2,'hammer','squares the block on the skids')]
if __name__=='__main__': b=build(); finish(b,'stonemason',[],lambda q:q.group not in ('tool','knot','rope','peg'),SPOTS)
