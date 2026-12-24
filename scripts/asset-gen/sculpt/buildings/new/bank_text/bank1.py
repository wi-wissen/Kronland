"""bank level 1: a stone money chest - thick white cube with iron corner fittings, round strongroom door and a golden dome as its knob"""
from common import *
b=L1(); p=VB(3); c=(-.36,-.36); y=1.315; x,z=c
solid(p,c,G,.14,.91,.90); solid(p,c,.14,y,.865,.80); solid(p,c,y,y+.16,.86,.90); solid(p,c,y+.15,y+.25,.62,.55); p.turned((x,y+.2,z),[(0,.53),(.26,.52)],10,'stone')
for sx in (-1,1):
    for sz in (-1,1): a,d=x+sx*.665,z+sz*.665; solid(p,(a,d),y+.128,y+.36,.21,.07)
p.bx(x+.72,x+1.16,.34,.45,z-.47,z+.47,ch=0.); o=T(0,1,0)*0; w=Wall(T(x+.76,0,z+.48),(0,0,-1)); p.slab(w,T([[0,.92],[.96,.92],[.96,1.14],[0,1.14]]),0,.01,'stone'); p.beam(T(x+.90,1.03,z-.48),T(x+.90,1.03,z+.48),.36*KU,.08*KU,up=(.55,.8,0),ch=0.,mid=False)
s=p.ctable(A(1.0,0,.93),.70); finish('bank1',b,p)
