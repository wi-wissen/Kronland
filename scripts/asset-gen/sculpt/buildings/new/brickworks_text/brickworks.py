"""brickworks level 1: a brick beehive with a spiral of stair bricks winding up to its flue, beside a drying shed full of pale raw bricks"""
import sys; from blib.brick import *
C=(-.60,-.12); MOUTH=.62; ROWS=[-.10,.10,.25,.40,.55,.70,.85,1.0,1.14,1.27,1.39,1.50]
def prof(y): return float(np.interp(y,[-.1,.1,.45,.75,1.0,1.2,1.35,1.5],[.735,.735,.73,.69,.60,.49,.375,.235]))
def build():
    b=KB(11); w=b.hive(C,prof,ROWS,14,MOUTH,(3,-.62,.37),(.215,.19,2.05),hoops=(.52,))
    # logs being fed into the fire
    for u,z,r in ((.40,.30,.045),(.56,.36,.05)): b.log(w.at(u,.035,z),w.at(u+.04,.17,-.10),r,7,0,mid=False)
    # bricked-up loading door at the back
    a=MOUTH+np.pi; d=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a)); wb=Wall(H_(C[0],0,C[1])+d*(prof(.4)+.05)-u*.5,u); b.arch_(wb,.5,.50,.21,-.08,t=.09,deep=.16,proud=0.,fill='burntpave',back=-.07)
    shed(b); yard(b); return b
def shed(b):
    x0,x1=-.03,1.29; zf,zb=-.68,-1.24
    for x in (x0+.07,(x0+x1)/2+.02,x1-.07):
        b.post(x,zf,-.1,1.44,.135,foot=(.20,.15)); b.post(x,zb,-.1,1.10,.12,foot=(.18,.13)); b.beam((x,1.40,zf+.12),(x,1.06,zb-.06),.10,.10,mat='beam',mid=False,capch=.012,group='frame')
    b.beam((x0-.04,1.43,zf),(x1+.04,1.43,zf),.12,.12,mat='beam',capch=.016,group='frame'); b.beam((x0-.04,1.12,zb),(x1+.04,1.12,zb),.11,.11,mat='beam',capch=.016,group='frame')
    for x,sd in ((x0+.07,1),(x1-.07,-1)): b.knee((x,1.12,zf),(x+sd*.25,1.40,zf),.075)
    # tiers of raw bricks
    for j,(y,z) in enumerate(((.15,-.40),(.47,-.69),(.80,-.93))):
        for dz in (-.225,-.075): b.beam((x0+.02 if j else x0+.05,y,z+dz),(x1-.02,y,z+dz),.135,.05,mat='lit',ch=0.,capch=.010,mid=False,group='shelf')
        if j==0:
            for x in (x0+.14,(x0+x1)/2,x1-.12): b.beam((x,-.05,z-.15),(x,y-.02,z-.15),.09,.20,up=(0,0,1),mat='beam',mid=False,ch=0.,group='shelf')
        else:
            for x in (x0+.07,(x0+x1)/2+.02,x1-.07): b.beam((x,y-.05,zf+.09),(x,y-.05,zb),.06,.06,mat='beam',mid=False,ch=0.,group='shelf')
        n=8; X=np.linspace(x0+.13,x1-.13,n)
        for i,x in enumerate(X):
            if (j,i) in ((1,6),(0,2)): continue
            if j and min(abs(x-(x0+.07)),abs(x-(x0+x1)/2-.02),abs(x-x1+.07))<.0: continue
            b.one((x+s_(b),y+.026,z-.15),np.pi/2+b.r(.07),'pale',W=.145,H=.135)
    # roof of light planks in two courses, stones hold it down
    F0,F1=H_(0,1.555,zf+.17),H_(0,1.165,zb-.10); a=N(F1-F0); L=np.linalg.norm(F1-F0); up=N(np.cross(a,H_(1,0,0))); up=up if up[1]>0 else -up; n=6; W=(x1-x0+.12)/n
    for i in range(n):
        x=x0-.06+W*(i+.5); o=H_(x,0,0)
        b.beam(o+F0+a*L*.46-up*.004,o+F0+a*(L+b.r(.05)),W-.016,.050,up=up,mat='lit',ch=.008,capch=.012,mid=False,wob=1.5,group='roof'); b.beam(o+F0-a*b.r(.035)+up*.030,o+F0+a*L*.56+up*.045+up*b.u(0,.02),W-.014,.052,up=up,mat='lit',ch=.008,capch=.014,mid=False,wob=1.5,group='roof')
    p=F0+a*L*.24+up*.085; b.beam(p+H_(x0-.09,0,0),p+H_(x1+.09,0,0),.085,.055,up=up,mat='beam',capch=.014,group='roof')
    p=F0+a*L*.80+up*.055; b.beam(p+H_(x0-.09,0,0),p+H_(x1+.09,0,0),.085,.055,up=up,mat='beam',capch=.014,group='roof')
    q=F0+a*L*.42+up*.11; b.one(q+H_(.30,-.05,0),.3,'brick',group='weight'); b.one(q+H_(.95,-.05,.02),-.25,'burnt',group='weight')
    b.flag((x0+.07,1.42,zf+.12),1.12,(.62,0,-.78),size=(.40,.25),r=.021)
s_=lambda b:b.r(.012)
def yard(b):
    b.table((.93,0,.42)); b.mould((.86,.34,.40),.06); b.one((1.16,.34,.42),1.45,'pale'); b.lump((.70,.385,.51),.075,'loam')
    b.loam_heap((.80,0,1.05),.36,.29,.30); b.spade((.98,.12,1.00),(1.22,.66,.90)); b.stack((-1.04,0,1.04),2,2,3,top=5,yaw=.0)
def proxies():
    p=KB(3); ys=[-.1,.1,.45,.75,1.0,1.2,1.35,1.5]; p.lathe((C[0],0,C[1]),Y,[(y,prof(y)+.012) for y in ys]+[(1.5,.22),(1.76,.20),(1.77,.26),(2.05,.25),(2.05,.15)],14,'brick',group='px')
    d=H_(np.sin(MOUTH),0,np.cos(MOUTH)); u=H_(np.cos(MOUTH),0,-np.sin(MOUTH)); o=H_(C[0],0,C[1])+d*(prof(.2)+.21); x=np.linspace(0,np.pi,7); r=.285; w=Wall(o,u); p.slab(w,np.r_[[[-r,-.1],[r,-.1]],np.stack([r*np.cos(x),.36+r*np.sin(x)],1)],-.30,0,'brick',group='px')
    p.box((-1.04,.20,1.04),(.56,.42,.56),'brick',ch=0.,group='px'); return p.parts
if __name__=='__main__':
    b=build(); L=('brickworks',[(round(C[0]+np.sin(MOUTH)*1.32,2),round(C[1]+np.cos(MOUTH)*1.32,2),MOUTH+np.pi,'hammer','stokes the fire hole of the beehive kiln'),(.88,.05,0.,'hammer','fills the brick mould on the table')]);
    export(b,'brickworks',proxies(),('ring','core','arch','back','embers','lump','clod','tool','hoop','loose_','skid','mould'),'quick' in sys.argv); spots(*L)
