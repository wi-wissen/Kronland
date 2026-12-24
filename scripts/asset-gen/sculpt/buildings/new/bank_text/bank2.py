"""bank level 2: the old cube is the strongroom at the core; a colonnade sweeps round its corner, a second storey and the great dome stand on it"""
from common import *
b=L2(); p=VB(3); c=(-.50,-.50); x,z=c; y=1.315+.14
solid(p,c,G,.28,.91,.90); solid(p,c,.28,y,.865,.79); solid(p,c,y,y+.14,.80,.84); solid(p,c,y+.14,y+1.0,.755,.75); y+=1.0; solid(p,c,y,y+.16,.80,.88)
p.turned((x,y+.15,z),[(0,.80),(.2,.80)],14,'stone')
for sx in (-1,1):
    for sz in (-1,1): solid(p,(x+sx*.69,z+sz*.69),y+.15,y+.36,.16,.06)
C=A(x+.8,.24,z+.8); d=A(np.sin(.74),0,np.cos(.74)); p.ctable(C+d*.80,.74,.60,.30); p.ctable(C+A(.40,0,-.39),np.pi/2,.40,.28)
finish('bank2',b,p)
