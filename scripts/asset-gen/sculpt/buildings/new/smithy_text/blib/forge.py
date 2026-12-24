"""Smith's parts: hearth bowl with embers, tapered chimneys of real blocks, flames, bellows, anvils, tools, sword rack, iron roof patches."""
import numpy as np
from .lab import *
from .works import FB
from . import mats as M
ZX=np.array([[0,1.,0],[0,0,1.],[1.,0,0]])                                      # plan polygons (z,x) lofted upwards
class SB(LB,FB):
    def __init__(s,seed=1):
        super().__init__(seed); s.lights=[]; W=M.wood
        s.m.update(tile=M.slate(),deck=M.flat((34,28,28)),plate=M.plate(),soot=M.soot(),embers=M.embers(),hotcoal=M.lava(),flame=M.flame(),leather=M.leather(),forged=M.forged(),water=M.water(),blade=M.forged((168,168,172),(238,236,230),(104,104,112),.5),
            stone=M.stone(((138,126,114),(122,111,102),(152,139,124),(130,117,106)),(202,186,164),(70,61,55)),sooty=M.stone(((104,92,82),(92,81,74),(116,102,90),(98,86,77)),(168,150,130),(50,42,38)),
            cap=M.stone(((160,147,130),(148,135,120),(170,155,137)),(218,203,180),(90,78,69)),glowiron=M.flame((255,240,150),(255,150,40),(120,60,44)),brass=M.bronze(),plank=M.worn(W((112,72,42),(70,42,23),(176,126,80)),k=.45,lo=.55),
            beam=M.worn(W((124,72,34),(78,42,18),(202,136,74))),coal=M.coal((44,41,44),(104,98,98)))
        s.m['stone'].st=.74; s.m['sooty'].st=.74; s.m['cap'].st=.7
        for k in ('beam','plank'): s.m[k].st=.86; s.m[k].cav=M.A(.56,.42,.34)
    def barge(s,top,foot,out,w=.074,T=.040,lift=.018,mat='beam',**k):
        top,foot=np.asarray(top,float),np.asarray(foot,float); a=N(foot-top); up=N(Y-a*(a@Y)); return s.beam(top+up*lift,foot+up*lift,w,T,up=out,mat=mat,capch=.007,mid=False,group='barge')
    # ---- masonry of free blocks
    def blk(s,q0,q1,y0,y1,mat='stone',cc=.009,**k):
        """block between two plan polygons [(x,z)...] at the heights y0 and y1"""
        q0,q1=[np.asarray(q,float)[:,::-1] for q in (q0,q1)]; a=(q0[:,0]*np.roll(q0[:,1],-1)-q0[:,1]*np.roll(q0[:,0],-1)).sum()
        if a<0: q0,q1=q0[::-1],q1[::-1]
        f=min(cc/(y1-y0),.4); q0,q1=q0+(q1-q0)*f,q1+(q0-q1)*f                     # bevel stays in the slope of the face
        return s.add(loft(s.mat(mat),(0,0,0),ZX,[(y0,q0),(y1,q1)],0.,capch=(cc,cc),puff=.14,**{'group':'blk','dens0':.8,**k}))
    def course(s,c0,h0,c1,h1,y0,y1,t=.09,n=(2,2),turn_=0,mat='stone',jit=.004,gap=.0035,skip=(),only=None):
        """one square ring of blocks that tapers from half size h0 round c0 to h1 round c1 (plan x,z); joints swap from ring to ring"""
        for i in range(4):
            if i in skip: continue
            g=i*np.pi/2; e=np.array([np.sin(g),np.cos(g)]).round(); f=np.array([e[1],-e[0]]); m=n[i%2]; ws=np.array([s.u(.75,1.25) for _ in range(m)]); cut=np.r_[0,np.cumsum(ws/ws.sum())]; Q=[]
            for c,h in ((c0,h0),(c1,h1)):
                c=np.asarray(c,float); he=abs(e@np.asarray(h)); hf=abs(f@np.asarray(h)); a,b=(-hf+(t if turn_ else 0),hf-(0 if turn_ else t)); Q.append([(c,he,a+(b-a)*x,a+(b-a)*y) for x,y in zip(cut[:-1],cut[1:])])
            for (c,he,a,b),(c_,he_,a_,b_) in zip(*Q):
                p=s.u(-.002,.008); j=s.r(jit); F=lambda c,he,a,b:[c+e*(he+p)+f*(a+gap),c+e*(he+p)+f*(b-gap),c+e*(he-t)+f*(b-gap),c+e*(he-t)+f*(a+gap)]; s.blk(F(c,he,a,b),F(c_,he_,a_,b_),y0+gap*.6,y1-gap*.6,mat)
    def round_course(s,c,r0,r1,y0,y1,n=10,t=.07,ph=0.,open=None,mat='stone',c1=None,gap=.006,seg=1,cc=.009):
        """ring of wedge blocks; open = (direction, half angle) left free. Angles from +z towards +x"""
        c1=c if c1 is None else c1; ws=np.array([s.u(.82,1.2) for _ in range(n)]); A=ph+np.r_[0,np.cumsum(ws/ws.sum())]*2*np.pi; pc=lambda c,a,r:np.array([c[0]+r*np.sin(a),c[1]+r*np.cos(a)])
        for a,b in zip(A[:-1],A[1:]):
            iv=[(a,b)]
            if open:
                d,o=open; m=(a+b)/2; k=np.round((m-d)/(2*np.pi))*2*np.pi; lo,hi=d+k-o,d+k+o; iv=[(x,y) for x,y in ((a,min(b,lo)),(max(a,hi),b)) if y-x>.10]
            for x,y in iv:
                p=s.u(-.002,.007); g=gap/2/r0; F=lambda c,r:[pc(c,x+g,r+p),*([pc(c,(x+y)/2,(r+p)*1.02)] if y-x>.5 or seg>1 else []),pc(c,y-g,r+p),pc(c,y-g,r-t),pc(c,x+g,r-t)]; s.blk(F(c,r0),F(c1,r1),y0+.002+s.u(0,.002),y1-.002+s.r(.002),mat,cc=cc)
    def node(s,name,i0,pos,to,extras):
        """everything added since part i0 becomes a node of its own: origin pos, local x towards 'to' (horizontal), y up; extras tell the game how it moves"""
        s.__dict__.setdefault('nodes',{})[name]=dict(pos=np.asarray(pos,float),yaw=float(np.arctan2(-to[2],to[0])),extras=extras)
        for p in s.parts[i0:]: p.move=True; p.node=name
    def flames(s,c,h=.16,r=.045,lean=(0,0),n=5):
        """one tongue of fire, twisted"""
        c=np.asarray(c,float); ph=s.u(0,6.28); L=[(0,.72),(.16,1.),(.38,.86),(.64,.50),(.84,.22),(1.,.03)]; w=lambda V:V+np.stack([np.sin((V[...,1]-c[1])/h*3.6+ph)*.22*r*2*((V[...,1]-c[1])/h)+lean[0]*((V[...,1]-c[1])/h)**1.5,0*V[...,0],np.cos((V[...,1]-c[1])/h*3.6+ph)*.22*r*2*((V[...,1]-c[1])/h)+lean[1]*((V[...,1]-c[1])/h)**1.5],-1)
        return s.add(loft(s.mat('flame'),c,frame(Y),[(x*h,ngon(n,r*k,ph)*[1.,.8]) for x,k in L],round=True,cap=(False,True),warp=w,group='flame',thin=(1,),dens=.9))
    def bed(s,c,r,h=.05,n=12,lumps=14,hot=.45,rx=1.):
        """heap of glowing coal"""
        c=np.asarray(c,float); s.lathe(c,Y,[(0,r),(h*.45,r*.72),(h*.85,r*.36),(h,.004)],n,'embers',group='embers',dens=1.2,info=dict(r=r))
        for p in s.parts[-1:]: p.info['r']=r
        for i in range(lumps):
            a=i*2.39996+s.r(.3); k=np.sqrt((i+.7)/lumps)*.93; q=c+[np.sin(a)*r*k,h*(1-k**1.5)+.006,np.cos(a)*r*k]; s.lump(q,s.u(.018,.030),'coal' if s.u(0,1)>hot and k>.45 else 'hotcoal',group='lump')
    # ---- smithing gear
    def anvil(s,c,yaw=0.,L=.27,stump=(.085,.15),hot=True,hammer=False,off=(0,0,0)):
        """horned anvil on a tree stump; c on the ground, horn towards yaw (from +x to +z); off moves the stump under it"""
        c=np.asarray(c,float); r,h=stump; w=c+np.asarray(off,float); s.log(w-Y*.02,w+Y*h,r,9,0,mid=False); s.lathe(w+Y*h*.40,Y,[(0,r*.98),(0,r*1.13),(.022,r*1.13),(.022,r*.98)],12,'iron',group='band',lod2=False)
        R=rotY(yaw); k=L/.27; b=c+Y*(h-.004); RR=np.array([Y,R[2],R[0]]); f=lambda w,d,o=0:rect(d*k,w*k)+[0,o*k]; s.add(loft(s.mat('forged'),b,RR,[(0,f(.125,.095)),(.022*k,f(.120,.090)),(.040*k,f(.070,.050)),(.062*k,f(.070,.050)),(.082*k,f(.13,.066))],.004,capch=(0,0),group='anvil',cap=(False,False)))
        t=b+Y*.100*k; A=np.array([R[0],np.cross(Y,R[0]),Y]); g=lambda w,h_,o=0:rect(w*k,h_*k)+[0,o*k]; s.add(loft(s.mat('forged'),t-R[0]*.105*k,A,[(0,g(.060,.030,.006)),(.05*k,g(.074,.046)),(.165*k,g(.074,.046))],.006*k,capch=(.004,.004),group='anvil',dens=1.2))
        q=ngon(8,1,np.pi/8); s.add(loft(s.mat('forged'),t+R[0]*.058*k,A,[(0,q*[.036*k,.022*k]),(.04*k,q*[.031*k,.020*k]+[0,.003*k]),(.075*k,q*[.018*k,.013*k]+[0,.011*k]),(.100*k,q*[.004*k,.004*k]+[0,.020*k])],round=True,cap=(False,True),group='anvil',dens=1.2)); top=t+Y*.023*k
        if hot: d=N(R[0]*.55+R[2]*.8); p=s.beam(top+Y*.008+d*.045*k-R[0]*.03*k,top+Y*.010-d*.15*k-R[0]*.03*k,.022,.015,mat='glowiron',ch=.002,mid=False,group='hot'); s.lights.append((top+Y*.05,.10,(255,120,30)))
        if hammer: s.hammer(top+Y*.022-R[0]*.045*k,N(R[2]+R[0]*.3),R[0],.15)
        return top
    def hammer(s,c,d,ax,L=.17,k=1.):
        """head at c lying along ax, handle runs along d"""
        c=np.asarray(c,float); d=N(d); ax=N(ax); s.beam(c-d*.016,c+d*L,.015*k,.015*k,up=ax,mat='honey',mid=False,ch=.003,group='tool'); s.beam(c-ax*.034*k,c+ax*.034*k,.032*k,.032*k,up=d,mat='forged',mid=False,ch=.005,capch=.004,group='tool')
    def tongs(s,top,w,L=.19):
        """tongs hanging from 'top' on wall plane w"""
        top=np.asarray(top,float); U,V=w.U,-w.V; j=top+V*L*.68
        for sd in (-1,1): s.beam(top+U*sd*.026,j-U*sd*.004,.011,.011,up=w.N,mat='iron',ch=0.,mid=False,group='tool'); s.beam(j-U*sd*.002,j+V*L*.17+U*sd*-.026,.013,.013,up=w.N,mat='iron',ch=0.,mid=False,group='tool'); s.beam(j+V*L*.16-U*sd*.026,j+V*L*.32-U*sd*.004,.013,.013,up=w.N,mat='iron',ch=0.,mid=False,group='tool')
    def horseshoe(s,w,u,v,r=.09,t=.030,T=.022,mat='iron2',n=7,down=False,**k):
        """open end up (luck stays in); thick iron with nail holes, lies on wall w"""
        a=np.linspace(-np.pi*.5-2.35,-np.pi*.5+2.35,n+1); sg=-1 if down else 1
        for i in range(n):
            x,y=a[i],a[i+1]; f=lambda q,l:[u+l*np.cos(q)*.88,v+sg*l*np.sin(q)]; o=.4*(i in (0,n-1)); s.slab(w,[f(x,r),f(y,r),f(y,r-t*(1.1-.2*abs(i-(n-1)/2)/n)),f(x,r-t*(1.1-.2*abs(i-(n-1)/2)/n))],-.004,T,mat,capch=.004,group='shoe',**k)
    def sword(s,hilt,d,face,L=.27,w=.030):
        """sword: hilt = cross guard, d = towards the point, face = normal of the flat of the blade"""
        h=np.asarray(hilt,float); d=N(d); f=N(face); u=np.cross(f,d); R=np.array([d,u,f]); s.add(loft(s.mat('blade'),h,R,[(0,np.array([[-w/2,0],[0,-.006],[w/2,0],[0,.006]])),(L*.84,np.array([[-w*.42,0],[0,-.005],[w*.42,0],[0,.005]])),(L,np.array([[-.001,0],[0,-.001],[.001,0],[0,.001]]))],0.,cap=(False,False),group='sword',dens=1.2))
        s.beam(h-u*.042,h+u*.042,.014,.016,up=f,mat='brass',ch=.003,mid=False,group='sword'); s.beam(h,h-d*.062,.013,.013,up=f,mat='leather',ch=.002,mid=False,group='sword'); s.lathe(h-d*.058,-d,[(0,.006),(.007,.013),(.016,.011),(.019,.002)],6,'brass',group='sword',lod2=False)
    def round_shield(s,c,n,r=.085,mat='shutter',k=9):
        c=np.asarray(c,float); n=N(n); s.lathe(c,n,[(0,r*.97),(.012,r),(.022,r*.97),(.022,r*.82),(.016,r*.81)],k,'iron2',group='shield'); s.lathe(c+n*.014,n,[(0,r*.83),(.010,r*.45),(.013,.004)],k,mat,group='shield',round=True); s.lathe(c+n*.018,n,[(0,r*.34),(.014,r*.25),(.022,.003)],7,'brass',group='shield')
    def bellows(s,nose,tail,W=.27,H=.20,lift=.05,y=.12):
        """great bellows: nose = nozzle tip, tail = middle of the wide end, both at the height of the lower board; pleats open towards the tail"""
        a,b=np.asarray(nose,float),np.asarray(tail,float); d=N(b-a); L=np.linalg.norm(b-a); q=np.cross(d,Y); q=N(q); nz=L*.24; o=a+d*nz; l=L-nz; w=W/2
        P=np.array([[0,.030],[l*.22,w*.66],[l*.52,w*.99],[l*.80,w*.90],[l*.97,w*.48],[l,0.],[l*.97,-w*.48],[l*.80,-w*.90],[l*.52,-w*.99],[l*.22,-w*.66],[0,-.030]]); cen=P.mean(0)
        S=np.array([Y,d,np.cross(Y,d)]); sg=1
        area2=(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1)).sum(); P=P if area2>0 else P[::-1]; t=.024
        def fan(V):                                                          # heights open like a book from the nose
            x=np.clip((V-o)@d/l,0,1); y=(V-o)@Y; k=np.where(y>t,.16+.84*x**.8,1.); return V+Y*((np.where(y>t,t+(y-t)*k,y))-y)[...,None]+Y*(np.where(y>H,0,0))[...,None]
        zz=[(0,1.0),(.0,.965)]; s.add(loft(s.mat('board'),o,S,[(0,P),(t,P)],0.,capch=(.004,.004),group='bellows'))
        k=3; R_=[(-.024,.93),(t,.95)]; i0=len(s.parts)               # the lid with the leather swings round the nozzle; its hem reaches into the lower board

        for i in range(k): R_+=[(t+(H-2*t)*(i+.5)/k,.99),(t+(H-2*t)*(i+1)/k,.86 if i<k-1 else .95)]
        s.add(loft(s.mat('leather'),o,S,[(x,cen+(P-cen)*f) for x,f in R_],0.,cap=(False,False),warp=fan,group='bellows',dens=1.1)); s.add(loft(s.mat('honey'),o,S,[(H-t,P),(H,P)],0.,capch=(.004,.006),warp=fan,group='bellows',puff=.05,dens=1.1))
        tp=lambda x:fan((o+d*l*x+Y*H)[None])[0]
        s.beam(tp(.08)+Y*.008,tp(.97)+Y*.008,.042,.022,mat='beam',capch=.004,mid=False,group='bellows'); s.strap(tp(.30)+Y*.004,d,W*.80,.012,.024); s.strap(tp(.70)+Y*.004,d,W*1.0-.03,.012,.024); s.node('bellows',i0,o+Y*t,d,dict(swing=dict(axis=dict(x=0,y=0,z=1),angle=.08,speed=2.6,when='work')))
        s.lathe(o+Y*H*.16,-d,[(-.02,.040),(.012,.038),(nz*.5,.024),(nz,.018),(nz,.010)],8,'iron',group='bellows'); s.lathe(o+Y*H*.16,-d,[(-.012,.046),(.014,.044)],8,'brass',group='bellows')
        for x in (.18,.80):                                                    # trestle
            m=o+d*l*x; 
            for sd in (-1,1): s.beam(m+q*sd*w*.55*[1,1,1]-Y*(y+.05),m+q*sd*w*.42,.036,.036,up=d,mat='beam',mid=False,ch=0.,group='bellows')
            s.beam(m-q*w*.66-Y*.018,m+q*w*.66-Y*.018,.036,.036,up=Y,mat='beam',mid=False,ch=0.,group='bellows')
        return tp(.90)+Y*.018
    def patch(s,O,S,T,a,b,w,h,rot=0.,lift=.052,rivets=True,mat='plate'):
        """iron plate nailed on a roof slope at (a along the eaves, b up the slope)"""
        S,T=N(S),N(T); n=np.cross(S,T); c,z=np.cos(rot),np.sin(rot); u,v=S*c+T*z,T*c-S*z; m=np.asarray(O,float)+S*a+T*b+n*lift; j=.006; q=np.array([[-w/2,-h/2],[w/2,-h/2],[w/2,h/2],[-w/2,h/2]])+(s.rng.random((4,2))-.5)*2*j
        s.add(loft(s.mat(mat),m,np.array([n,u,v]),[(-.03,q),(.013,q)],0.,capch=(0,.005),cap=(False,True),puff=.05,group='patch',dens=1.2))
        if rivets:
            for x in (-1,1):
                for y in (-1,1): s.lathe(m+u*x*(w/2-.018)+v*y*(h/2-.018)+n*.010,n,[(0,.0105),(.007,.004)],4,'iron2',cap=(False,True),group='nail',lod2=False,lod1=False)
    def slope(s,p0,p1,q0,q1,rows,tw=.13,over=0.,back=True,**k):
        """slate slope with its eaves from p0 to p1 (seen from outside left to right) and its ridge from q0 to q1 (same length and direction)"""
        p0,p1,q0=[np.asarray(x,float) for x in (p0,p1,q0)]; S=N(p1-p0); L=np.linalg.norm(p1-p0); T=q0-p0; T=T-S*(T@S); t1=np.linalg.norm(T); T=T/t1; s.tiles(p0,S,T,t1=t1,rows=rows,tw=tw,s0=0,s1=L,over=over,th=.024,**{**dict(wild=2.1,lap=1.24,gap=.004),**k}); s.deck(p0,S,T,[[.012,.012-over],[L-.012,.012-over],[L-.012,t1],[.012,t1]],4); return p0,S,T,L,t1
    def swag(s,i0,x0,x1,yr,ye,sag,ends=.0,kick=.0,ax=0):
        """sagging roof: middle of the ridge sinks, eaves a little less, ends sweep up"""
        def f(V):
            t=np.clip((V[...,ax]-x0)/(x1-x0),-.05,1.05); k=np.clip((V[...,1]-ye)/(yr-ye),-.2,1.1); o=V.copy(); o[...,1]+=-sag*np.sin(np.clip(t,0,1)*np.pi)**1.3*(.30+.70*k)+ends*np.abs(2*t-1)**3*(.35+.65*k); o[...,1]+=kick*np.clip(1-k*2.2,0,1.5)**2; return o
        s.settle(f,s.parts[i0:]); return f
    # ---- work places (sizes in tiles, measured on the hammer clip of the smith at 0.81 tiles height)
    def work_anvil(s,x,z,yaw,K,stump=.150,L=.40,top=.294):
        """anvil that fits a smith standing at (x,z) and facing yaw (0 = +z, towards +x): the face middle lies where his hammer lands,
        the glowing bar where his tongs hold the iron. K = tiles per model unit"""
        F=np.array([np.sin(yaw),0,np.cos(yaw)]); X=np.array([np.cos(yaw),0,-np.sin(yaw)]); at=lambda a,y,f:np.array([x,0,z])+(X*a+F*f)/K+Y*y/K; k=L/K/.27
        s.anvil(at(-.012,0,.215),np.pi+yaw,L/K,(stump/K,top/K+.004-.123*k),hot=False,off=F*(.075/K)); h=top/K
        s.beam(at(.060,top+.011,.172),at(-.170,top+.011,.200),.046/K,.024/K,mat='glowiron',ch=.0015,mid=False,wob=0,group='hot'); s.lights.append((at(-.04,top+.09,.19),.11,(255,120,30))); s.fx('sparks',at(-.03,top+.03,.20),.1); return at
    def fx(s,kind,p,size,when='work'):
        """place for a particle effect of the game (model units, size in tiles)"""
        s.__dict__.setdefault('effects',[]).append((kind,np.asarray(p,float),size,when))
    def grindstone(s,c,r=.135,t=.062,hub=.235):
        """big round grindstone between two posts, its disc facing -z, with crank and drip trough"""
        c=np.asarray(c,float); m=c+Y*hub; w=t/2+.036
        s.lathe(m-[0,0,-t/2],-np.array([0,0,1.]),[(0,.02),(0,r*.96),(.008,r),(t-.008,r),(t,r*.96),(t,r*.42),(t-.008,r*.38),(t-.008,.012)],16,'cap',group='grind',ph=.1,round=True)
        for sd in (-1,1):
            z=sd*w
            for sx in (-1,1): s.beam(c+[sx*r*.98,-.05,z],m+[sx*.012,.022,z],.040,.036,up=(0,0,1),mat='beam',mid=False,capch=.005,group='post')
        s.beam(c+[-r*1.05,.075,0],c+[r*1.05,.075,0],t+.05,.050,mat='board',capch=.006,mid=False,group='trough')
        s.shaft(m+[0,0,w+.02],m-[0,0,w+.035],.015); a=m-[0,0,w+.030]; e=a+[.070,-.045,0]; s.beam(a,e,.020,.018,up=(0,0,1),mat='iron',ch=0.,mid=False,group='lever'); s.beam(e+[0,0,.01],e-[0,0,.045],.026,.024,mat='honey',capch=.004,mid=False,group='lever')
    def arms(s,w,u,v,r=.115,L=.32,mat='shutter',swords=True,ang=.72):
        """round shield on a wall over two crossed swords, points down"""
        if swords:
            for sd in (-1,1): d=N(w.U*sd*np.sin(ang)-w.V*np.cos(ang)); s.sword(w.at(u,v,.012+.006*(sd>0))-d*L*.52,d,w.N,L,.036)
        s.round_shield(w.at(u,v,.020),w.N,r,mat)
