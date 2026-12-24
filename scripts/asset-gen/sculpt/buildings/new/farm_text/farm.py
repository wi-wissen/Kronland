"""farm level 1: a mop of straw with a door in it, a vegetable bed, hens, a bit of fence"""
from common import *
C=(-.62,-.22)
def build(seed=3):
    b=HB(seed); cottage(b,*C); b.flag_((C[0]+.05,1.52,C[1]),.50)
    b.bed(.74,1.50,-.92,.28,3,'z',('carrot','cab','pump'),step=.29)
    b.rails((.46,-1.18),(1.64,-1.18),3); b.rails((1.72,-1.10),(1.72,.34),3)
    b.hen((.22,1.02),.5,'hen'); b.hen((-.62,1.10),2.5,'henb',.95,peck=True); b.hen((.62,1.04),-2.4,'hen',.9,peck=True)
    suns(b,(.78,-1.07,.74),(1.12,-1.07,.92),(1.45,-1.07,.80)); return b
SP=[(1.12,.62,np.pi,'hammer','vegetable bed')]
if __name__=='__main__': b=build(); p=HB(3); cottage_far(p,*C); run(b,'farm',p,SP)
