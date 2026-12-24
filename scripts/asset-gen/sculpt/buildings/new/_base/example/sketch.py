import sys,json; sys.path.insert(0,'.')
from blib.lab import *; from blib import bake as K
import numpy as np
def cone(b,c,r0,r1,h,n=10,**k): b.add(loft(b.mat('stone'),np.array(c,float),frame(Y),[(0,ngon(n,r0)),(h,ngon(n,r1))],0.))
def pyr(b,c,a,d,a1,d1,h,off=(0,0)): b.add(loft(b.mat('stone'),np.array(c,float),np.array([Y,[0,0,1.],[1.,0,0]]),[(0,rect(d,a)),(h,rect(d1,a1)+[off[1],off[0]])],0.))
def roof(b,x0,x1,zr,yr,zf,yf,zb,yb,sag=.05,t=.04):
    n=6
    for i in range(n):
        f=lambda k:yr-sag*np.sin(np.pi*k/n)
        for z,y in ((zf,yf),(zb,yb)):
            xa,xb=x0+(x1-x0)*i/n,x0+(x1-x0)*(i+1)/n; q=np.array([[xa,f(i),zr],[xb,f(i+1),zr],[xb,y-sag*.3*np.sin(np.pi*(i+1)/n),z],[xa,y-sag*.3*np.sin(np.pi*i/n),z]]); p=Part(b.mat('stone')); q=q if z>zr else q[::-1]
            nn=newell(q)
            for d in(0,1): 
                p.quad(d,[(v,nn,v,v[:2]) for v in q[::-1]],0); p.quad(d,[(v-[0,t,0],-nn,v,v[:2]) for v in q],0)
            b.add(p)
def L2():
    b=LB(1); B=lambda x0,x1,y0,y1,z0,z1:b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),ch=0.)
    B(-.72,.40,0,.56,-.62,.10); roof(b,-.80,.48,-.22,1.16,.20,.50,-.72,.40,.09)
    pyr(b,(.36,.5,-.22),.06,.66,.06,.02,.56)
    cx=-.24
    B(cx-.36,cx-.23,0,.66,-.1,.36); B(cx+.23,cx+.36,0,.66,-.1,.36); B(cx-.36,cx+.36,.5,.66,-.1,.36); B(cx-.36,cx+.36,0,.24,-.1,.36); B(cx-.40,cx+.40,.66,.72,-.12,.40)
    pyr(b,(cx,.72,.13),.74,.48,.34,.32,.42,(0,-.03)); pyr(b,(cx,1.14,.10),.34,.32,.29,.28,.72,(.03,0)); pyr(b,(cx+.03,1.86,.10),.40,.38,.40,.38,.12)
    cone(b,(cx,0,.44),.25,.23,.26); cone(b,(cx,.26,.42),.19,.05,.08)
    for x in(.72,): 
        for z in(-.55,.06): B(x-.035,x+.035,0,.42,z-.035,z+.035)
    # lean-to: low, falling to +x
    p0=len(b.parts); roof(b,-.62,.12,.38,.62,.80,.42,.30,.62,.03); 
    def rot(V): return np.stack([V[...,2],V[...,1],-V[...,0]-.44],-1)
    b.settle(rot,b.parts[p0:])
    # bellows
    b.add(loft(b.mat('stone'),(-.62,.16,.46),np.array([Y,[0,0,1.],[1.,0,0]]),[(0,np.array([[.24,-.1],[.24,.1],[.0,.13],[-.2,.04],[-.2,-.04],[0,-.13]])),(.16,np.array([[.24,-.1],[.24,.1],[.0,.13],[-.2,.04],[-.2,-.04],[0,-.13]]))],0.))
    B(-.78,-.72,0,.62,.40,.46); b.beam((-.76,.56,.78),(-.50,.68,.10),.045,.045)
    for x,z,s in ((.26,.46,1.),(.10,.72,.8)): cone(b,(x,0,z),.075*s,.07*s,.14*s,8); B(x-.10*s,x+.11*s,.21*s,.26*s,z-.035,z+.035); B(x-.04*s,x+.04*s,.14*s,.21*s,z-.03,z+.03)
    B(.46,.74,.0,.03,.16,.20); B(.46,.74,.30,.33,.12,.15); B(.46,.48,0,.34,.13,.18); B(.72,.74,0,.34,.13,.18)
    B(.46,.76,0,.13,.44,.74); cone(b,(.61,.13,.59),.13,.03,.09); cone(b,(.32,0,.20),.075,.07,.17)
    return b
def L1():
    b=LB(1); B=lambda x0,x1,y0,y1,z0,z1:b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),ch=0.)
    cx,cz=-.36,.06; cone(b,(cx,0,cz),.34,.31,.26); cone(b,(cx,.26,cz),.22,.06,.08)
    n=10; R=[.30,.31,.28,.23,.17,.13,.12,.12,.12,.15]; h=.095; op=[1.35,1.25,1.1,.85,.4,0,0,0,0,0]
    for i,(r,o) in enumerate(zip(R[:-1],op)):
        r1=R[i+1]; zc=cz-.02*i*(i<5)-.1*(i>=5); 
        for k in range(12):
            a=k*np.pi/6-.35; m=(a+np.pi/12)%(2*np.pi); m=min(m,2*np.pi-m)
            if m<o: continue
            P=lambda a,r:[ (cz-.02*min(i,5))+r*np.cos(a), cx+r*np.sin(a)]; q=np.array([P(a,r),P(a+np.pi/6,r),P(a+np.pi/6,r-.07),P(a,r-.07)]); b.add(loft(b.mat('stone'),(0,.26+i*h,0),np.array([Y,[0,0,1.],[1.,0,0]]),[(0,q),(h-.004,q)],0.))
    for x in(-.02,.68):
        for z in(-.60,.12): B(x-.04,x+.04,0,.46 if z>0 else .40,z-.04,z+.04)
    roof(b,-.14,.78,-.26,.78,.24,.44,-.72,.38,.06); B(0,.66,0,.42,-.60,-.57)
    x,z=.14,.46; cone(b,(x,0,z),.10,.09,.16,8); B(x-.14,x+.15,.25,.32,z-.045,z+.045); B(x-.05,x+.05,.16,.25,z-.04,z+.04)
    B(.42,.76,0,.13,.44,.62); cone(b,(-.56,0,.56),.17,.03,.13)
    return b
for n,f in (('s2',L2),('s1',L1)):
    b=f(); S=K.soup(b.parts,0); v=np.concatenate([S['P'].reshape(-1,3).astype('<f4').ravel(),S['N'].reshape(-1,3).astype('<f4').ravel(),S['U'].reshape(-1,2).astype('<f4').ravel()]); open(f'out/{n}.bin','wb').write(v.tobytes()); json.dump(dict(n=len(S['P'])*3,material='x',node='x'),open(f'out/{n}.json','w'))
