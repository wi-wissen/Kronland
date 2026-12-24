"""grey blocks of all three levels, in tiles"""
import sys,json; sys.path.insert(0,'.')
from blib.lab import *; from blib import bake as K
def tools(b):
    def B(x0,x1,y0,y1,z0,z1): b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),ch=0.)
    def gab(x0,x1,z0,z1,e,r,ax='z',o=.12):   # solid gable roof, ridge along ax
        if ax=='z': R=np.array([[0,0,1.],[1,0,0],[0,1,0]]); m=(x0+x1)/2; h=(x1-x0)/2+o; b.add(loft(b.mat('stone'),(m,0,z0-o),R,[(0,np.array([[-h,e-o*1.5],[h,e-o*1.5],[0,r]])),(z1-z0+2*o,np.array([[-h,e-o*1.5],[h,e-o*1.5],[0,r]]))],0.))
        else: R=np.array([[1.,0,0],[0,0,-1.],[0,1,0]]); m=(z0+z1)/2; h=(z1-z0)/2+o; b.add(loft(b.mat('stone'),(x0-o,0,m),R,[(0,np.array([[-h,e-o*1.5],[h,e-o*1.5],[0,r]])),(x1-x0+2*o,np.array([[-h,e-o*1.5],[h,e-o*1.5],[0,r]]))],0.))
    def sp(x,z,y,r,H,n=4): 
        f=1/np.cos(np.pi/n); b.add(loft(b.mat('stone'),(x,y,z),frame(Y),[(0,ngon(n,(r+.12)*f,np.pi/n)),(H*.12,ngon(n,r*.86*f,np.pi/n)),(H,ngon(n,.01,np.pi/n))],0.))
    return B,gab,sp
def L1():
    b=LB(1); B,g,s=tools(b); B(-.68,.68,0,1.15,-1.2,.7); g(-.68,.68,-1.2,.7,1.15,2.3)
    for x in(-.26,.26):
        for z in(.12,.62): B(x-.06,x+.06,1.7,2.65,z-.06,z+.06)
    s(0,.37,2.6,.32,.65); B(-.13,.13,2.05,2.35,.24,.5); B(-.3,.3,0,1.05,.7,.76); B(.45,1.25,0,.2,1.0,1.4); B(-.9,-.6,0,.45,1.2,1.4); return b
def L2():
    b=LB(1); B,g,s=tools(b); cx=-.38; B(cx-.6,cx+.6,0,1.8,-1.7,.5); g(cx-.6,cx+.6,-1.7,.5,1.8,3.05)
    B(cx-.46,cx+.46,0,3.0,.4,1.3); s(cx,.85,3.0,.46,2.0); B(cx-.36,cx+.36,0,1.3,1.3,1.42)
    B(.2,1.2,0,.95,-1.3,-.2); g(.0,1.2,-1.3,-.2,.95,1.9,'x')
    for x in(.75,1.12):
        for z in(-.92,-.58): B(x-.05,x+.05,1.5,2.15,z-.05,z+.05)
    s(.93,-.75,2.1,.24,.5)
    for z in(-1.5,-.7,.1): B(cx-.85,cx-.6,0,1.2,z-.12,z+.12)
    B(.45,1.2,0,.2,.55,.95); B(.45,.7,0,.45,1.3,1.5); return b
def L3():
    b=LB(1); B,g,s=tools(b); 
    B(-.5,.5,0,3.0,-1.5,.7); g(-.5,.5,-1.5,.72,3.0,4.3,o=.08); B(-.86,.86,0,1.4,-1.35,.1)
    for sd in(-1,1):
        a,c=sorted((sd*.5,sd*.9)); b.add(loft(b.mat('stone'),(0,0,-1.38),np.array([[0,0,1.],[1,0,0],[0,1,0]]),[(0,np.array([[a,1.3],[c,1.3],[sd*.5,1.95]]) if sd>0 else np.array([[a,1.3],[c,1.3],[sd*.5,1.95]])),(1.5,np.array([[a,1.3],[c,1.3],[sd*.5,1.95]]))],0.))
        B(sd*.72-.33,sd*.72+.33,0,4.4,.15,.82); s(sd*.72,.485,4.4,.33,2.35,8)
        for z in(-1.3,-.65,-.0):
            if sd>0 and z==-.65: continue
            x0,x1=sorted((sd*1.1,sd*1.36)); B(x0,x1,0,2.0,z-.11,z+.11); s(sd*1.23,z,2.0,.08,.45); b.beam((sd*1.2,1.8,z),(sd*.5,2.5,z),.14,.2)
    s(0,-1.45,2.4,.42,.9,8); b.add(loft(b.mat('stone'),(0,0,-1.45),frame(Y),[(0,ngon(8,.44,np.pi/8)),(2.4,ngon(8,.44,np.pi/8))],0.))
    B(.8,1.26,0,.75,-1.02,-.28); g(.7,1.26,-1.02,-.28,.8,1.45,'x',.08); B(1.0,1.2,1.3,1.75,-.75,-.55); s(1.1,-.65,1.75,.12,.35)
    for i in range(3): B(-1.0,1.0,.1*i,.1*(i+1),.8,1.72-.13*i)
    B(1.08,1.36,0,.2,.95,1.35); return b
for n,f in (('s1',L1),('s2',L2),('s3',L3)):
    b=f(); S=K.soup(b.parts,0); v=np.concatenate([S['P'].reshape(-1,3).astype('<f4').ravel(),S['N'].reshape(-1,3).astype('<f4').ravel(),S['U'].reshape(-1,2).astype('<f4').ravel()]); open(f'out/{n}.bin','wb').write(v.tobytes()); json.dump(dict(n=len(S['P'])*3,material='x',node='x'),open(f'out/{n}.json','w')); print(n,S['P'].reshape(-1,3).min(0),S['P'].reshape(-1,3).max(0))
