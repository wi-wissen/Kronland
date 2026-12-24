"""level 1: small crooked village chapel, plaster and fieldstone, steep light slate roof, bell in an open wooden belfry"""
import sys
from parts_chapel import *
G=-.1
def build(seed=7):
    b=CB(seed); b.px=CB(3); HW=.72; Z0,Z1=-1.38,.72; W,i1=chapel(b,HW,Z0,Z1,1.06,2.22,bel=(.36,.25,2.76,3.20),flag=True,rows=2); b.pole((0,3.18,.36),.28)
    # leaning buttress props the crooked east wall
    b.buttress(HW,(Z0+Z1)/2,1,.36,.30,G,.95,mat='field',blocks=False); 
    for y,o in ((-.1,.36),(.09,.36),(.28,.36),(.52,.24),(.70,.22)): b.box((HW+o/2+.01,y+.095,(Z0+Z1)/2),(o+.06,.18,.36),'field',ch=.024,puff=.15,jit=.012,group='stone')
    b.sun((0,1.86,Z1+.03),(0,0,1),.13)
    # the whole house leans to the west, belfry a little back to the east
    def f(V): o=V.copy(); y=V[...,1]; o[...,0]+=.075*np.clip(y,0,9)-.10*np.clip(y-1.9,0,9)**2; o[...,2]+=.02*np.clip(y,0,9); return o
    b.settle(f); b.settle(f,b.px.parts)
    yard(b); return b
def yard(b):
    b.lectern((-.62,0,1.10),0.); b.herbs_bed(.42,1.22,1.02,1.50,cl=(4,2))
    with b.kit():                                                              # low fieldstone wall on the west side
        b.m['stone2']=b.m['field']; b.low_wall(k_((-1.20,-.05,-1.0)),k_((-1.26,-.05,1.52)),H=.40*U,T=.20*U,seg=.36*U,cope=.13*U,mat='field')
    # bench by the south wall
    for z in (-1.02,-.78+.0): pass
    b.box((1.0,.09,.12),(.16,.24,.13),'field',ch=.02,group='prop'); b.box((1.0,.09,.50),(.16,.24,.13),'field',ch=.02,group='prop'); b.beam((1.0,.235,-.03),(1.0,.235,.65),.24,.07,mat='board',ch=.014,capch=.012,mid=False,group='prop')
KEEP=lambda q:q.group in ('gold','beam','flag','pole','barge','prop','bell','cap','leaf','lowwall','wax')
SPOTS=[dict(x=-.62,y=0,z=1.42,yaw=np.pi,clip='hammer',what='reads and turns pages at the lectern in front of the portal'),dict(x=.82,y=0,z=1.78,yaw=np.pi,clip='hammer',what='tends the herb bed')]
if __name__=='__main__':
    b=build(); off=export(b,G,'chapel',KEEP,quick='quick' in sys.argv); import spots; spots.write('chapel',SPOTS,off)
