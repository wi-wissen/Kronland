"""archery level 1: three straw targets lean back at the far end of the lanes; an open hut with a hat like an arrow head stands at the near end"""
from blib.archkit import *
HC=(1.08,-.62); HW=.44; E=1.16; HH=.66
def hut(b,top=True):
    x,z=HC; P=.16
    for sx in (-1,1):
        for sz in (-1,1): b.block((x+sx*HW,.03,z+sz*HW),(.30,.22,.30)); b.bar((x+sx*HW,.10,z+sz*HW),(x+sx*HW,E+.02,z+sz*HW),.19,up=(1,0,0),ch=.03*U)
    for s in (-1,1): b.bar((x-HW-.14,E,z+s*HW),(x+HW+.14,E,z+s*HW),.17,.17,capch=.012*U); b.bar((x+s*HW,E-.12,z-HW),(x+s*HW,E-.12,z+HW),.14)
    b.plank_wall(Wall(X(x+HW,0,z-HW),(-1,0,0)),0,2*HW*U,G*U,(E-.05)*U,4,t=.05*U); b.plank_wall(Wall(X(x+HW,0,z+HW),(0,0,-1)),0,2*HW*U,G*U,.56*U,4,t=.05*U); b.bar((x+HW,.58,z+HW),(x+HW,.58,z-HW),.13,.09)
    for s in (-1,1): b.bar((x+s*HW,E-.36,z+HW),(x+s*(HW-.27),E-.04,z+HW),.10)
    b.bar((x-HW,E-.36,z+HW),(x-HW,E-.10,z+HW-.27),.10)
def arrow_(b,y):
    """the stray giant arrow in the hat"""
    b.bigarrow((HC[0]+.05,1.55+y,HC[1]+.06),(HC[0]-.25,2.36+y,HC[1]-.22))
def yard(b):
    b.bowp((HC[0]+HW+.13,.62,HC[1]-.02),(0,1,.0),(0,0,1),.66)
    t=b.bench((1.22,0,.885),0.,W=.30); y=t/U
    for i,q in enumerate((-.17,-.03,.12)): b.arrow((1.22+.24,y+.02,.875+q*.7),(-1,.0,.10*(i-1)),.42,k=1.05,red=i==1,sink=0)
    b.quiver((1.65,0,.90))
A1=[((-1.08,.60,.86),.46),((-1.18,.66,-.08),.47),((-1.08,.60,-.89),.42)]
def norm(t=.42,y=.10): return N([np.cos(t)*np.cos(y),np.sin(t),np.cos(t)*np.sin(y)])
HITS=[[(.05,.12),(-.42,-.30),(.40,-.42)],[(-.10,-.05),(.35,.38)],[(.1,.0),(-.4,.35)]]
def targets(b):
    for (c,r),h,t in zip(A1,HITS,(.44,.42,.44)): n=norm(t); b.standing(c,n,r); b.hits(c,n,r,h)
def build(seed=5):
    b=AB(seed); hut(b); b.hat(HC,E,HW,HH); arrow_(b,0); targets(b); yard(b); b.pstand((.14,0,.86))
    for x0,x1,z in ((-1.02,.40,.86),(-1.12,.50,-.07),(-1.02,.62,-.92)): b.track(x0,x1,z,.38)
    for z in (.40,-.50): b.divider(-.80,.20,z)
    return b
def proxy(b):
    pyr(b,HC,E,HW,HH,1.)
    for (c,r),t in zip(A1,(.44,.42,.44)): b.ptarget(c,norm(t),r)
def pyr(b,c,E,r,H,upto,over=.20,fl=.07):
    """plain pyramid standing in for the shakes"""
    e=r+over; sl=H/r; o=.05; b.blk([(( c[0]+sx*(e+.02))*U,(c[1]+sz*(e+.02))*U) for sx,sz in ((-1,-1),(1,-1),(1,1),(-1,1))],[((c[0]+sx*(r*(1-upto)+.05))*U,(c[1]+sz*(r*(1-upto)+.05))*U) for sx,sz in ((-1,-1),(1,-1),(1,1),(-1,1))],(E-over*sl+fl+o)*U,(E+H*upto+o)*U,'tile',cc=0.); b.parts[-1].info.update(v0=0,v1=1)
SP=[(.50,.86,-np.pi/2,'hammer','shooting line'),(1.22,.43,0.,'hammer','arrow bench')]
if __name__=='__main__': b=build(); p=AB(3); proxy(p); save_(b,'archery',p,SP,KEEP)
