"""archery level 2: the hut has become the foot of a slim look-out tower that wears the hut's old hat; a roofed gallery runs along the lanes to a frame with targets at every height"""
from archery import *
S=.29; DY=1.82; PY=2.14; HT=(.36,.62,.17)                                                     # half width of the shaft, how far the hat has climbed, platform
def tower(b):
    x,z=HC; hut(b); b.hat(HC,E,HW,HH,upto=.36,rows=2,flare=.05)
    for sx in (-1,1):
        for sz in (-1,1): b.bar((x+sx*S,E-.1,z+sz*S),(x+sx*S,E+DY+.04,z+sz*S),.16,up=(1,0,0),ch=.024*U)
    for i in range(4):
        a=i*np.pi/2; o=np.array([np.sin(a),0,np.cos(a)]); u=np.array([np.cos(a),0,-np.sin(a)]); w=Wall(X(np.array([x,0,z])+o*(S+.02)-u*S),u); b.slab(w,X([[.02,1.25],[2*S-.02,1.25],[2*S-.02,PY-.05],[.02,PY-.05]]),-.03*U,0,'cream',group='wall')
        c=np.array([x,0,z]); b.bar(c+o*(S+.06)-u*(S+.14)+Y*(1.44),c+o*(S+.06)+u*(S+.14)+Y*1.44,.11,.12,mat='beam')
        q=S+.20; b.bar(c+o*(S+.02)-u*q+Y*(PY-.13),c+o*(S+.02)+u*q+Y*(PY-.13),.13,.14,capch=.012*U)
        if i>1: b.bar(c+o*(S+.03)-u*S+Y*1.5,c+o*(S+.03)+u*S+Y*(PY-.14),.09,.06)
        for k in (-1,1): b.bar(c+o*(S+.02)+u*k*S+Y*(PY-.46),c+o*(q-.02)+u*k*S+Y*(PY-.10),.09)
        if i<2: b.win(w,S,1.76,.22,.30,False)
        r=q-.02; b.bar(c+o*r-u*(r+.09)+Y*(PY+.40),c+o*r+u*(r+.09)+Y*(PY+.40),.10,.11,mat='grey',capch=.012*U); b.bar(c+o*r-u*r+Y*(PY+.20),c+o*r+u*r+Y*(PY+.20),.07,.12,mat='grey')
        for k in (-1,): b.bar(c+o*r+u*k*r+Y*(PY-.08),c+o*r+u*k*r+Y*(PY+.47),.12,capch=.015*U)
    for i in range(4): zz=z-(S+.24)+(2*S+.48)*(i+.5)/4; b.bar((x-S-.26,PY,zz),(x+S+.26,PY,zz),(2*S+.48)/4-.01,.08,mat='grey')
    for s in (-1,1): b.bar((x-S-.12,E+DY,z+s*S),(x+S+.12,E+DY,z+s*S),.13,.13); b.bar((x+s*S,E+DY,z-S),(x+s*S,E+DY,z+S),.12)
    b.hat((x,z),E+DY,HT[0],HT[1],over=HT[2],tw=.36,hip=.12); arrow_(b,DY-.05)
GX0,GX1,GF,GB,GR=-1.02,.50,-.50,-1.17,-.84
def gallery(b):
    for x in (-.88,-.18,.44):
        b.block((x,.03,GF),(.28,.20,.28)); b.bar((x,.08,GF),(x,.98,GF),.17,up=(1,0,0),ch=.026*U)
        if x<.4: b.bar((x,.66,GF),(x+.24,.94,GF),.09)
        if x>-.8: b.bar((x,.66,GF),(x-.24,.94,GF),.09)
        b.bar((x,.98,GF),(x,.98,GB),.11)
    b.bar((GX0+.02,1.0,GF),(GX1,1.0,GF),.15,.15,capch=.012*U)
    b.plank_wall(Wall(X(.50,0,GB),(-1,0,0)),0,1.42*U,G*U,.98*U,6,t=.05*U)
    for x in (-.90,.42): b.bar((x,-.08,GB-.02),(x,1.0,GB-.02),.17)
    b.bar((-.95,.60,GB-.05),(.50,.60,GB-.05),.10,.05,mat='beam')
    b.gable(GX0-.06,GX1+.06,GF+.18,.90,GR,1.36,GB-.12,.92,rows=(2,2),barge=(True,False))
    b.bar((-.86,.40,GF),(-.20,.40,GF),.08,.10,mat='board')
    for x in (-.62,-.36): b.bowp((x,.34,GF+.13),(-1,0,0),(.05,1,-.22),.66,arch=.13)
F=-1.52
A2=[((-.86,.52,.965),.42),((-1.36,1.52,.915),.38),((-1.36,.55,.02),.40),((-1.36,1.74,-.02),.38),((-1.36,2.14,-.90),.38)]
H2=[[(.05,.12),(-.42,-.30)],[(-.2,.05),(.35,.38)],[(.1,.0),(.42,-.35),(-.4,.3)],[(.05,-.1)],[(-.1,.15),(.4,-.2)]]
def frame_(b):
    """timber frame at the far end, its posts rise like stairs"""
    for z,h in ((1.26,1.72),(.42,2.02),(-.45,2.30)): b.bar((F,-.08,z),(F,h+.06,z),.17,up=(1,0,0),capch=.02*U,ch=.026*U)
    b.bar((F-.02,1.02,1.32),(F-.02,1.02,-.55),.13,.15); b.bar((F-.02,1.50,1.32),(F-.02,2.18,-.56),.12,.14)
    b.bar((F-.02,-.08,-.90),(F-.02,2.22,-.90),.16,up=(1,0,0),capch=.02*U); b.bar((F-.02,1.80,-.36),(F-.02,2.0,-1.0),.10,.12)
    for z in (.42,-.90): b.bar((F-.04,1.25,z),(-1.79,-.08,z),.12,up=(0,0,1))     # raking struts against the pull of the wind
def targets2(b):
    (c,r)=A2[0]; n=norm(.44); b.standing(c,n,r); b.hits(c,n,r,H2[0]); frame_(b)
    for (c,r),h,t in zip(A2[1:],H2[1:],(.40,.42,.40,.38)):
        n=norm(t); u,v=b.uv(n); b.target(c,n,r); b.hits(c,n,r,h); c=np.array(c)
        for k in (-.5,.5): b.bar(c-n*.12+u*k*r+v*r*.2,np.array([F,c[1]-.05+r*.2,(c+u*k*r)[2]]),.09,group='peg')
def build2(seed=7):
    b=AB(seed); tower(b); gallery(b); targets2(b); yard(b); b.pstand((.14,0,.90)); b.pstand((-.16,0,.08))
    for x0,x1,z in ((-.72,.42,.92),(-1.30,.14,.08)): b.track(x0,x1,z,.38)
    b.divider(-.75,.10,.50); return b
def proxy2(p):
    for z,y in ((GF+.18,.90),(GB-.12,.92)):                                     # gallery roof as two plain sheets
        a,r=np.array([0,y+.02,z]),np.array([0,1.36,GR]); d=r-a; n=N(np.array([0,abs(d[2]),-d[1]*np.sign(d[2])])); m=(a+r)/2+n*.03-Y*.02; q=p.bar(m+[GX0-.05,0,0],m+[GX1+.05,0,0],np.linalg.norm(d)+.02,.05,mat='tile',up=n,ch=0.,group='blk'); q.info.update(v0=0,v1=1)
    for (c,r),t in zip(A2,(.44,.40,.42,.40,.38)): p.ptarget(c,norm(t),r)
    pyr(p,HC,E,HW,HH,.36); pyr(p,HC,E+DY,*HT[:2],1.,HT[2])
SP2=[(.52,.90,-np.pi/2,'hammer','shooting line'),(.20,.08,-np.pi/2,'hammer','shooting line'),(1.22,.43,0.,'hammer','arrow bench')]
if __name__=='__main__': b=build2(); p=AB(3); proxy2(p); save_(b,'archery2',p,SP2,KEEP)
