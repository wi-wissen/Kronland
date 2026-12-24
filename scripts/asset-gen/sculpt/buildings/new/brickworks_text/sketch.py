"""grey blocks of both levels, in tiles"""
import json; from blib.lab import *; from blib import bake as K
def mk(): 
    b=LB(1); b.B=lambda x0,x1,y0,y1,z0,z1:b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),ch=0.); b.L=lambda x,z,pr,n=14:b.lathe((x,0,z),Y,pr,n,'stone',cap=(False,True),round=False)
    b.man=lambda x,z:(b.B(x-.18,x+.18,0,.6,z-.1,z+.1),b.B(x-.1,x+.1,.6,.81,z-.1,z+.1)); return b
HIVE=[(0,.74),(.15,.74),(.45,.72),(.75,.66),(1.0,.55),(1.25,.40),(1.45,.27),(1.5,.21),(2.3,.18),(2.3,.25),(2.45,.25)]
def poly(b,q,y0,y1): q=np.array(q)[:,::-1]; a=(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)).sum(); b.add(loft(b.mat('stone'),(0,0,0),np.array([[0,1.,0],[0,0,1.],[1.,0,0]]),[(y0,q if a>0 else q[::-1]),(y1,q if a>0 else q[::-1])],0.))
def slope(b,x0,x1,zf,yf,zb,yb,t=.06): b.add(loft(b.mat('stone'),(x0,0,0),np.array([[1.,0,0],[0,1.,0],[0,0,1.]]),[(0,np.array([[yf,zf],[yb,zb],[yb-t,zb],[yf-t,zf]])[::-1]),(x1-x0,np.array([[yf,zf],[yb,zb],[yb-t,zb],[yf-t,zf]])[::-1])],0.))
def L1():
    b=mk(); b.L(-.62,-.05,HIVE); c=np.array([-.62,-.05]); d=np.array([np.sin(.6),np.cos(.6)]); 
    b.beam((c[0]+d[0]*.5,.33,c[1]+d[1]*.5),(c[0]+d[0]*.90,.33,c[1]+d[1]*.90),.62,.66,mat='stone')
    x0,x1=.02,1.36; slope(b,x0-.02,1.40,-.60,1.52,-1.40,1.12)
    for x in (.09,.72,1.29): b.B(x-.07,x+.07,0,1.45,-.75,-.61); b.B(x-.07,x+.07,0,1.1,-1.36,-1.22)
    for y,z in ((.14,-.46),(.44,-.66),(.74,-.86)): b.B(x0+.1,x1-.1,y,y+.05,z-.30,z); [b.B(x-.07,x+.07,y+.05,y+.19,z-.28,z-.02) for x in np.arange(.22,1.25,.19)]
    b.B(.62,1.24,0,.34,.36,.72); b.L(.78,1.1,[(0,.32),(.15,.24),(.32,.05)],10); b.B(-1.28,-.76,0,.5,.92,1.3); b.man(.02,.93); b.man(.93,.02); return b
def L2():
    b=mk(); b.L(-.72,-.05,[(h*.97,r*.88) for h,r in HIVE[:8]]+[(1.6,.19),(1.6,.25),(1.75,.25)]); poly(b,[(-.55,-.28),(1.02,-.28),(1.38,-.60),(1.38,-1.06),(1.02,-1.38),(-.55,-1.38)],0,1.2)
    b.B(-.05,.63,1.2,1.5,-1.20,-.52); b.L(.29,-.86,[(1.5,.30),(5.1,.17),(5.1,.25),(5.35,.25),(5.5,.2)])
    for x in (.10,.56,1.0): b.B(x-.2,x+.2,0,.75,-.4,-.24)
    b.B(.36,.92,0,.34,.98,1.30); b.B(.86,1.36,0,.6,.66,1.26); b.B(-1.30,-.70,0,.5,.86,1.3); b.man(.2,.12); b.man(.62,.6); b.man(1.1,.3); return b
for n,f in (('s1',L1),('s2',L2)):
    b=f(); S=K.soup(b.parts,0); v=np.concatenate([S[k].astype('<f4').ravel() for k in 'PNU']); open(f'out/{n}.bin','wb').write(v.tobytes()); json.dump(dict(n=len(S['P'])*3,material='x',node='x'),open(f'out/{n}.json','w'))
