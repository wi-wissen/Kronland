"""The castle family: the same parts at every level, only more and larger. 1 unit = about 2.5 tiles."""
from .keep import *
from .keep import _chim
class CB(KB):
    def __init__(s,seed=1):
        super().__init__(seed); s.m.update(pale=M.log((168,112,62),(110,66,32),(208,154,96),(226,178,112),(170,116,60),(240,200,138)),burlap=M.sack((186,148,96),(126,88,50),(214,182,132)),curb=M.rubble(.115,.20,0.,jw=.0055),cob=M.sand((176,150,116),(122,98,72),(204,180,144)),glass=M.glass((255,206,104),(206,116,36)))
    def round_tower(s,c,r,y1,cone=.52,y0=0.,foot=.045,band=None,slits=(),key='ct',h=.06,mh=.055,m=7,n=10,rows=4,rh=.128,nb=9,tip=.13,gold=True,out=.040,over=.0,bottom=None,sl=(.030,.115),crown=True):
        """round tower with painted courses, battlements and tiled cone. slits = [(facet, height)]; bottom = height of a corbelled foot for turrets that hang on a wall"""
        c=np.asarray(c,float); c=H_(c[0],y0,c[2]); H=y1-y0
        s.__dict__.setdefault('tw',[]).append((c,r,H,out,h,cone,tip if gold else 0,bottom,foot,crown,over,n))
        with s.share(key):
            pr=[(0,r+foot),(.085,r+foot*.9),(.115,r),(H,r-.008)] if foot else [(0,r),(H,r)]
            if bottom: s.lathe(c-Y*bottom,Y,[(0,.012),(bottom*.45,r*.55),(bottom*.55,r*.62),(bottom,r+.004)],n,s.rows(0,2,nb),ph=np.pi/2+np.pi/n,group='ring',tw=True)
            s.drum(c,pr,max(2,round((H+foot)/rh)),nb,n)
            if band: s.ring(c+Y*(band-y0),r+.014,.040,n,nb+2,b=.009,depth=.03)
            W=s.drum_walls(c,r-.004,n); f=2*(r-.004)*np.tan(np.pi/n)
            for k,v in slits: s.slit(W[k],f/2,v,*sl,t=.018,proud=.012)
            if crown: R=s.crown(c+Y*H,r-.008,h=h,T=.042,mh=mh,m=m,n=n,nb=nb,out=out,flare=.055); y=y1+h*.75; rr=R-.040
            else: y=y1; rr=r-.004
            return s.cone(H_(c[0],y,c[2]),rr,cone,rows,n,nb,over=over if not crown else .012,tip=tip,gold=gold)
    def curtain(s,w,L,H,rows,T=.17,merl=.31,ph=.075,mh=.085,open=None,walk=True,ends=(0.,0.),size=(.17,.29),mw=.125):
        """curtain wall: coursed stones outside, painted rubble inside, wall walk, battlements"""
        hs=np.array([s.u(.92,1.08) for _ in range(rows)]); hs*=H/hs.sum(); s.stones(w,0,L,0,H,rows,hs=hs,size=size,proud=(.002,.013),gap=.005,depth=.006,**(open or {}))
        R=np.array([w.U,w.V,w.N]); s.box(w.at(L/2,H/2,-T/2),(L,H-.006,T-.012),'mortar',R=R,ch=0.,group='core',dens=.3); W2=Wall(w.at(L,0,-T),-w.U); s.slab(W2,[[0,0],[L,0],[L,H],[0,H]],-.002,.001,'curb',group='inner',dens=.55)
        s.slab(Wall(w.at(0,H,0),w.U,-w.N),[[0,.05],[L,.05],[L,T+.012],[0,T+.012]],-.022,.004,'grey',group='walk',dens=.6)
        l=L-sum(ends)-mw-.02; n=max(2,round(l/merl)); s.parapet(w,ends[0],L-ends[1],H,ph,.060,[(ends[0]+.01+mw/2+l*i/n,mw) for i in range(n+1)],mh=mh,seg=.27,proud=.022)
    def gate(s,w,u,sp,r,v0=0.,t=.052,planks=6,teeth=True,proud=.040,top=.10):
        """arched gate with plank doors and the teeth of a raised portcullis"""
        s.back(w,u-r-t-.02,u+r+t+.02,sp,sp+r+t+top); s.arch(w,u,sp,r,v0,t=t,n=9,jambs=3,proud=proud); s.door(w,u,v0,2*r,sp+r-v0,planks=planks,rec=.010)
        if teeth:
            for i in range(5): x=u+r*(-.72+.36*i); y1=sp+np.sqrt(max(r*r-(x-u)**2,0)); s.strip(w,(x,sp+r*.10),(x,y1),.016,.028,.014,'iron',ch=0.,mid=False,group='gate'); s.add(loft(s.m['iron2'],w.at(x,sp+r*.10+.002,.021),frame((0,-1,0)),[(0,rect(.017,.014)),(.028,rect(.002,.002))],0.,cap=(False,True),group='gate',lod2=False))
            s.strip(w,(u-r*.98,sp+r*.36),(u+r*.98,sp+r*.36),.016,.030,.010,'iron',ch=0.,mid=False,group='gate')
    def shaft(s,c,a,y0,y1,rows,wins=(),slits=(),quoin=.13,key='sh',size=(.15,.26),win=(.085,.17),sides=(0,1,2,3)):
        """square stone keep, half width a; wins = heights of arched windows, slits = [(u,height)]"""
        c=np.asarray(c,float); sq=[(c[0]-a,c[2]+a),(c[0]+a,c[2]+a),(c[0]+a,c[2]-a),(c[0]-a,c[2]-a)]; ww,wh=win; r=ww/2
        op={i:dict(rounds=[(a,v+wh/2-r,r+.030) for v in wins if i in sides],holes=[(a-r-.030,a+r+.030,v-wh/2-.03,v+wh/2-r) for v in wins if i in sides]) for i in range(4)}
        W=s.stone_poly(sq,y0,y1,rows,open=op,size=size,quoin=quoin,foot=0.); s.box((c[0],(y0+y1)/2,c[2]),(2*a-.012,y1-y0,2*a-.012),'mortar',ch=0.,group='core',dens=.3)
        for i,w in enumerate(W):
            for v in wins if i in sides else ():
                with s.share('shw',ww): s.window(w,a,v,ww,wh,arch=True,rec=-.004); s.arch(w,a,v+wh/2-r,r,v-wh/2,t=.034,n=3,jambs=1,proud=.020,flat=True); s.back(w,a-r-.07,a+r+.07,v-wh/2-.12,v+wh/2+.12,-.003)
            for u,v in slits:
                with s.share('shs'): s.slit(w,a+u,v,.030,.110,t=.022,proud=.013)
        return W
    def gallery(s,c,a,b,y0,H,bays=3,corb=True,roof=None):
        """timber hoarding round a square keep: a = half width of the wall, b = half width of the gallery; joists, planked bays, loopholes"""
        c=np.asarray(c,float); t=.050
        for k,(o,u) in enumerate(FOUR):
            w=Wall(c+o*b-u*b,u); L=2*b; e=.0015*(k%2)
            with s.share('gal',k%2):
                s.strip(w,(-.012-e,y0+t/2),(L+.012+e,y0+t/2),t,.014,.05,'beam',mid=False,capch=.006,group='gal'); s.strip(w,(-.016-e,y0+H-t*.42),(L+.016+e,y0+H-t*.42),t*.9,.018,.06,'board',mid=False,capch=.006,group='gal'); m=0
                for i in range(bays):
                    u0,u1=L*i/bays,L*(i+1)/bays; np_=3
                    for j in range(np_): x0,x1=u0+(u1-u0)*j/np_,u0+(u1-u0)*(j+1)/np_; s.slab(w,[[x0+.002,y0+t*.6],[x1-.002,y0+t*.6],[x1-.002,y0+H-t*.6],[x0+.002,y0+H-t*.6]],-.03,s.u(-.003,.003),'honey' if 0 else 'board',grain='v',group='gal').tone*=s.u(.92,1.12)
                    if i%2==bays//2%2: s.slab(w,[[(u0+u1)/2-.045,y0+H*.44],[(u0+u1)/2+.045,y0+H*.44],[(u0+u1)/2+.045,y0+H*.44+.040],[(u0+u1)/2-.045,y0+H*.44+.040]],0,.006,'slit',group='gal')
                for i in range(1,bays): s.strip(w,(L*i/bays,y0+t*.8),(L*i/bays,y0+H-t*.7),.040,.012,.04,'beam',mid=False,ch=.005,group='gal')
                if corb:
                    for i in range(bays+1): x=b-a+.05+(2*a-.10)*i/bays; s.beam(w.at(x,y0-.022,-(b-a)-.01),w.at(x,y0-.022,.012),.046,.046,mat='beam',capch=0.,mid=False,ch=0.,group='joist'); s.beam(w.at(x,y0-.125,-(b-a)-.004),w.at(x,y0-.035,-.030),.036,.036,up=w.U,mat='beam',ch=0.,mid=False,group='joist')
        for sx in (-1,1):
            for sz in (-1,1): p=c+H_(sx*(b-.010),0,sz*(b-.010)); s.beam(p+Y*(y0-.012),p+Y*(y0+H+.010),.056,.056,up=(1,0,0),mat='beam',mid=False,capch=.007,group='gal')
        s.box(c+Y*(y0+H*.30),(2*b-.03,.03,2*b-.03),'deck' if 0 else 'grey',ch=0.,group='floor',dens=.4)
    def storey(s,c,a,y0,y1,key='st',wins=(0.,),posts=(-.17,.17),win=(.090,.115),knobs=True,brace=.10,shut=False,arch=False,sides=(0,1,2,3),b=None):
        """half-timbered storey, half widths a (x) and b (z)"""
        c=np.asarray(c,float); b=a if b is None else b; sl,pl=.052,.044; v0,v1=y0+sl,y1-pl; vm=(v0+v1)/2; pr=.020
        for k,(o,u) in enumerate(FOUR):
            d,l=(b,a) if k%2==0 else (a,b); w=Wall(c+o*d-u*l,u); L=2*l; e=.0015*(k%2)
            with s.share('sto',key,k%2 if a==b else k):
                s.slab(w,[[0,y0],[L,y0],[L,y1],[0,y1]],-.03,0,'plaster',group='plaster',dens=.9); s.strip(w,(-.02-e,y0+sl/2),(L+.02+e,y0+sl/2),sl,pr+.010+e,.05,'board',mid=False,group='frame'); s.strip(w,(-.01-e,y1-pl/2),(L+.01+e,y1-pl/2),pl,pr+.002+e,.05,'beam',mid=False,group='frame')
                for q in posts: s.strip(w,(l+q,v0-.004),(l+q,v1+.004),.036,pr-.003,.04,mid=False,group='frame')
                if brace:
                    for sd in (-1,1): s.strip(w,(l+sd*(l-.03),v0-.002),(l+sd*(l-.03-brace),v1+.002),.030,pr-.009,.04,mid=False,ch=0.,group='frame')
                for q in wins:
                    if arch: s.window(w,l+q,vm,*win,arch=True,rec=.014); r=win[0]/2; tt=np.linspace(0,np.pi,6); y=vm+win[1]/2-r; s.slab(w,np.r_[[[l+q-r-.030,vm-win[1]/2-.012],[l+q+r+.030,vm-win[1]/2-.012]],np.stack([l+q+(r+.030)*np.cos(tt),y+(r+.034)*np.sin(tt)],1)],-.0,.014,'stone',puff=.1,group='arch')
                    else: s.window(w,l+q,vm,*win,shutters=shut)
        for sx in (-1,1):
            for sz in (-1,1):
                p=c+H_(sx*(a+pr-.030),0,sz*(b+pr-.030)); s.beam(p+Y*(v0-.004),p+Y*(v1+.006),.066,.066,up=(1,0,0),mat='beam',mid=False,group='frame')
                if knobs:
                    with s.share('knob'): s.box(c+H_(sx*(a+.006),y0+sl/2,sz*(b+.006)),(.094,.078,.094),'honey',ch=.016,puff=.14,jit=.002,group='knob')
    def main_roof(s,c,a,y,H,over=.07,rows=5,tw=.18,flag=.5,hip=.054,size=(.36,.23),to=(.80,0,-.60),cap=True):
        """hip roof of the keep with iron cap and flag; flag = length of the pole above the tip"""
        c=np.asarray(c,float); s.tower_roof(c+Y*y,a,H,over=over,rows=rows,tw=tw,th=.022,wild=1.6,finial=0,hip=hip,hseg=.21); t=y+H; s.beam(c+Y*(t-.055),c+Y*(t+.026),.092,.092,up=(0,0,1),mat='iron',ch=.012,capch=.012,mid=False,taper=.72,group='strap'); s.flag(c+Y*(t+.008),flag-.038,to,size=size,r=.0165)
    def stack(s,x,z,y0,y1,size=.115,rows=4):
        """chimney whose mouth lies where the game lets the smoke rise"""
        _chim(s,(x,y0,z),size,y1-y0,rows)
    def smoke(s,H,k=2.4887): """model position of the smoke for a castle of height H (units)"""; return .15*2.5/k,.85*H,.10*2.5/k

    def far_towers(s,p,n=8,cones=True):
        """far level: plain drums, crowns and cones in place of the round towers of s, painted from the fine model; p = builder that collects them"""
        L=lambda c,pr,n,ph,m='stone',cap=False:p.add(loft(p.m[m],(0,0,0),frame(Y),[(c[1]+y,ngon(n,r_/np.cos(np.pi/n),ph)) for y,r_ in pr],0.,round=True,cap=(False,cap),warp=lambda V:V+H_(c[0],0,c[2]))) 
        for c,r,H,out,h,cone,tip,bottom,foot,crown,over,_ in s.tw:
            ph=np.pi/2+np.pi/n; i=.006; R=r+out if crown else r; q=[(-bottom,.012),(0,r+i)] if bottom else [(0,r+foot+i),(.115,r+i)] if foot else [(0,r+i)]
            if crown: L(c,q+[(H-.05,r+i),(H,R),(H+h,R)],n,ph,cap=True)
            else: L(c,q+[(H,r+i)],n,ph)
            if not cones: continue
            y=H+(h*.75 if crown else 0); rr=R-.040 if crown else r-.004; ov=.012 if crown else over; y0=y-cone*ov/rr*.5; L(c,[(y0,rr+ov+.012),(y+cone,.010)],n,ph,'cone')

    def hall(s,c,a,b,y0,y1,tan=1.0,over=.055,rows=3,tw=.15,wins=(-.17,.17),posts=(0.,),plinth=.13,sides='SEW'):
        """timbered hall with a gable roof, ridge along x; half widths a (x), b (z); plinth of painted stone, plaster above"""
        c=np.asarray(c,float); W=dict(S=Wall(c+H_(-a,0,b),(1,0,0)),E=Wall(c+H_(a,0,b),(0,0,-1)),N=Wall(c+H_(a,0,-b),(-1,0,0)),W=Wall(c+H_(-a,0,-b),(0,0,1))); v0=y0+plinth; H=b*tan
        for n in sides:
            w=W[n]; L=2*a if n in 'SN' else 2*b; s.slab(w,[[0,y0],[L,y0],[L,v0+.01],[0,v0+.01]],-.03,.012,'curb',group='pstone'); s.slab(w,[[0,v0],[L,v0],[L,y1],[0,y1]],-.03,0,'plaster',group='plaster'); s.strip(w,(-.02,v0+.02),(L+.02,v0+.02),.044,.028+(.002 if n in 'EW' else 0),.05,'board',mid=False,group='frame'); s.strip(w,(-.01,y1-.018),(L+.01,y1-.018),.040,.022,.05,'beam',mid=False,group='frame')
            if n in 'EW':
                t=lambda u:y1+(b-abs(u-b))*tan-.012; s.slab(w,[[0,y1-.01],[L,y1-.01],[b,t(b)]],-.03,0,'plaster',group='plaster'); s.strip(w,(b,y1-.004),(b,t(b)-.01),.034,.016,mid=False,group='frame')
                for sd in (-1,1): s.strip(w,(b+sd*b*.62,y1-.004),(b+sd*.02,y1+b*.55*tan),.028,.012,mid=False,ch=0.,group='frame')
                s.window(w,b,(v0+y1)/2+.01,.080,.105,shutters=False)
            else:
                for q in posts: s.strip(w,(a+q,v0),(a+q,y1),.036,.018,mid=False,group='frame')
                for sd in (-1,1): s.strip(w,(a+sd*(a-.03),v0+.03),(a+sd*(a-.12),y1-.02),.028,.012,mid=False,ch=0.,group='frame')
                for q in wins: s.window(w,a+q,(v0+y1)/2+.01,.085,.110,shutters=False)
        for sx in (-1,1):
            for sz in (-1,1): p=c+H_(sx*(a-.012),0,sz*(b-.012)); s.beam(p+Y*v0,p+Y*y1,.060,.060,up=(1,0,0),mat='beam',mid=False,group='frame')
        co=1/np.hypot(1,tan); si=tan*co; tl=b/co; ov=over/co; g0,g1=-a-.050,a+.050; s.halls=getattr(s,'halls',[])+[(c,a,b,y1,tan,over)]
        for S,T,sz in ((H_(1,0,0),H_(0,si,-co),1),(H_(-1,0,0),H_(0,si,co),-1)): s.tiles(c+H_(0,y1,sz*b),S,T,t1=tl-.010,rows=rows,tw=tw,s0=g0+.008,s1=g1-.008,over=ov,th=.021,wild=1.6,lap=1.24,gap=.003); s.deck(c+H_(0,y1,sz*b),S,T,[[g0+.012,-ov+.012],[g1-.012,-ov+.012],[g1-.012,tl],[g0+.012,tl]],1)
        s.m['ridgewood']=s.m['ridge']; s.ridge_beam(c+H_(g0-.012,y1+H+.018,0),c+H_(g1+.012,y1+H+.018,0),w=.070,h=.058,n=2,knobs=(.092,.092))
        for x,o in ((g0,-1),(g1,1)):
            for sz in (-1,1): s.barge(c+H_(x,y1+H,0),c+H_(x,y1-(over+.01)*tan,sz*(b+over+.01)),(o,0,0),w=.058,T=.036,lift=.018)
    def far_halls(s,p):
        for c,a,b,y,tan,ov in getattr(s,'halls',[]):
            co=1/np.hypot(1,tan)
            for sz in (-1,1): S=H_(sz,0,0); T=H_(0,tan*co,-sz*co); p.slab(Wall(c+H_(0,y,sz*b),S,T),[[-a-.04,-ov/co],[a+.04,-ov/co],[a+.04,b/co],[-a-.04,b/co]],0,.026,'tile')
            p.box(c+H_(0,y+b*tan+.020,0),(2*a+.10,.060,.062),'board',ch=0)
    def palisade(s,a,b,H=.36,r=.043,rail=.24):
        """pointed stakes from a to b with a rail on both sides; a, b = points on the ground"""
        a,b=np.asarray(a,float),np.asarray(b,float); L=np.linalg.norm(b-a); d=(b-a)/L; o=np.cross(d,Y); n=max(2,round(L/(2*r*.98))); s.pal=getattr(s,'pal',[])+[(a,d,L,H)]
        for i in range(n):
            p=a+d*L*(i+.5)/n
            with s.share('stake',i%5): h=H*s.u(.90,1.10); q=ngon(5,1.,s.u(0,1)); s.add(loft(s.mat('pale'),p,frame(Y),[(0,q*r),(h-.085,q*r*.95),(h,q*r*.10)],0.,round=False,cap=(False,False),group='stake')).info.update(ax=Y,w=2*r)
        for e in (-1,1): s.beam(a+o*e*(r+.004)+Y*rail,b+o*e*(r+.004)+Y*rail,.024,.040,mat='board',mid=False,ch=0.,group='rail')
    def far_pal(s,p,m=.16):
        """far level of the palisade: a board wall with a jagged top"""
        for a,d,L,H in s.pal:
            k=max(1,round(L/m)); u=L/k
            for w in (Wall(a,d),Wall(a+d*L,-d)):
                p.slab(w,[[0,0],[L,0],[L,H-.06],[0,H-.06]],0,.034,'log')
                for i in range(k): p.slab(w,[[u*i+.004,H-.06],[u*(i+1)-.004,H-.06],[u*(i+.5),H]],0,.02,'log')
    def crenels(s,c,a,y,h=.09,mh=.10,T=.075,m=3,mw=.13,floor=True):
        """battlements on a square keep"""
        c=np.asarray(c,float)
        for k,(o,u) in enumerate(FOUR):
            w=Wall(c+o*a-u*a,u); L=2*a; ms=[(mw/2+(L-mw)*i/(m),mw) for i in range(m+1)]
            with s.share('cren',k%2,m):
                if k%2: s.parapet(w,T,L-T,y,h,T,ms[1:-1],mh=mh)
                else: s.parapet(w,0,L,y,h,T,ms,mh=mh)
        if floor:
            n=4; l=a-T+.01
            for i in range(n): s.beam(c+H_(-l,y+.004,-l+2*l*(i+.5)/n),c+H_(l,y+.004,-l+2*l*(i+.5)/n),2*l/n-.004,.03,mat='grey',ch=0.,mid=False,group='floor')
    def paving(s,x0,x1,z,w=.30,n=(3,2,2)):
        """a few loose flat stones on the grass in front of a gate"""
        for i,m in enumerate(n):
            for j in range(m): q=s.u(.085,.12); s.box((x0+(x1-x0)*(i+.5)/len(n)+s.r(.01),.012,z+w*((j+.5)/m-.5)+s.r(.02)),(q,.024,q*s.u(.8,1.1)),'stone',ch=0.,capch=(0.,.009),jit=.010,puff=.2,group='foot')
def pyr(p,c,a,H,ov):
    """hip roof of the far level"""
    o=a+ov; p.add(loft(p.m['tile'],c-Y*(H*ov/a-.040),frame(Y),[(0,rect(2*o,2*o)),(H*(1+ov/a)-.02,rect(.05,.05))],0.,cap=(False,False)))
DEPTH=.0405                                                                  # 0.1 tile of footing below the ground
FAR=('stone','door','arch','core','slit','win','butt','nail','foot','gate','inner','walk','joist','drum','cone','ring','tile','deck','ridge','stake','rail','leafs','prop','hay')
MID=('stone','core','nail','inner','drum','ring','stake','rail','joist','deck')
def make(name,mat,b,proxies,skip=lambda T,n:False,far_drop=FAR,mid_drop=MID,quick=False):
    """fine model, lod1 (own texture of 512, plain walls and drums, tiles and windows as they are) and lod2 (own texture of 256); proxies(b,p,level) adds the plain shapes to p"""
    from . import far
    def keep(l,drop): return lambda q:q.group not in drop and not (l==2 and q.__dict__.get('tm'))
    P=[]
    for l in (1,2): p=CB(3); proxies(b,p,l); rooted(p,DEPTH); P.append(p)
    far.window_slabs(b.parts,P[1],b.m['glass'],'plaster',shut=1.0,skip=skip); far.export(b,0.,name,mat,P[1].parts,keep(2,far_drop),quick=quick,tiles=(5,1.05),mid=(P[0].parts,keep(1,mid_drop)))
