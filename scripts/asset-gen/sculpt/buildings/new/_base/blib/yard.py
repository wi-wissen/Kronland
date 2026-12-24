"""Timber yard parts: open sheds, plank walls, logs, board stacks, saws, wheels, benches, sawdust. YB = B with these methods."""
import numpy as np
from .parts import *
from . import mats as M
def rotY(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,-s],[0,1,0],[s,0,c]])           # rows: along, up, across
class YB(B):
    def __init__(s,seed=1):
        super().__init__(seed); W=M.wood
        s.m.update(log=M.log(),steel=M.steel(),dust=M.dust(),sawn=M.wood((206,152,84),(158,104,46),(238,196,128),wear=.5),
            beam=M.worn(W((128,78,37),(86,49,20),(196,134,76))),board=M.worn(W((140,90,46),(94,57,26),(204,146,88))),plank=M.worn(W((136,88,48),(92,56,27),(196,142,90)),k=.55,lo=.52),grey=M.worn(W((146,104,64),(102,68,38),(206,162,112))),honey=W((190,134,68),(140,88,38),(236,188,112),wear=.6),ridge=M.worn(W((160,92,44),(112,56,24),(214,144,84),wear=.8),(206,140,84),.5),
            tile=M.worn(M.tile(((160,68,40),(150,59,34),(174,82,50),(138,51,29),(156,63,37),(166,75,48)),(212,120,78),(112,40,20)),(200,120,82),.45,(6,6,6),.58),deck=M.flat((150,60,34)),stone=M.stone(((138,120,104),(124,107,92),(150,131,112),(130,114,100)),(198,176,150),(76,64,54)),iron=M.iron((72,70,74),(136,132,134)))
        s.m['tile'].st=.56; s.m['tile'].cav=M.A(.66,.42,.33); s.m['tile'].w=.0125; s.m['tile'].wear=.95
        for k in ('beam','board','plank','grey','ridge','honey','sawn'): s.m[k].st=.86; s.m[k].cav=M.A(.58,.44,.34)
        s.m['stone'].st=.72
    # ---- round timber
    def log(s,a,b,r=.055,n=8,bow=.006,cut=None,mid=True,bev=.14,**k):
        """trunk from a to b, slightly bowed and tapered; cut = outward direction of a flat sawn side (half trunk, a..b runs along that side)"""
        a,b=np.asarray(a,float),np.asarray(b,float); L=np.linalg.norm(b-a); ax=(b-a)/L; ph=s.u(0,6.28); d=N(np.cross(ax,[s.r(),1.,s.r()])); jt=1+(s.rng.random(n)-.5)[:,None]*.14
        if cut is None: R=frame(ax); q=ngon(n,1.,ph)*jt
        else: c=N(cut); R=np.array([ax,c,np.cross(ax,c)]); t=np.linspace(np.pi/2,3*np.pi/2,n//2+1); q=np.stack([np.cos(t),np.sin(t)],1); bow=0
        tp=s.u(.88,.97) if s.u(0,1)>.5 else 1/s.u(.88,.97); w=(lambda V:V+d*(bow*np.sin(np.clip((V-a)@ax/L,0,1)*np.pi))[...,None]); rr=[(0,q*r),(L*s.u(.35,.65),q*r*(1+tp)/2*s.u(.97,1.05)),(L,q*r*tp)] if mid else [(0,q*r),(L,q*r*tp)]
        p=s.add(loft(s.mat('log'),a,R,rr,0.,capch=(r*bev,r*bev),round=cut is None,puff=.10,warp=w,thin=(1,) if mid else (),**{'group':'log',**k})); p.info.update(ax=ax,w=2*r); 
        if cut is not None: p.info['cut']=c
        return p
    def log_pile(s,c,yaw=0.,L=.46,r=.052,rows=(4,3,2),n=8,stakes=True,jit=.035,**k):
        """trunks stacked in a pyramid: c = middle of the foot, yaw = direction of the trunks from +x towards +z"""
        c=np.asarray(c,float); R=rotY(yaw); y=r
        for j,m in enumerate(rows):
            for i in range(m):
                o=R[2]*((i-(m-1)/2)*2.03*r+s.r(.05*r))+Y*(y+(0 if j else 0)); e=s.r(jit); rr=r*s.u(.90,1.03); s.log(c+o+R[0]*(-L/2*s.u(.93,1)+e)-Y*(r-rr if j==0 else 0),c+o+R[0]*(L/2*s.u(.93,1)+e)-Y*(r-rr if j==0 else 0),rr,n,**k)
            y+=r*1.74
        if stakes:
            w=rows[0]*1.015*r+.018
            for sx in (-.30,.30):
                for sz in (-1,1): p=c+R[0]*sx*L+R[2]*sz*w; s.beam(p-Y*0,p+Y*(r*3.1+s.r(.01))+R[2]*sz*.012,.030,.030,up=R[0],mat='board',mid=False,group='stake')
    # ---- sawn boards
    def board_stack(s,c,yaw=0.,L=.36,W=.24,layers=5,per=3,t=.026,sticks=True,mat='sawn',taper=.0,skid=.028):
        """boards in layers with thin sticks between them on two skids; upper layers may be narrower (taper)"""
        c=np.asarray(c,float); R=rotY(yaw); y=0.
        if skid:
            for x in (-.32,.32): s.beam(c+R[0]*x*L-R[2]*W*.52+Y*skid/2,c+R[0]*x*L+R[2]*W*.52+Y*skid/2,skid,skid,mat='beam',mid=False,group='stack')
            y=skid
        for j in range(layers):
            m=per-int(round(taper*j)); w=W/per
            if m<1: break
            for i in range(m):
                o=(i-(m-1)/2)*w+s.r(.004); a=yaw+s.r(.035); Q=rotY(a); e=s.r(.022); l=L*s.u(.92,1.02); k=c+R[2]*o+R[0]*e+Y*(y+t/2); s.beam(k-Q[0]*l/2,k+Q[0]*l/2,w*.93,t*.96,mat=mat,ch=.004,mid=False,group='sboard').tone*=s.u(.86,1.08)
            y+=t
            if sticks and j<layers-1:
                for x in (-.33,.33): s.beam(c+R[0]*x*L-R[2]*m*w*.5+Y*(y+.0045),c+R[0]*x*L+R[2]*m*w*.5+Y*(y+.0045),.016,.011,mat='board',ch=0.,mid=False,group='stick')
                y+=.009
        return y
    # ---- plank walls and sheds
    def plank_wall(s,w,u0,u1,v0,v1,n,holes=(),d=0.,t=.02,mat='plank',back=True,gap=.004,uneven=.0,dens=1.):
        """upright boards between u0 and u1; v1 = height or function of u (gable). holes=(u0,u1,v0,v1). A dark sheet lies behind the joints, back = plain inside"""
        top=v1 if callable(v1) else (lambda u:v1); ws=np.array([s.u(.72,1.28) for _ in range(n)]); ws*=(u1-u0)/ws.sum(); xs=np.r_[u0,u0+np.cumsum(ws)]; xs[-1]=u1
        for h in holes:                                                     # joints move to the edges of an opening
            for e in h[:2]:
                if u0<e<u1: xs[1+int(np.argmin(np.abs(xs[1:-1]-e)))]=e
        ws=np.diff(np.unique(xs)); x=u0; cu=sorted({u0,u1,*[q for h in holes for q in h[:2]]}); 
        def outline(a,b,lo):
            pk=[a+(b-a)*i/8 for i in range(9)]; pts=[(q,top(q)) for q in pk[::-1]]; keep=[pts[0]]+[pts[i] for i in range(1,8) if abs(pts[i-1][1]-2*pts[i][1]+pts[i+1][1])>1e-4]+[pts[-1]]; return [(a,lo),(b,lo)]+keep
        def pieces(a,b):
            f=[(v0,None)]
            for h in holes:
                if h[0]<b-.004 and h[1]>a+.004: f=[(v0,h[2]),(h[3],None)]
            return [q for q in f if q[1] is None or q[1]-q[0]>.012]
        for wd in ws:
            a,b=x+gap/2,x+wd-gap/2; x+=wd; pr=d+s.u(-.003,.004); sk=s.r(.002)
            for lo,hi in pieces(a,b):
                # boards beside a hole are cut to its edge by the frame that covers it
                q=np.array(outline(a,b,lo) if hi is None else [(a,lo),(b,lo),(b,hi),(a,hi)])
                if lo==v0: q[:2,1]+=[s.u(0,uneven),s.u(0,uneven)]
                s.slab(w,q,pr-t*.6,pr,mat,capch=.0045,puff=.06,grain='v',group='plank',dens=dens).tone*=s.u(.88,1.10)
        for a,b in zip(cu[:-1],cu[1:]):
            if b-a<.004: continue
            for lo,hi in pieces(a,b):
                q=np.array(outline(a,b,lo) if hi is None else [(a,lo),(b,lo),(b,hi),(a,hi)]); s.slab(w,q,d-t-.002,d-t*.45,'dark',group='core',dens=.4)
                if back: W2=Wall(w.at(0,0,d-t),-w.U,w.V); s.slab(W2,q[::-1]*[-1,1],-.001,.001,'plank',grain='v',group='inner',dens=.55)
    def post(s,x,z,y0,y1,w=.085,foot=(.135,.075),mat='beam'):
        """timber post on a stone foot"""
        if foot: s.box((x,y0+foot[1]/2,z),(foot[0]*s.u(.95,1.05),foot[1],foot[0]*s.u(.95,1.05)),'stone',ch=.014,puff=.14,jit=.005,group='foot')
        s.beam((x,y0+(foot[1]-.006 if foot else 0),z),(x+s.r(.004),y1,z+s.r(.004)),w,w,up=(1,0,0),mat=mat,ch=w*.16,mid=True,wob=1.2,group='post')
    def knee(s,p,q,w=.045,mat='beam'): """short brace between post and beam, ends hidden in both"""; return s.beam(p,q,w,w,mat=mat,mid=False,wob=1.4,group='brace')
    def strap(s,c,axis,w,h,L=.03,up=Y,nails=()):
        """iron band round a beam of size w*h"""
        c=np.asarray(c,float); a=N(axis); p=s.beam(c-a*L/2,c+a*L/2,w+.010,h+.010,up=up,mat='iron',ch=0.,mid=False,wob=0,group='strap')
        for n in nails: n=N(n); hh=(w if abs(n@frame(a,up)[1])>.7 else h)/2+.005; s.add(loft(s.mat('iron'),c+n*(hh-.002),frame(n),[(0,ngon(4,.0095)),(.007,ngon(4,.006))],round=True,cap=(False,True),group='nail',lod2=False,lod1=False))
        return p
    # ---- saws and wheels
    def blade(s,c,ax,r=.2,t=.012,teeth=18,hub=True):
        """circular saw blade with hooked teeth"""
        c=np.asarray(c,float); F=frame(ax); ri=r*.88; s.add(loft(s.mat('steel'),c-F[0]*t/2,F,[(0,ngon(teeth,ri)),(t,ngon(teeth,ri))],0.,capch=(.002,.002),group='blade',dens=1.2))
        for i in range(teeth):
            a=i*2*np.pi/teeth; b=a+2*np.pi/teeth; P=lambda q,l:[l*np.cos(q),l*np.sin(q)]; q=np.array([P(a,ri*.985),P(a+.10,r),P(b,ri*.985)]); s.add(loft(s.mat('steel'),c-F[0]*t*.42,F,[(0,q),(t*.84,q)],0.,group='tooth',dens=.8))
        if hub:
            for sd in (-1,1): s.add(loft(s.mat('iron'),c+F[0]*sd*t*.4,frame(F[0]*sd),[(0,ngon(8,r*.27)),(.010,ngon(8,r*.25))],0.,capch=(0,.003),cap=(False,True),puff=.2,group='hub'))
    def shaft(s,a,b,r=.014,mat='iron',n=8): a,b=np.asarray(a,float),np.asarray(b,float); return s.add(loft(s.mat(mat),a,frame(b-a),[(0,ngon(n,r)),(np.linalg.norm(b-a),ngon(n,r))],round=True,capch=(.003,.003),group='shaft'))
    def wheel(s,c,ax,r=.13,w=.034,rim=.030,n=10,spokes=3,crank=False,hub=.032):
        """spoked wooden wheel, axis ax"""
        c=np.asarray(c,float); F=frame(ax)
        for i in range(n):
            a,b=(i+.02)*2*np.pi/n,(i+.98)*2*np.pi/n; P=lambda q,l:[l*np.cos(q),l*np.sin(q)]; j=s.r(.003); q=np.array([P(a,r-rim),P(a,r+j),P(b,r+j),P(b,r-rim)]); p=s.add(loft(s.mat('board'),c-F[0]*w/2,F,[(0,q),(w+s.r(.003),q)],0.,capch=(.004,.004),group='wheel')); 
        for i in range(spokes): a=np.pi*(i+.5)/spokes; d=F[1]*np.cos(a)+F[2]*np.sin(a); s.beam(c-d*(r-rim*.6),c+d*(r-rim*.6),.026,.020,up=F[0],mat='beam',mid=False,group='wheel')
        s.add(loft(s.mat('honey'),c-F[0]*w*.72,F,[(0,ngon(8,hub)),(w*1.44,ngon(8,hub))],0.,capch=(.006,.006),puff=.15,group='wheel'))
        if crank: d=N(F[1]*.6+F[2]*.8); k=c+d*(r-rim*.5); s.shaft(k+F[0]*w*.3*crank,k+F[0]*(w*.3+.075)*crank,.012,'honey',6)
    def trestle(s,c,yaw=0.,L=.2,W=.11,H=.13,mat='beam',t=.030):
        """sawhorse: two pairs of crossed legs, one stretcher; trunks rest in the forks. Returns the height of the fork"""
        c=np.asarray(c,float); R=rotY(yaw)
        for sx in (-1,1):
            for k in (-1,1): m=c+R[0]*(sx*L/2+k*t*.5); s.beam(m-R[2]*k*W/2,m+R[2]*k*W*.46+Y*H*1.25,t,t,up=R[0],mat=mat,capch=.004,mid=False,group='bench')
        s.beam(c-R[0]*L*.62+Y*H*.36,c+R[0]*L*.62+Y*H*.36,t*.9,t,mat=mat,capch=.004,mid=False,group='bench'); return H*.68
    def frame_saw(s,foot,up,along,H=.24,W=.13):
        """bow saw: two stiles, stretcher, rope and toothed blade; foot = middle of the blade"""
        foot=np.asarray(foot,float); u=N(up); a=N(np.asarray(along)-u*(np.asarray(along)@u)); n=np.cross(a,u); g=dict(mid=False,group='saw')
        for sd in (-1,1): s.beam(foot+a*sd*W-u*.018,foot+a*sd*(W*.90)+u*H,.022,.018,up=n,mat='honey',capch=.004,**g)
        s.beam(foot-a*W*.93+u*H*.52,foot+a*W*.93+u*H*.52,.018,.016,up=n,mat='board',**g); s.beam(foot-a*W*.92+u*H*.93,foot+a*W*.92+u*H*.93,.009,.009,up=n,mat='rope',ch=0.,**g)
        s.beam(foot-a*W,foot+a*W,.024,.005,up=n,mat='steel',ch=0.,**g)
    def saw_bench(s,x0,x1,z,y0,top,bx,r=.2,W=.20,legs=(.06,.5,.94),slot=.012):
        """long bench along x with a circular saw at bx standing half out of the table; planks leave a slot for it"""
        for sd in (-1,1):
            s.beam((x0,top-.045,z+sd*(W/2-.02)),(x1,top-.045,z+sd*(W/2-.02)),.045,.050,mat='beam',capch=.006,group='bench')
            q=(W/2-slot)/1; s.beam((x0+.01,top-.010,z+sd*(slot+q/2)),(x1-.01,top-.010,z+sd*(slot+q/2)),q,.022,mat='board',capch=.004,mid=False,group='bench')
        for l in legs:
            x=x0+(x1-x0)*l
            for sd in (-1,1): s.beam((x,y0,z+sd*(W/2+.018)),(x,top-.06,z+sd*(W/2-.024)),.046,.046,up=(1,0,0),mat='beam',mid=False,group='bench')
            s.beam((x,y0+.075,z-W/2-.03),(x,y0+.075,z+W/2+.03),.034,.036,mat='board',capch=.004,mid=False,group='bench')
        s.blade((bx,top+.004,z),(0,0,1),r); 
        for sd in (-1,1): s.box((bx,top+.012,z+sd*(W/2-.028)),(.075,.052,.042),'beam',ch=.008,group='bench'); s.strap((bx,top+.014,z+sd*(W/2-.028)),(1,0,0),.042,.052,.022)
        s.shaft((bx,top+.008,z-W/2+.01),(bx,top+.008,z+W/2+.012))
    def stump(s,c,r=.075,H=.10,axe=True,yaw=0.):
        """chopping block with an axe stuck in it"""
        c=np.asarray(c,float); s.log(c,c+Y*H,r,9,0,mid=False)
        if axe:
            R=rotY(yaw); h=c+Y*(H+.018); d=N(R[0]*.82+Y*.57); e=np.cross(d,R[2]); s.beam(h-d*.012,h+d*.20,.018,.016,up=R[2],mat='honey',capch=.003,mid=False,group='axe'); q=np.array([[-.022,.018],[-.036,-.050],[.036,-.050],[.020,.018]]); k=h+d*.012; s.add(loft(s.mat('steel'),k-R[2]*.010,np.array([R[2],d,np.cross(R[2],d)]),[(0,q),(.020,q)],0.,capch=(.004,.004),group='axe',dens=1.3))
    def heap(s,c,rx,rz,h,mat='dust',n=10,yaw=0.):
        """low heap (sawdust, sand) lying on the ground"""
        c=np.asarray(c,float); k=ngon(n,1.)*(1+(s.rng.random(n)-.5)*.34)[:,None]*[rz,rx]; s.add(loft(s.mat(mat),c,np.array([Y,rotY(yaw)[2],rotY(yaw)[0]]),[(0,k),(h*.62,k*.66+[s.r(.1)*rz,s.r(.1)*rx]),(h,k*.26)],round=True,cap=(False,True),puff=.1,group='heap'))
    def stove(s,c,size=(.24,.24),H=.32,mouth='N',stack=(.13,.8),rows=3,off=(0,0)):
        """stone oven with an arched mouth and a chimney on top"""
        c=np.asarray(c,float); a,d=size; x0,x1,z0,z1=c[0]-a/2,c[0]+a/2,c[2]-d/2,c[2]+d/2; r=.052; sp=c[1]+.085; q=dict(rounds=[(a/2,sp,r+.03)],holes=[(a/2-r-.03,a/2+r+.03,c[1],sp)]); W=s.stone_base(x0,x1,z0,z1,c[1],c[1]+H,rows,{mouth:q},quoin=.085); w=W[mouth]
        t=np.linspace(0,np.pi,7); g=np.r_[[[a/2-r,c[1]],[a/2+r,c[1]]],np.stack([a/2+r*np.cos(t),sp+r*np.sin(t)],1)]; s.slab(w,g,-.03,-.002,'glass',group='win'); s.arch(w,a/2,sp,r,c[1],t=.034,n=5,jambs=1)
        s.box(c+Y*(H+.012),(a+.045,.032,d+.03),'stone',ch=.010,puff=.12,jit=.004,group='stone'); s.chimney(c+[off[0],H+.024,off[1]],stack[0],stack[1],max(3,round(stack[1]/.15)),taper=stack[2] if len(stack)>2 else 1.)
