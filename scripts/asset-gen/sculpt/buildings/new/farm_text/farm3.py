"""farm level 3: manor farm - great barn with an open gate, a pale stone tower mill, corn, a cow; the old cottage still sits in front"""
from common import *
from farm2 import haystack
C=(-.98,.47); H=(.72,-.42); MC=(-.88,-.66); YAW=.12
CK=dict(hw=.82,hd=.74,yr=1.45,dx=.18,K=4,chim=True)
HK=dict(yr=2.86,ye=1.20,rl=.60,K=7,tuft=.26,brows=[(-.30,.82,.95,.50)],eyes=[(-.30,.82,4,.46,.30),(.56,.82,2,.46,.30),(1.04,0,3,.42,.28)],horn=.16,sway=.10); HW,HD=1.04,.82
def barn(b):
    cx,cz=H; x0,x1,z0,z1=cx-HW+.22,cx+HW-.22,cz-HD+.2,cz+HD-.2; W=b.house(x0,x1,z0,z1,1.48,base=.40,rows=2,open=dict(S=[(.0,1.16)])); w=W['S']; u=.56; gw,gh=1.0,1.32
    b.slab(w,X([[u-gw/2,.0],[u+gw/2,.0],[u+gw/2,gh],[u-gw/2,gh]]),-.02*U,.05*U,'dark',group='gate')
    for k in (-1,1): b.strip(w,X(u+k*(gw/2+.02),-.08),X(u+k*(gw/2+.02),gh+.06),.17*U,.10*U,.16*U,'beam',mid=False,group='frame')
    b.strip(w,X(u-gw/2-.16,gh+.06),X(u+gw/2+.16,gh+.06),.19*U,.13*U,.18*U,'beam',mid=False,group='frame')
    e=W['E']; b.win(e,.58,.84); b.win(W['N'],.5,.84); b.win(W['N'],1.2,.84); b.stud(w,1.42,.40,1.45)
    # hay inside and the two leaves of the gate, swung open
    g=X(x0+u,0,z1); b.lathe(g+X(0,-.05,-.10),Y,[(0,.45*U),(.25*U,.41*U),(.46*U,.24*U),(.55*U,.01)],10,'hay',group='hay')
    for k in (-1,1): L=Wall(X(x0+u+k*(gw/2+.08),0,z1+.08),N([k*.75,0,.55])); q=Wall(L.O,L.U) if k>0 else Wall(L.O+L.U*.46*U,-L.U); b.plank_wall(q,0,.46*U,.06*U,1.24*U,3,t=.05*U,back=True); [b.strip(q,X(.0,v),X(.46,v),.10*U,.035*U,.05*U,'beam',mid=False,group='frame') for v in (.30,1.0)]
    for q in b.mop(H,HW,HD,**HK): b.eye(q,.40,.28)
    a,c=b.ridge_; b.whisk(a+[-.03,-.02,0],(-.55,1,0),.44,.105); b.whisk(c+[.03,-.02,0],(.55,1,0),.44,.105)
def tower(b):
    c=MC; f=np.array([np.sin(YAW),0,np.cos(YAW)]); r=np.array([np.cos(YAW),0,-np.sin(YAW)]); P=lambda x,y,z:np.array([c[0],0,c[1]])+r*x+Y*y+f*z
    R=lambda y:.62-.17*(y/2.9)**.8; b.m['drum']=M.courses(((238,226,200),(224,211,184),(246,236,212),(230,216,190)),(255,248,230),(182,162,134),(166,146,120),nb=9,sub=1,j=.22,jw=.0046); ys=np.linspace(-.1,2.95,13)
    for i,(a,e) in enumerate(zip(ys[:-1],ys[1:])): q=b.lathe(X(c[0],a,c[1]),Y,[(0,R(max(a,0))*U),((e-a)*U,R(e)*U)],14,'drum',group='drum',ph=i*.7); q.info.update(h0=0,H=(e-a)*U)
    b.block(P(0,3.0,0),(1.0,.05,1.0),group='core',ch=0.)
def mcap(b,far=False): b.mop(MC,.58,.58,4.10,2.94,.0,K=4,tuft=.24,th=.085,eave=.13,n=2.,sway=0,horn=0,bulge=.55,far=far,lip=.16)
def mill(b):
    c=MC; f=np.array([np.sin(YAW),0,np.cos(YAW)]); r=np.array([np.cos(YAW),0,-np.sin(YAW)]); P=lambda x,y,z:np.array([c[0],0,c[1]])+r*x+Y*y+f*z
    tower(b); mcap(b); w=Wall(X(P(-1,0,.585)),r); b.door_(w,1.,a=.48,h=.98); b.window(Wall(X(P(-1,0,.505)),r),1.*U,1.95*U,.30*U,.36*U,shutters=False)
    s=np.array([np.cos(YAW+.35),0,-np.sin(YAW+.35)]); 
    for y,d in ((1.35,.53),): b.window(Wall(X(np.array([c[0],0,c[1]])+s*d-np.cross(Y,s)),np.cross(Y,s)),1.*U,y*U,.28*U,.34*U,shutters=False)
    hub=P(0,3.34,.80); b.bar(P(0,3.34,.2),hub+f*.02,.17); b.wheel_(hub,YAW,1.27,.46,np.pi/4+.14,slats=5); b.whisk(P(0,4.06,0),(0,1,0),.30,.10); b.flag_(P(0,4.0,-.12),1.15)
def build(seed=6):
    b=HB(seed); cottage(b,*C,**CK); barn(b); mill(b); b.corn(.98,1.80,.74,1.36,H=.44,st=.15); b.cow((.07,1.08),3.28); b.hen((-.12,.62),.6,'hen',peck=True); b.sheaf((1.70,.54))
    return b
SP=[(.76,.94,np.pi/2,'hammer','corn field'),(.24,.66,np.pi,'hammer','hay in the barn gate'),(1.32,.47,0,'hammer','corn field, barn side')]
if __name__=='__main__':
    b=build(); p=HB(3); cottage_far(p,*C,**CK); p.mop(H,HW,HD,far=24,**HK); mcap(p,14); run(b,'farm3',p,SP,.93)
