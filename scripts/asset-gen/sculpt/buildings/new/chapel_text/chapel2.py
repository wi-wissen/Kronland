"""level 2: stone church with a pointed bell tower; the old plaster chapel leans at its side, bell and all"""
import sys
from parts_chapel import *
G=-.1; CX=-.32
def build(seed=9):
    b=CC(seed); b.px=CC(3); nave(b); tower(b); old(b); yard(b); return b
def nave(b):
    hw=.62; z0,z1=-1.22,.42; E,R=1.78,3.02; W=b.walls(CX-hw,CX+hw,z0,z1,G,E,gab=dict(N=R-.02,S=R-.05)); L=z1-z0
    for n in 'EWN': b.blocks(W[n],0 if n!='N' else .1,L if n!='N' else 2*hw-.1,G,.20,size=.42,proud=.06,skip=[(.45,1.6)] if n=='E' else ())
    for sx in (-1,1): b.quoins(CX+sx*hw,z0,sx,-1,.2,E-.1,every=2,ph=sx>0)
    for n in 'EW': w=W[n]; b.strip(w,(0,E-.05),(L,E-.05),.11,.07,.10,mat='trim',mid=False,group='band')
    b.lancet(W['E'],.20,.62,.30,.86,'stainedr',j=2,m=2)
    for u in (.36,1.05): b.lancet(W['W'],L-u-.0,.62,.32,.90,j=2,m=1)
    b.scatter(W['E'],[(.55,1.2,.3),(.75,1.4,.26),(1.4,1.4,.32)]); b.scatter(W['W'],[(.95,.8,.3),(1.0,1.2,.26),(.2,.4,.3)]); b.scatter(W['N'],[(.4,1.8,.3),(.8,2.0,.3)])
    b.gable_roof(CX,hw,z0+.02,z1+.05,E,R,over=.13); b.coping(CX,hw,z0-.03,E,R); b.rosewin(W['N'],hw,2.42,.14,spokes=False,ring=8,t=.09)
    b.apse(CX,z0,.44,G,1.42,.92,win=(.55,.68,.24))
    for z in (-1.02,-.40,.24): b.buttress(CX-hw,z,-1,.30,.24,G,1.45)
    b.buttress(CX+hw,.18-.02,1,.26,.24,G,1.45); 
def tower(b):
    r=.46; zc=.86; H=2.98; x0,x1,z0,z1=CX-r,CX+r,zc-r,zc+r; W=b.walls(x0,x1,z0,z1,G,H)
    for n in 'SEW': b.blocks(W[n],.12,2*r-.12,G,.20,size=.40,proud=.07,skip=[(r-.42,r+.42)] if n=='S' else ())
    for sx in (-1,1):
        for sz in (-1,1): b.quoins(x0 if sx<0 else x1,z0 if sz<0 else z1,sx,sz,G if sz>0 else 1.5,H-.1,h=.205,every=1 if sz>0 else 2,ph=int(sx*sz>0),big=.25,small=.17,cx=.185 if sz>0 else 9)
    b.band(x0,x1,z0,z1,2.14,h=.10,out=.06); b.band(x0,x1,z0,z1,H-.02,h=.14,out=.09)
    w=W['S']; b.door(w,r,.12,.54,1.02,planks=4,double=True); b.frame_(w,r,.12,.54,1.02,fr=.10,proud=.06,j=3,m=2); b.frame_(w,r,.12,.74,1.18,fr=.10,proud=.15,j=3,m=2,mat='stone')
    for y,d,x in ((.12,.22,.50),(.02,.42,.62)): b.box((CX-x*.5,y-.06,z1+d/2-.02),(x-.01,.13,d+.04),'trim',ch=.022,puff=.1,jit=.006,group='step'); b.box((CX+x*.5,y-.06,z1+d/2-.02),(x-.01,.13,d+.04),'trim',ch=.022,puff=.1,jit=.006,group='step')
    b.pbox(CX-.5,CX+.5,-.1,.12,z1,z1+.2,g=0); b.rosewin(w,r,1.74,.235,t=.10,ring=11)
    for n in 'SEWN': b.louvre(W[n],r,2.30,.31,.56,n=4 if n in 'SE' else 3)
    b.lancet(W['E'],r,1.15,.26,.62,j=1); b.lancet(W['W'],r,1.15,.26,.62,j=1); b.scatter(W['E'],[(.25,.6,.3),(.5,.4,.3),(.65,1.9,.3)]); b.scatter(W['W'],[(.3,.6,.3),(.62,.8,.26)]); b.scatter(w,[(.25,1.42,.16),(.8,1.95,.16)])
    b.spire((CX,H+.05,zc),4,[(0,r+.12),(.30,r*.78),(2.00,.03)],vis=.27); b.pole((CX,H+1.98,zc),.42)
def old(b):
    i0,p0=len(b.parts),len(b.px.parts); l=.92; chapel(b,.50,0.,l,.86,1.70,wins=1,bel=(.58,.19,2.14,2.50),door=(.44,.84),full=False,rows=2,over=.12,ocu=.11,sag=.05,bk=dict(post=.095,vis=.22),wv=(.34,.42,.28),st=.16); b.sun((0,2.56,.58),N([-.77,.6,.64]),.10); b.pop=0
    def f(V): o=V.copy(); y=V[...,1]; o[...,0]+=.06*np.clip(y,0,9)-.08*np.clip(y-1.5,0,9)**2; return o
    b.settle(f,b.parts[i0:]); b.settle(f,b.px.parts[p0:]); turn_x(b,i0,p0,CX+.62-.02,-.58)
def yard(b):
    b.lectern((.62,0,1.20),0.); b.herbs_bed(.50,1.24,.24,.66,cl=(4,2)); b.candles((-1.05,0,1.02)); 
KEEP=lambda q:q.group in ('gold','beam','flag','pole','barge','prop','bell','cap','leaf','wax','step') 
SPOTS=[dict(x=-1.05,y=0,z=1.36,yaw=np.pi,clip='hammer',what='lights the candles beside the portal'),dict(x=.62,y=0,z=1.52,yaw=np.pi,clip='hammer',what='reads at the lectern'),dict(x=1.02,y=0,z=.94,yaw=np.pi,clip='hammer',what='tends the herb bed by the old chapel')]
if __name__=='__main__':
    b=build(); off=export(b,G,'chapel2',KEEP,quick='quick' in sys.argv); import spots; spots.write('chapel2',SPOTS,off)
