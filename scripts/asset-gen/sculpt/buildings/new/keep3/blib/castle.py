"""Parts for fortified and L-shaped buildings: walls round any right-angled plan, battlements, towers with hip or cone roof,
L roof, sand yard, low yard wall, training dummies, weapon racks. Use class B2 instead of parts.B."""
import numpy as np
from .geo import *
from . import mats as M
from .parts import B,Wall,Y
H_=lambda *a:np.array(a,float)
def turn(d): return np.array([-d[2],0,d[0]])                                 # plan direction turned by 90 degrees
class B2(B):
    # ---- stone walls round a right-angled plan
    def stone_poly(s,pts,y0,y1,rows,open=None,skip=(),quoins=None,upto=None,quoin=.11,foot=.010,size=(.12,.20),proud=(.002,.012),hs=None,depth=.006,qcap=None,**k):
        """coursed walls along the plan polygon pts [(x,z)…], in the order south wall west to east, then north …; open = {edge:dict(holes,rounds)};
        skip = edges without wall; upto = {edge: number of courses} for a low plinth; quoins = corners with corner blocks (default: all convex ones between two walls). Lowest course stands 'foot' proud. Returns the wall planes"""
        o=open or {}; n=len(pts); p=[H_(a,0,b) for a,b in pts]; U=[N(p[(i+1)%n]-p[i]) for i in range(n)]; Ls=[np.linalg.norm(p[(i+1)%n]-p[i]) for i in range(n)]; W=[Wall(p[i],U[i]) for i in range(n)]
        if quoins is None: quoins=[i for i in range(n) if i not in skip and (i-1)%n not in skip and np.cross(U[i-1],U[i])[1]>.5]
        hs=np.array([s.u(.88,1.12) for _ in range(rows)] if hs is None else hs,float); hs*=(y1-y0)/hs.sum(); cov={}
        with s.opts(**k):
            for i in quoins:
                y=y0; A,C=U[i-1],U[i]
                for r,h in enumerate(hs):
                    big=(r+i)%2; a,d=(quoin*1.35,quoin*.85) if big else (quoin*.85,quoin*1.35); a*=s.u(.92,1.1); d*=s.u(.92,1.1); pr=.012+(foot if r==0 else 0)+s.u(0,.005); cov[i,r]=(a-pr,d-pr)
                    s.box(p[i]+A*(pr-a/2)-C*(pr-d/2)+Y*(y+h/2),(a,h-.005,d),'stone',R=np.array([A,Y,np.cross(A,Y)]),ch=.013,capch=qcap,puff=.14,jit=.003,group='stone'); y+=h
            for i in range(n):
                if i in skip: continue
                ends=[(cov.get((i,r),(0,-.008))[1],cov.get(((i+1)%n,r),(-.008,0))[0]) for r in range(rows)]; q=o.get(i,{}); v=y0
                for r,h in enumerate(hs[:(upto or {}).get(i,rows)]): s.stones(W[i],0,Ls[i],v,v+h,1,hs=[h],ends=[ends[r]],proud=(proud[0]+(foot if r==0 else 0),proud[1]+(foot if r==0 else 0)),gap=.005,depth=depth,**{**dict(size=size),**q}); v+=h
        return W
    def panel(s,w,u0,u1,v0,v1,arches=(),d=.006,mat='plaster',seg=6,**k):
        """plaster field on a wall with round-headed openings left out; arches = (u,v springing,r)"""
        k={**dict(group='plaster'),**k}; x=u0; i0=len(s.parts); put=lambda q:s.slab(w,q,-.004,d,mat,**k)
        for u,v,r in sorted(arches):
            put([[x,v0],[u-r,v0],[u-r,v1],[x,v1]]); x=u+r; a=np.linspace(np.pi,0,seg+1); P=[(u+r*np.cos(t),max(v+r*np.sin(t),v0)) for t in a]
            for (a0,b0),(a1,b1) in zip(P[:-1],P[1:]): put([[a0,b0],[a1,b1],[a1,v1],[a0,v1]])
        put([[x,v0],[u1,v0],[u1,v1],[x,v1]])
        for p in s.parts[i0:]: p.seed,p.tone=s.parts[i0].seed,s.parts[i0].tone   # one field, no seams
    # ---- battlements
    def battlements(s,p0,p1,out,T=.07,h=.055,mh=.075,mw=.108,gap=.100,corbels=.42,merlon_ends=(True,True),mat='stone'):
        """parapet from p0 to p1 (points on the wall face at the foot of the parapet), 'out' = outwards. A course of long blocks on small corbels, merlons on top"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); a=(p1-p0)/L; out=N(out); R=np.array([a,Y,np.cross(a,Y)]); mid=out*(.030-T/2)
        n=max(1,round(L/.29)); ws=np.array([s.u(.8,1.2) for _ in range(n)]); ws*=L/ws.sum(); x=0
        for w in ws: s.box(p0+a*(x+w/2)+mid+Y*h/2+out*s.r(.002),(w-.004,h,T),mat,R=R,ch=.011,capch=(.006,.011),puff=.14,jit=.002,group='batt'); x+=w
        if corbels:
            m=max(2,round(L/corbels))
            for i in range(m): s.box(p0+a*(L*(i+.5)/m)+out*.020-Y*.018,(.046*s.u(.9,1.1),.038,.046),mat,R=R,ch=.008,capch=(.010,0.),group='batt',lod2=False)
        e0,e1=merlon_ends; m=max(2,round((L-mw)/(mw+gap))+1); xs=np.linspace(mw/2,L-mw/2,m); xs=xs[0 if e0 else 1:None if e1 else -1]
        for x in xs: y=mh*s.u(.88,1.12); t=s.r(.035); A=N(a+Y*t); q=np.array([A,np.cross(np.cross(A,Y),A),np.cross(A,Y)]); q[1]=N(q[1]); s.box(p0+a*(x+s.r(.006))+mid+Y*(h+y/2-.004),(mw*s.u(.9,1.08),y,T*.92),mat,R=q,ch=.014,capch=(0.,.014),puff=.18,jit=.003,group='merlon')
    # ---- towers
    def tower(s,c,r,y0,y1,rows,n=4,open=None,batter=.0,**k):
        """stone shaft. n=4: square with corner blocks, half width r; n>4: 'round', n flat sides with inner radius r. batter = how far the top leans in. Returns the wall planes (n=4: S,E,N,W)"""
        c=np.asarray(c,float); i0=len(s.parts); s.add(loft(s.mat('mortar'),c+Y*(y0-c[1]),frame(Y),[(0,ngon(n,(r-.006)/np.cos(np.pi/n),np.pi/n)),(y1-y0,ngon(n,(r-.006)/np.cos(np.pi/n),np.pi/n))],0.,group='core',dens=.15))
        if n==4: x,z=c[0],c[2]; W=s.stone_poly([(x-r,z+r),(x+r,z+r),(x+r,z-r),(x-r,z-r)],y0,y1,rows,open=open,**k)
        else:
            W=[]; hl=r*np.tan(np.pi/n); hs=np.array([s.u(.9,1.1) for _ in range(rows)]); hs*=(y1-y0)/hs.sum()
            for i in range(n):
                a=2*np.pi*i/n; o=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a)); w=Wall(H_(c[0],0,c[2])+o*r-u*hl,u); W.append(w); s.stones(w,0,2*hl,y0,y1,rows,hs=hs,size=(hl*1.3,hl*2.2),proud=(.004,.010),gap=.005,depth=.006,**(open or {}).get(i,{}))
        if batter: s.settle(lambda V:np.stack([c[0]+(V[...,0]-c[0])*(1-batter/r*np.clip((V[...,1]-y0)/(y1-y0),0,1)),V[...,1],c[2]+(V[...,2]-c[2])*(1-batter/r*np.clip((V[...,1]-y0)/(y1-y0),0,1))],-1),s.parts[i0:])
        return W
    def tower_roof(s,c,r,H,n=4,over=.05,rows=4,tw=.12,flare=.0,finial=.07,hip=.046,hseg=.14,**k):
        """tent roof on n sides (4 = hip roof on a square tower, 8 and more = cone). c = middle on eaves height, r = inner radius of the wall"""
        c=np.asarray(c,float); tl=np.hypot(r,H); hl=np.tan(np.pi/n); co,si=r/tl,H/tl; ov=over/co
        for i in range(n):
            a=2*np.pi*i/n; o=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a)); O=c+o*r; T=-o*co+Y*si; w0=r*hl; m=w0/tl; e=(r+over)*hl; cut=(((1,m),w0-.004),((-1,m),w0-.004)); s.tiles(O,u,T,t1=tl-.02,rows=rows,tw=tw,yaw=.015,s0=-e,s1=e,over=ov,cuts=cut,**k)
            q=[[-e+.012,-ov+.012],[e-.012,-ov+.012],[0,tl-.004]]; s.deck(O,u,T,q)
            if hip: d=N(o*r+u*w0)*1.; f=np.hypot(r,w0); b=c+(o*r+u*w0)*(1+over/r*.96)-Y*(over*H/r); t=c+Y*H; s.ridge(b+Y*.020,t+Y*.012-N(t-b)*.03,w=hip*.62,h=hip*.55,seg=hseg,drop=.016)
        if finial: s.beam(c+Y*(H-.035),c+Y*(H+finial*.45),finial*1.25,finial*1.25,up=(0,0,1),mat='honey',ch=.014,capch=.013,mid=False,taper=.86,puff=.12,group='knob')
    # ---- roofs
    def deck(s,O,S,T,poly,strips=1,mat='deck',d=.022):
        """boards under tiles, polygon in (s,t); strips>1 cuts it across s so that it can follow a sagging roof"""
        q=np.asarray(poly,float); R=np.array([np.cross(N(S),N(T)),N(S),N(T)]); a,b=q[:,0].min(),q[:,0].max()
        for i in range(strips):
            p=clip(clip(q,(-1,0),-(a+(b-a)*i/strips)),(1,0),a+(b-a)*(i+1)/strips)
            if len(p)>2: s.add(loft(s.mat(mat),O,R,[(-d,p),(-.0005,p)],0.,group='deck',dens=.22))
    def roof_l(s,xo,zo,hz,E,tan,x1,z1,over=.07,inset=.0,rows=5,tw=.15,x1b=None,strips=6,gap=.010,**k):
        """L-shaped roof, one wing along +x, one along +z, outer corner at (xo,zo), both wings 2*hz deep with the same pitch: four slopes that meet
        exactly in a valley (inner corner) and a hip (outer corner). x1, z1 = verge of the wings; inset = outer slopes start that far inside
        (behind a parapet), otherwise they hang over; x1b = verge of the outer slope of the x wing. Returns dict(yr, ridge corner, cos, sin)"""
        co=1/np.hypot(1,tan); si=tan*co; tl=hz/co; xi,zi=xo+2*hz,zo+2*hz; x1b=x1 if x1b is None else x1b; e=.012; g=gap; oi=-inset/co if inset else over/co
        F=[((0,E,zi),(1,0,0),(0,si,-co),xi-hz,x1,((-1,-co),-xi-g),over/co),((xi,E,0),(0,0,-1),(-co,si,0),-z1,-(zi-hz),((1,-co),-zi-g),over/co),
           ((0,E,zo),(-1,0,0),(0,si,co),-x1b,-xo+(0 if inset else over),((1,co),-xo-g),oi),((xo,E,0),(0,0,1),(co,si,0),zo-(0 if inset else over),z1,((-1,co),-zo-g),oi)]
        for O,S,T,s0,s1,cut,ov in F:
            s.tiles(O,S,T,t1=tl-.012,rows=rows,tw=tw,s0=s0,s1=s1,over=ov,cuts=(cut,),**k); q=np.array([[s0+e,-ov+e],[s1-e,-ov+e],[s1-e,tl],[s0+e,tl]]); s.deck(O,S,T,clip(q,cut[0],cut[1]+g),strips)
        d=N(H_(-co,si,0)*1+H_(0,si,-co)*1); lead=lambda h:H_(xi-h,E+h*tan,zi-h); up=N(H_(si,co,si)); a,b=lead(-over+.012),lead(hz-.02); s.beams([a+(b-a)*t+up*.004 for t in np.linspace(0,1,4)],.05,.012,up=up,mat='lead',ch=0.,group='valley')
        return dict(yr=E+hz*tan,x=xo+hz,z=zo+hz,co=co,si=si)
    def beams(s,pts,w,h,up=Y,mat='board',ch=None,capch=.008,wob=1.,puff=0.,**k):
        """one timber through several points (almost straight): follows a sagging ridge"""
        p=np.asarray(pts,float); R=frame(p[-1]-p[0],up); x=(p-p[0])@R[0]; d=p-p[0]-x[:,None]*R[0]; j=min(w,h)*.05*wob
        return s.add(loft(s.mat(mat),p[0],R,[(a,rect(w,h)*(1+s.r(.035*wob))+[q@R[1]+s.r(j),q@R[2]+s.r(j)]) for a,q in zip(x,d)],min(w,h)*.17 if ch is None else ch,capch=(capch,capch),puff=puff,**k))
    def ridge_beam(s,p0,p1,w=.085,h=.07,n=5,knobs=(0,0),mat='ridgewood',straps=(),up=Y):
        """heavy wooden ridge; knobs = size of the end blocks, straps = positions 0..1 of iron bands"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); a=N(p1-p0); s.beams([p0+(p1-p0)*t for t in np.linspace(0,1,n)],w,h,up=up,mat=mat,capch=.006,group='ridge')
        for q,k,d in ((p0,knobs[0],-1),(p1,knobs[1],1)):
            if k: s.knob(q-a*d*k*.12+Y*.004,a,k,k*.80)
        for t in straps: s.strap(p0+(p1-p0)*t,a,w,h,up=up)
    def strap(s,c,a,w,h,L=.05,up=Y,t=.007,rivets=2):
        """iron band round a beam (w across, h along up), with rivets on the top"""
        c=np.asarray(c,float); R=frame(a,up); s.beam(c-R[0]*L/2,c+R[0]*L/2,w+2*t,h+2*t,up=R[2],mat='iron',ch=.007,mid=False,wob=.3,group='strap')
        for i in range(rivets): s.add(loft(s.mat('iron2'),c+R[1]*((i+.5)/rivets-.5)*w*.95+R[2]*(h/2+t),frame(R[2]),[(0,ngon(4,.0095)),(.006,ngon(4,.006))],round=True,cap=(False,True),group='strap',lod2=False,lod1=False))
    def settle(s,f,parts=None):
        """moves finished parts: f(points)->points; for sagging ridges, leaning walls"""
        for p in s.parts if parts is None else parts:
            p.edges=f(p.edges) if len(p.edges) else p.edges
            for d in (0,1): p.tri[d]=[tuple((f(np.asarray(v[0])[None])[0],)+tuple(v[1:]) for v in t[:3])+(t[3],) for t in p.tri[d]]
    # ---- yard
    def yard(s,polys,y,T=.03,mat='sand',**k):
        """trodden ground: convex plan polygons [(x,z)…] with their top at y"""
        for q in polys: q=np.array([[a,-b] for a,b in q],float); a=(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)).sum(); q=q if a>0 else q[::-1]; s.add(loft(s.mat(mat),(0,y,0),np.array([Y,[1,0,0],[0,0,-1]],float),[(-T,q),(0,q)],0.,cap=(False,True),group='yard',**k))
    def low_wall(s,p0,p1,H=.115,T=.075,seg=.22,cope=.042,mat='stone',plain=False,**k):
        """yard wall (plain: blocks of the lower course without bevels): a course of full-width blocks, overhanging cope stones on top; p = points on the ground"""
        p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); a=(p1-p0)/L; R=np.array([a,Y,np.cross(a,Y)]); h=H-cope
        for y,hh,t,c,sg in ((0,h,T*.86,.010,seg),(h,cope,T,.011,seg*(1.45 if plain else 1.25))):
            n=max(1,round(L/sg)); w=np.array([s.u(.72,1.3) for _ in range(n)]); w*=L/w.sum(); x=0
            for d in w: s.box(p0+a*(x+d/2)+Y*(y+hh/2),(d-.004,hh*(s.u(.96,1.06) if y else 1)-.003,t*s.u(.96,1.03)),mat,R=R,ch=0. if plain else c,capch=(0.,0. if not y else c),puff=.14,jit=.0025,group='lowwall',**k); x+=d
    def pillar(s,c,size=.10,H=.17,cap=.035,mat='stone',**k):
        """stone post with a wider, slightly pyramid-shaped cap"""
        c=np.asarray(c,float); h=(H-cap)/2
        for i in range(2): s.box(c+Y*(h*(i+.5)),(size*s.u(.94,1.04),h-.003,size*s.u(.94,1.04)),mat,ch=.012,capch=0.,puff=.14,jit=.003,group='lowwall',**k)
        s.beam(c+Y*(H-cap),c+Y*H,size*1.22,size*1.22,up=(0,0,1),mat=mat,ch=.012,capch=.013,mid=False,taper=.86,puff=.15,group='lowwall',**k)
    def shield(s,c,n,r=.05,up=Y,mat='board',boss=True):
        """round wooden shield with iron rim and boss; n = facing direction"""
        c=np.asarray(c,float); F=frame(n,up); s.add(loft(s.mat('iron'),c,F,[(-.006,ngon(8,r)),(.006,ngon(8,r))],round=True,group='prop')); s.add(loft(s.mat(mat),c,F,[(.005,ngon(8,r*.86)),(.010,ngon(8,r*.82))],0.,cap=(False,True),puff=.1,group='prop'))
        if boss: s.add(loft(s.mat('iron2'),c,F,[(.008,ngon(6,r*.34)),(.022,ngon(6,r*.17))],round=True,cap=(False,True),puff=.3,group='prop',lod2=False))
    def dummy(s,c,yaw=0.,H=.24,shield=True,lean=0.,helmet=False):
        """training dummy: post on crossed feet, straw body, sack head, arms from one pole; faces direction yaw (0 = +z)"""
        c=np.asarray(c,float); f=H_(np.sin(yaw),0,np.cos(yaw)); u=H_(np.cos(yaw),0,-np.sin(yaw)); ax=N(Y+u*lean); P=lambda x,y,z=0.:c+u*x+ax*y+f*z; g=dict(group='prop')
        for d in (u,f): s.beam(c-d*.050+Y*.012,c+d*.050+Y*.012,.024,.024,mat='board',mid=False,ch=0.,**g)
        s.beam(P(0,.0),P(0,H*.80),.024,.024,up=f,mat='beam',mid=False,**g); s.beam(P(-.085,H*.62,0),P(.085,H*.62+.006,0),.022,.022,up=f,mat='board',mid=False,capch=.004,**g)
        q=lambda k,e=1.:ngon(8,.040*k)*[1.15,.85*e]; s.add(loft(s.mat('hay'),P(0,H*.34),frame(ax,f),[(0,q(.70)),(H*.09,q(.98)),(H*.22,q(1.05)),(H*.34,q(.95)),(H*.39,q(.5))],round=True,thin=(2,),**g))
        for y in (.44,.60): s.add(loft(s.mat('rope'),P(0,H*y),frame(ax,f),[(0,q(1.12)),(.011,q(1.12))],round=True,cap=(False,False),lod2=False,**g))
        for sd in (-1,1): s.add(loft(s.mat('hay'),P(sd*.052,H*.62),frame(u*sd,f),[(0,ngon(6,.020)),(.028,ngon(6,.017))],round=True,lod2=False,**g))
        h=lambda k:ngon(8,.027*k); s.add(loft(s.mat('burlap'),P(0,H*.75),frame(ax,f),[(0,h(.55)),(.012,h(1.0)),(.034,h(1.05)),(.050,h(.62))],round=True,puff=.4,**g))
        if helmet: s.add(loft(s.mat('iron'),P(0,H*.75+.036),frame(ax,f),[(0,h(1.42)),(.006,h(1.36)),(.010,h(1.0)),(.028,h(.45))],round=True,cap=(False,True),puff=.5,**g))
        if shield: s.shield(P(-.075,H*.55,.022),f+u*-.25,.040)
    def spear(s,a,b,r=.0065,tip=.05,mat='board'):
        a,b=np.asarray(a,float),np.asarray(b,float); d=N(b-a); s.add(loft(s.mat(mat),a,frame(d),[(0,ngon(4,r)),(np.linalg.norm(b-a),ngon(4,r*.9))],round=True,group='prop')); q=np.array([[1,0],[0,.34],[-1,0],[0,-.34]]); s.add(loft(s.mat('iron2'),b-d*.004,frame(d),[(0,q*r*1.3),(tip*.32,q*r*2.6),(tip,q*r*.3)],0.,group='prop'))
    def weapon_rack(s,c,yaw=0.,L=.30,H=.13,spears=6,shields=2):
        """two trestles with a notched beam, spears leaning on it, shields hanging in front; front faces yaw (0 = +z)"""
        c=np.asarray(c,float); f=H_(np.sin(yaw),0,np.cos(yaw)); u=H_(np.cos(yaw),0,-np.sin(yaw)); P=lambda x,y,z=0.:c+u*x+Y*y+f*z; g=dict(group='prop',mid=False)
        for sd in (-1,1):
            for e in (-1,1): s.beam(P(sd*L*.40,0,e*.055),P(sd*L*.40,H+.012,-e*.010),.022,.024,up=u,mat='beam',**g)
            s.beam(P(sd*L*.40,H*.38,-.050),P(sd*L*.40,H*.38,.050),.016,.018,mat='board',**g)
        s.beam(P(-L/2,H-.004),P(L/2,H-.004),.030,.032,mat='honey',capch=.005,group='prop'); s.beam(P(-L*.44,H*.38+.012),P(L*.44,H*.38+.012),.026,.020,mat='board',**g)
        for i in range(spears): x=L*.42*(2*(i+.5)/spears-1); s.spear(P(x+s.r(.006),.004,-.058+s.r(.006)),P(x+s.r(.012),H+s.u(.075,.105),.034+s.r(.004)))
        for i in range(shields): x=L*(-.20+.40*i/max(shields-1,1)); s.shield(P(x,H*.58,.052),f+Y*.35,.044,mat='board' if i%2 else 'shutter')
    def crate(s,c,size=(.10,.085,.10),yaw=0.):
        c=np.asarray(c,float); u=H_(np.cos(yaw),0,-np.sin(yaw)); R=np.array([u,Y,np.cross(u,Y)]); a,h,d=size; s.box(c+Y*h/2,(a*.94,h*.96,d*.94),'grey',R=R,ch=0.,group='prop')
        for sx in (-1,1):
            for sz in (-1,1): p=c+R[0]*sx*(a/2-.008)+R[2]*sz*(d/2-.008); s.beam(p,p+Y*h,.020,.020,up=R[2],mat='board',mid=False,group='prop')
        for sz in (-1,1):
            for y in (.1,.9): s.beam(c+R[2]*sz*(d/2-.006)-R[0]*(a/2-.018)+Y*h*y,c+R[2]*sz*(d/2-.006)+R[0]*(a/2-.018)+Y*h*y,.014,.018,mat='board',mid=False,ch=.002,group='prop'); s.beam(c+R[0]*sz*(a/2-.006)-R[2]*(d/2-.018)+Y*h*y,c+R[0]*sz*(a/2-.006)+R[2]*(d/2-.018)+Y*h*y,.014,.018,mat='board',mid=False,ch=.002,group='prop')
    def swords(s,w,u,v,L=.17,d=.02,shield=.055):
        """emblem on a wall: shield in front of two crossed swords"""
        for sd in (-1,1):
            a=N(H_(sd*.72,.69,0))[:2]; p=lambda t:(u+a[0]*t,v+a[1]*t); s.strip(w,p(-L*.30),p(L*.5),.014,d+.004*(sd>0),.006,'iron2',ch=0.,mid=False,group='sign'); s.strip(w,p(-L*.5),p(-L*.33),.012,d+.005,.010,'board',ch=0.,mid=False,group='sign'); q=p(-L*.32); s.strip(w,(q[0]-a[1]*.024,q[1]+a[0]*.024),(q[0]+a[1]*.024,q[1]-a[0]*.024),.011,d+.007,.012,'iron',ch=0.,mid=False,group='sign')
        r=shield; q=np.array([[-.8,.75],[0,.9],[.8,.75],[.78,.0],[.45,-.65],[0,-1.05],[-.45,-.65],[-.78,.0]])[::-1]*r; q[:,0]+=u; q[:,1]+=v; s.slab(w,q,-.0,d+.012,'iron',capch=.004,group='sign'); c=q.mean(0); s.slab(w,c+(q-c)*.76,0,d+.017,'honey',capch=.003,puff=.1,group='sign')
