"""level 3: cathedral with two slender towers, high nave on flying buttresses, great rose window; the old chapel still stands between the piers"""
import sys
from parts_chapel import *
G=-.1; ZF=.62; TX_=.70; TR=.325; TZ=.37; TH=4.42; LY=.30
def build(seed=12):
    b=CC(seed); b.px=CC(3)
    for sd in (1,-1):
        with b.share('tower'): tower(b,sd*TX_)
    front(b); nave(b); old(b); steps(b); yard(b); return b
def tower(b,x):
    r=TR; x0,x1,z0,z1=x-r,x+r,TZ-r,TZ+r; W=b.walls(x0,x1,z0,z1,G,TH)
    for sx in (-1,1):
        for sz in (-1,1): b.quoins(x0 if sx<0 else x1,z0 if sz<0 else z1,sx,sz,G,TH-.1,h=.2,every=2,ph=int(sx*sz>0),big=.205,small=.16,cc=0.)
    for n in 'SEW': [b.blocks(W[n],.12,2*r-.12,y,y+.31,size=.4,proud=.055) for y in (G,.21) if n!='S' or y>0]
    b.band(x0,x1,z0,z1,1.62,h=.10,out=.055); b.band(x0,x1,z0,z1,3.06,h=.10,out=.055); b.band(x0,x1,z0,z1,TH,h=.14,out=.075)
    b.lancet(W['S'],r,1.84,.24,.98,'stained',fr=.08); b.lancet(W['E'],r,1.84,.24,.98,'stainedg',fr=.08,j=1,cc=0.); b.lancet(W['W'],r,1.84,.24,.98,'stainedg',fr=.08,j=1,cc=0.); b.lancet(W['S'],r,.72,.24,.70,'stainedr',fr=.075,j=1,cc=0.)
    for n in 'SENW': b.louvre(W[n],r,3.22,.25,.98,n=5 if n in 'SE' else 4,fr=.075,cc=.012 if n in 'SE' else 0.)
    b.spire((x,TH+.06,TZ),8,[(0,r+.04),(.26,r*.74),(2.28,.025)],vis=.29)
    for sx in (-1,1):
        for sz in (-1,1): b.pinnacle((x+sx*r*.90,TH+.05,TZ+sz*r*.90),.13,.16,.36)
def front(b):
    h=TX_-TR+.01; w=b.walls(-h,h,ZF-.3,ZF,G,3.12,gab=dict(S=4.28),skip='NEW')['S']; 
    b.door(w,h,LY,.46,1.02,planks=4,double=True); b.frame_(w,h,LY,.46,1.02,fr=.08,proud=.07,j=3,m=2); b.frame_(w,h,LY,.62,1.16,fr=.09,proud=.17,j=3,m=2,mat='stone')
    for sd in (-1,1): b.beam(w.at(h+sd*.42,1.30,.11),w.at(h,2.06,.11),.11,.22,up=w.N,mat='trim',ch=.018,mid=False,group='band')
    b.sun(w.at(h,1.74,.13),w.N,.13); b.rosewin(w,h,2.60,.33,t=.085,ring=13,proud=.09); b.sun(w.at(h,3.60,.05),w.N,.20)
    for sd in (-1,1): b.beam((0,4.36,ZF+.0),(sd*(h+.10),3.12-.05,ZF+.0),.18,.12,mat='trim',ch=.02,mid=False,group='band')
    b.pinnacle((0,4.30,ZF),.13,.12,.26)
def nave(b):
    hw=.50; z0,z1=-1.40,ZF-.10; E,R=2.96,4.14; L=z1-z0; W=b.walls(-hw,hw,z0,z1,1.2,E,gab=dict(N=R-.02),skip='S')
    for n in 'EW':
        w=W[n]; b.strip(w,(0,E-.05),(L,E-.05),.11,.06,.09,mat='trim',mid=False,group='band'); U_=lambda z:(z1-z) if n=='E' else z-z0
        for i,z in enumerate((-.24,-.54,-1.08) if n=='E' else (-.49,-1.07)): b.lancet(w,U_(z),2.08,.25,.72,('stained','stainedr')[i%2],fr=.065,j=1,m=1,bar=False,proud=.045)
    for sx in (-1,1): b.quoins(sx*hw,z0,sx,-1,1.9,E-.1,every=2,ph=sx>0,big=.28,cc=0.)
    b.gable_roof(0,hw,z0+.02,z1-.0,E,R,over=.12); b.coping(0,hw,z0-.03,E,R); b.rosewin(W['N'],hw,3.15,.18,spokes=False,ring=9,t=.09)
    b.apse(0,z0,.40,G,2.10,.95,win=(1.0,.80,.20))
    # aisles
    a0,a1=-1.34,.06; e,t=1.32,1.92; A_=b.walls(-.86,.86,a0,a1,G,e,skip='S')
    for sx in (-1,1):
        q=[[.86,e],[.86-.36,e],[.86-.36,t]]; wn=Wall((sx*.86,0,a0),(-sx,0,0)) if sx>0 else Wall((0,0,a0),(-1,0,0)); q=[[0,e],[.36,e],[.36,t]] if sx>0 else [[.5,e],[.86,e],[.5,t]]; b.face(wn,q); b.quoins(sx*.86,a0,sx,-1,G,e-.05,every=2,ph=sx>0,big=.3,cc=0.)
        H=t-e; tl=np.hypot(.36,H); T=H_(-sx*.36/tl,H/tl,0); S=H_(0,0,-sx); za,zb=sorted((-sx*(a0-.08),-sx*a1)); b.slates(H_(sx*.86,e,0),S,T,tl-.01,za,zb,over=.14)
    for n in 'EWN': b.blocks(A_[n],.0,(1.40 if n!='N' else 1.72),G,.20,size=.42,proud=.05,skip=[(0,.62)] if n=='E' else [(.45,1.27)] if n=='N' else ())
    for z in (-1.08,): b.lancet(A_['E'],a1-z,.40,.25,.74,'stained',fr=.055,j=1,m=1,bar=False,sill=False)
    for z in (-.49,-1.07): b.lancet(A_['W'],z-a0,.40,.25,.74,'stained',fr=.055,j=1,m=1,bar=False,sill=False)
    for i,z in enumerate((-.80,-1.36)):
        for sd in (1,-1):
            with b.share('fly',sd): b.flyer(z,sd)
    b.flyer(-.20,-1)
def old(b):
    i0,p0=len(b.parts),len(b.px.parts); chapel(b,.31,0.,.35,.74,1.32,wins=0,bel=(.20,.125,1.62,1.92),door=(.36,.70),full=False,rows=2,over=.09,ocu=.075,sag=.03,bk=dict(post=.07,over=.07,vis=.16),st=.13)
    def f(V): o=V.copy(); y=V[...,1]; o[...,0]+=.05*np.clip(y,0,9); return o
    b.settle(f,b.parts[i0:]); b.settle(f,b.px.parts[p0:]); turn_x(b,i0,p0,.84,-.27)
def steps(b):
    for k,(y0,y1,z1,hx,n) in enumerate(((G,.10,1.70,1.13,5),(.06,.20,1.54,1.075,4),(.16,LY,1.38,1.02,4))):
        z0=.70 if k==2 else z1-.30; ws=np.array([b.u(.85,1.15) for _ in range(n)]); ws*=2*hx/ws.sum(); x=-hx
        for w in ws:
            if k==2: b.box((x+w/2,(y0+y1)/2,z1-.17),(w-.012,y1-y0,.34),'trim',ch=.022,puff=.08,jit=.005,group='step'); b.box((x+w/2,(y0+y1)/2-.004,(z0+z1-.34)/2),(w-.012,y1-y0,z1-.34-z0-.01),'stone',ch=.016,puff=.06,group='step')
            else: b.box((x+w/2,(y0+y1)/2,(z0+z1)/2),(w-.012,y1-y0,z1-z0),'trim',ch=.022,puff=.08,jit=.005,group='step')
            x+=w
        for sd in (-1,1): 
            if k<2: b.box((sd*(hx-.14),(y0+y1)/2,(.70+z0)/2),(.28,y1-y0,z0-.70),'trim',ch=.02,puff=.08,group='step')
def yard(b):
    b.candles((-.70,LY,.90),r=.16); b.lectern((.68,LY,.90),0.); b.herbs_bed(1.00,1.36,-.0+.72-.0,1.06,h=.2,cl=(2,1),t=.1) if 0 else None
KEEP=lambda q:q.group in ('gold','flag','pole','barge','prop','cap','leaf','step','pin','beam','fly')
SPOTS=[dict(x=-.70,y=LY,z=1.20,yaw=np.pi,clip='hammer',what='lights the candles beside the portal'),dict(x=.68,y=LY,z=1.20,yaw=np.pi,clip='hammer',what='reads at the lectern'),dict(x=0,y=LY,z=1.12,yaw=0.,clip='idle',what='welcomes the people in front of the portal')]
if __name__=='__main__':
    b=build(); b.sun((-TX_,TH+2.50,TZ),N([.62,.5,.78]),.16); b.pole((TX_,TH+2.28,TZ),.44); off=export(b,G,'chapel3',KEEP,quick='quick' in sys.argv); import spots; spots.write('chapel3',SPOTS,off)
