"""Foundry parts: hip roofs, round chimneys, furnaces, cannons, casting pit, crane, coal. FB = YB with these methods."""
import numpy as np
from .yard import *
from . import mats as M
Q=np.sqrt(.5)
class FB(YB):
    def __init__(s,seed=1):
        super().__init__(seed); s.lights=[]; S3=((138,120,104),(124,107,92),(150,131,112),(130,114,100)); g=dict(base=S3,light=(198,176,150),dark=(76,64,54))
        s.m.update(ring=M.courses(**g),brick=M.bricks(),glow=M.glow(),melt=M.glow((255,240,160),(255,176,50),(226,92,20)),bronze=M.bronze(),coal=M.coal(),clay=M.clay(),sand=M.dust((176,138,92),(128,94,58),(206,170,122)),soot=M.flat((34,28,26)),ball=M.iron((62,60,66),(150,148,156)))
    # ---- turned shapes
    def lathe(s,c,ax,prof,n=12,mat='ring',ph=None,cap=(False,False),up=Y,round=True,info=None,**k):
        """solid of revolution. prof = [(height, radius), ...] in drawing order: up the outside, over the rim and down inside works too. The texture runs along the profile"""
        c=np.asarray(c,float); F=frame(ax,up); h=np.array([p[0] for p in prof],float); r=np.array([max(p[1],.0015) for p in prof]); d=np.r_[0,np.cumsum(np.maximum(np.hypot(np.diff(h),np.diff(r)),1e-5))]; ph=s.u(0,1) if ph is None else ph
        p=s.add(loft(s.mat(mat),c,F,[(x,ngon(n,q,ph)) for x,q in zip(d,r)],0.,round=round,cap=cap,warp=lambda V:V+F[0]*(np.interp((V-c)@F[0],d,h)-(V-c)@F[0])[...,None],**k)); p.info.update(r=r.max(),H=d[-1],h0=0.); p.info.update(info or {}); return p
    def ball(s,c,r=.03,n=6,mat='ball',**k): t=np.linspace(-np.pi/2,np.pi/2,5)+[0,-.1,0,0,0]; return s.lathe(np.asarray(c,float),Y,[(r*np.sin(a),r*np.cos(a)) for a in t],n,mat,thin=(),**{'group':'ball',**k})
    def ball_pile(s,c,r=.032,side=3,yaw=0.,n=6):
        """cannon balls in a three-sided pyramid"""
        c=np.asarray(c,float); R=rotY(yaw)
        for l in range(side):
            m=side-l
            for i in range(m):
                for j in range(m-i): x=(i+j/2-(m-1)/2)*2*r; z=(j-(m-1)/3)*r*1.732; s.ball(c+R[0]*x+R[2]*z+Y*(r+l*r*1.633),r*.995,n)
    # ---- roofs
    def hip_roof(s,xc,hw,z0,z1,E,hips=(True,False),over=.07,over_g=.06,rows=5,tw=.15,notch=None,beam=(.066,.050),mat='ridge',kw=None):
        """tiled roof of 45 degrees with its ridge along z over the walls xc-hw..xc+hw, z0..z1; hips = hipped end at z0 and at z1, otherwise a gable with overhang over_g.
        notch = {+1 or -1: (z, height above the eaves)}: room for a cross gable on that side. Returns (ridge height, z of both ridge ends)"""
        ov=over/Q; tl=hw/Q; kw={**dict(rows=rows,tw=tw,over=ov),**(kw or {})}; za,zb=z0-(over if hips[0] else over_g),z1+(over if hips[1] else over_g); g=.004; e=.014; Yr=E+hw
        def deck(O,S,T,poly): s.add(loft(s.mat('deck'),O,np.array([np.cross(S,T),S,T]),[(-.022,np.asarray(poly,float)),(-.0005,np.asarray(poly,float))],0.,group='deck',dens=.25))
        for sd in (1,-1):                                                   # long sides: s = -z on the +x side, +z on the other
            O=np.array([xc+sd*hw,E,0]); S=np.array([0,0,-sd*1.]); T=np.array([-sd*Q,Q,0]); cuts=[]; f=lambda z:-sd*z; lo,hi=sorted((f(za),f(zb)))
            if hips[0]: cuts.append(((sd*1.,Q),-z0-g))                        # z - z0 >= t*Q
            if hips[1]: cuts.append(((-sd*1.,Q),z1-g))
            nt=(notch or {}).get(sd); s.tiles(O,S,T,t1=tl-.012,s0=lo+(0 if hips[0 if sd<0 else 1] else e),s1=hi-(0 if hips[1 if sd<0 else 0] else e),cuts=cuts,notch=None if nt is None else (f(nt[0]),nt[1]/Q,Q),**kw)
            i=ov-.012; q=[[za+e*(not hips[0]),-i],[zb-e*(not hips[1]),-i],[z1-hw if hips[1] else zb-e,tl],[z0+hw if hips[0] else za+e,tl]]; q=[[f(a),b] for a,b in q]; deck(O,S,T,q if sd<0 else q[::-1])
        for k,(h,z,d) in enumerate(((hips[0],z0,-1),(hips[1],z1,1))):
            if not h: continue
            O=np.array([0,E,z]); S=np.array([d*1.,0,0]); T=np.array([0,Q,-d*Q]); c=d*xc; s.tiles(O,S,T,t1=tl-.012,s0=c-hw-over,s1=c+hw+over,cuts=[((1,Q),c+hw-g),((-1,Q),-c+hw-g)],**kw); i=ov-.012; deck(O,S,T,[[c-hw-i*Q,-i],[c+hw+i*Q,-i],[c,tl]])
            for sx in (-1,1):                                               # hip rafters lie over the joint, sunk a little at the top
                n=N([sx*1.,2.,d*1.]); a=np.array([xc+sx*(hw+over*.98),E-over*.98,z+d*over*.98]); b=np.array([xc+sx*.012,Yr-.012,z-d*(hw-.012)]); u=N(b-a); L=np.linalg.norm(b-a); m=L*s.u(.46,.54)
                for p,q in ((0,m+.006),(m-.006,L)): s.beam(a+u*p+n*.026,a+u*q+n*.026,beam[0]*s.u(.96,1.05),beam[1],up=n,mat=mat,ch=.013,capch=.006,mid=False,group='ridge')
        return Yr,(z0+hw if hips[0] else za,z1-hw if hips[1] else zb)
    def ridge_beam(s,a,b,w=.090,h=.070,parts=2,mat='ridge'):
        """timber ridge in a few lengths"""
        a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,parts+1)
        for i in range(parts): p,q=a+(b-a)*t[i],a+(b-a)*t[i+1]; o=N(b-a)*.005; j=Y*s.r(.003); s.beam(p-o+j,q+o-j,w*s.u(.95,1.04),h,mat=mat,ch=.020,capch=.005,mid=False,group='ridge')
    def saddle(s,c,axis,w=.06,L=.10,pitch=Q):
        """iron strap over a ridge (foot of a flag pole); axis = direction of the ridge"""
        c=np.asarray(c,float); a=N(axis); x=np.cross(Y,a); s.beam(c-a*w/2,c+a*w/2,.108,.020,mat='iron',ch=.005,mid=False,wob=0,group='strap')
        for d in (-1,1): p=c+x*d*.048+Y*.002; e=N(x*d*Q-Y*Q); s.beam(p-e*.006,p+e*L*.8,w,.014,up=N(x*d*Q+Y*Q),mat='iron',ch=.003,mid=False,wob=0,group='strap'); n=N(x*d+Y); s.add(loft(s.mat('iron'),p+e*L*.52+n*.005,frame(n),[(0,ngon(6,.010)),(.009,ngon(6,.006))],round=True,cap=(False,True),group='nail',lod2=False,lod1=False))
        s.box(c+Y*.020,(.040,.030,.040),'iron',ch=.005,group='strap')
    # ---- round masonry
    def stack(s,c,rings,n=11,b=.0065,hollow=.12,seat=.010):
        """round chimney or tower of single courses. rings = [(height, radius, material), ...] from below; the last ring is the crown with an open sooty top"""
        c=np.asarray(c,float); y=0.
        for i,(h,r,m) in enumerate(rings):
            r2=rings[i+1][1] if i+1<len(rings) else None; o=np.array([s.r(.002),0,s.r(.002)]); b_=b if m!='brick' else b*.6; j=r*(1+s.r(.012)); base=dict(info=dict(h0=b_*1.41,H=h-2*b_)) 
            if r2 is not None: pr=[(0,j-b_),(b_,j),(h-b_,j),(h,j-b_)]+([(h,r2-seat-.010)] if r2-seat-.010<j-b_-.004 else []); s.lathe(c+Y*y+o,Y,pr,n,m,thin=(0,3),group='stack',**base)
            else:
                ri=j-min(.040,j*.36); s.lathe(c+Y*y+o,Y,[(0,rings[i-1][1]-.012),(0,j-b_),(b_,j),(h-b_,j*1.0),(h,j-b_),(h,ri+b_),(h-b_,ri),(h-.05,ri*.97)],n,m,thin=(2,4,6),group='stack',**base); s.lathe(c+Y*y+o,Y,[(h-.045,ri*1.0),(h-hollow,ri*.92)],n,'soot',cap=(False,True),group='stack',dens=.5) if 0 else s.lathe(c+Y*y+o,Y,[(h-.05,ri*.97),(h-hollow,ri*.86),(h-hollow,.004)],n,'soot',group='stack',dens=.5)
            y+=h
        return y
    def hoop(s,c,r,h=.022,n=12,mat='iron'): """iron band round a stack""";  return s.lathe(c,Y,[(0,r-.006),(0,r+.007),(h,r+.007),(h,r-.006)],n,mat,round=True,group='hoop')
    def furnace(s,c,size=(.32,.32),H=.34,mouth='S',r=.070,sill=.06,rise=.10,rows=3,quoin=.062,light=.9,over=.020):
        """square furnace block of rubble with a glowing arched mouth; returns the height of its top. A stack() goes on top"""
        c=np.asarray(c,float); a,d=size; x0,x1,z0,z1=c[0]-a/2,c[0]+a/2,c[2]-d/2,c[2]+d/2; m=(a if mouth in 'SN' else d)/2; v0=c[1]+sill; sp=v0+rise; t=.040
        W=s.stone_base(x0,x1,z0,z1,c[1],c[1]+H,rows,{mouth:dict(rounds=[(m,sp,r+t-.004)],holes=[(m-r-t+.004,m+r+t-.004,v0-.01,sp)])},quoin=quoin,core=.028); w=W[mouth]
        k=np.linspace(0,np.pi,7); g=np.r_[[[m-r-.004,v0-.01],[m+r+.004,v0-.01]],np.stack([m+(r+.004)*np.cos(k),sp+(r+.004)*np.sin(k)],1)]; s.slab(w,g,-.04,-.0265,'glow',group='win',dens=1.3).info['low']=.24; s.arch(w,m,sp,r,v0,t=t,n=7,jambs=1,proud=.026); s.slab(w,[[m-r-t*.7,sp+r+t*.35],[m+r+t*.7,sp+r+t*.35],[m+r+t*.7,c[1]+H],[m-r-t*.7,c[1]+H]],-.03,.010,'stone',capch=.0095,puff=.16,group='stone')
        s.beam(w.at(m-r-t-.01,v0-.016,.010),w.at(m+r+t+.01,v0-.016,.010),.082,.034,mat='stone',ch=.009,capch=.009,mid=False,puff=.12,group='stone')
        for i in range(4): u=m+r*(-.62+.41*i)+s.r(.006); s.lump(w.at(u,v0+.010,-.004+s.r(.003)),s.u(.017,.022),'glow' if i%2 else 'coal')
        s.box(c+Y*(H+.014),(a+2*over,.034,d+2*over),'stone',ch=.011,puff=.12,jit=.005,group='slab'); s.lights.append((w.at(m,v0+.03,.035),light*r*2.4,(255,112,20))); return H+.031
    # ---- coal, balls, casting
    def lump(s,c,r=.02,mat='coal',**k):
        """angular lump"""
        c=np.asarray(c,float); ax=N([s.r(),1.2,s.r()]); q=ngon(5,1.,s.u(0,6))*(1+(s.rng.random((5,1))-.5)*.4); return s.add(loft(s.mat(mat),c-ax*r*.75,frame(ax),[(0,q*r*.62),(r*.75,q*r),(r*1.5,q*r*.5)],0.,puff=.2,**{'group':'lump',**k}))
    def coal_heap(s,c,rx,rz,h,lumps=16,r=.024,n=10):
        """heap of coal with single lumps on and around it"""
        c=np.asarray(c,float); s.heap(c,rx,rz,h,'coal',n)
        for i in range(lumps):
            a=i*2.39996+s.r(.3); k=np.sqrt((i+.5)/lumps)*1.02; f=h*np.clip((1-k)/.74,0,1)**.8*.9; q=s.u(.7,1.15)*r; s.lump(c+[np.cos(a)*rx*k,f+q*.42 if f>.004 else q*.6,np.sin(a)*rz*k],q)
    def pot(s,c,r=.055,h=.085,n=10,mat='iron',fill='melt'):
        """crucible with a rim and glowing metal; c = middle of the foot"""
        s.lathe(c,Y,[(0,r*.05),(0,r*.62),(h*.16,r*.84),(h*.80,r*.98),(h*.84,r*1.12),(h,r*1.12),(h,r*.88),(h*.84,r*.86)],n,mat,thin=(1,),group='pot'); return s.disc(np.asarray(c,float)+Y*h*.86,r*.90,fill,n,dens=1.5)
    def disc(s,c,r,mat,n=10,t=.004,**k): p=s.add(loft(s.mat(mat),np.asarray(c,float)-Y*t,frame(Y),[(0,ngon(n,r)),(t,ngon(n,r))],round=True,cap=(False,True),**{'group':'disc',**k})); p.info['low']=0.; return p
    def casting_pit(s,c,r=.17,moulds=((0,0),),h=.045,n=12,mr=.052,mh=.10,blocks=11):
        """ring of stones filled with sand; clay moulds stand in it, their mouths full of metal"""
        c=np.asarray(c,float)
        for i in range(blocks):
            a,b=(i+.03)*2*np.pi/blocks,(i+.97)*2*np.pi/blocks; k=r*s.u(.97,1.03); q=np.array([[l*np.cos(t),l*np.sin(t)] for t,l in ((a,r*.76),(a,k),((a+b)/2,k*1.035),(b,k),(b,r*.76))]); s.add(loft(s.mat('stone'),c,frame(Y),[(0,q),(h*s.u(.85,1.15),q)],0.,capch=(0,.009),cap=(False,True),puff=.13,group='pit'))
        s.disc(c+Y*h*.45,r*.80,'sand',n)
        for x,z in moulds:
            f=c+[x,h*.3,z]; s.lathe(f,Y,[(0,mr*1.0),(mh*.55,mr*.92),(mh*.62,mr*1.10),(mh*.78,mr*1.10),(mh*.80,mr*.94),(mh,mr*.88),(mh,mr*.62),(mh*.9,mr*.60)],9,'clay',thin=(3,),group='mould'); s.disc(f+Y*mh*.93,mr*.66,'melt',8,dens=1.5); s.lights.append((f+Y*(mh+.03),.10,(255,112,20)))
    # ---- guns
    def gun_barrel(s,c,ax,L=.46,r=.050,n=11,mat='bronze',trunnions=True):
        """cannon barrel: c = middle of the trunnions, ax = towards the muzzle"""
        c=np.asarray(c,float); a=N(ax); o=c-a*L*.42; f=[(-.075,.004),(-.068,.20),(-.045,.30),(-.022,.18),(-.012,.55),(.0,1.08),(.045,1.10),(.055,.97),(.30,.92),(.31,1.03),(.35,.98),(.355,.86),(.60,.76),(.61,.86),(.635,.85),(.645,.71),(.90,.66),(.945,.86),(1.,.84),(1.,.50),(.93,.47)]
        s.lathe(o,a,[(x*L,k*r) for x,k in f],n,mat,thin=(2,6,10,14),group='gun',dens=1.2); s.lathe(o+a*L*.94,a,[(0,r*.49),(0,.002)],n,'soot',group='gun',dens=.5)
        if trunnions: d=N(np.cross(Y,a)); s.shaft(c-d*(r+.030)-Y*r*.1,c+d*(r+.030)-Y*r*.1,r*.27,mat,8)
        return a
    def cannon(s,c,yaw=0.,L=.46,r=.050,elev=.12,wr=.088):
        """gun on a two-wheeled carriage; c = ground point below the axle, yaw = direction of the muzzle from +x towards -z"""
        c=np.asarray(c,float); R=rotY(yaw); P=lambda x,y,z:c+R[0]*x+Y*y+R[2]*z; w=r*.86+.017; hy=wr+.056
        for sd in (-1,1):
            s.beam(P(.105,wr+.026,sd*w),P(-.36,.032,sd*w*.72),.030,.062,mat='beam',ch=.006,capch=.006,mid=False,group='gunbed'); s.wheel(P(0,wr,sd*(w+.045)),R[2]*sd,wr,.028,.024,8,3,hub=.024); s.strap(P(.045,wr+.012,sd*w),P(.105,wr+.026,sd*w)-P(-.36,.032,sd*w*.72),.030,.062,.020)
        s.beam(P(0,wr,-w-.07),P(0,wr,w+.07),.034,.034,mat='board',mid=False,group='gunbed'); s.beam(P(-.33,.040,-w*.9),P(-.33,.040,w*.9),.040,.036,mat='board',capch=.004,mid=False,group='gunbed'); s.beam(P(-.15,.082,-w*.9),P(-.15,.082,w*.9),.050,.030,mat='board',mid=False,group='gunbed')
        return s.gun_barrel(P(.012,hy+.010,0),R[0]*np.cos(elev)+Y*np.sin(elev),L,r)
    # ---- lifting
    def crane(s,foot,to,H=.44,over=.05,w=.052,drop=.12,load=True):
        """swing crane: post on a stone foot, jib with brace and winding wheel; the rope ends over the ground point 'to', drop = height of the load above the ground"""
        foot=np.asarray(foot,float); to=np.asarray(to,float); d=to-foot; d[1]=0; L=np.linalg.norm(d); d=N(d); sd=np.cross(d,Y); g=dict(group='crane',mid=False); s.box(foot+Y*.030,(.13,.060,.13),'stone',R=np.array([d,Y,np.cross(d,Y)]),ch=.013,puff=.14,jit=.005,group='foot')
        T=foot+Y*H; s.beam(foot+Y*.05,T+Y*.055,w,w,up=d,mat='beam',capch=.009,**g); s.beam(T-d*.075,T+d*(L+over),w*.82,w*.92,mat='board',capch=.008,**g); s.beam(foot+Y*H*.50+d*w*.3,T+d*L*.56-Y*w*.2,w*.66,w*.70,mat='beam',**g); s.strap(T,d,w*.82,w*.92,w+.014); s.strap(foot+Y*.115,Y,w,w,.024,up=d)
        s.wheel(foot+Y*H*.40-d*(w/2+.024),d,.066,.022,.020,6,2,hub=.018); s.shaft(foot+Y*H*.40-d*(w/2+.045),foot+Y*H*.40-d*w*.4,.012,'iron',6)
        p=T+d*L-Y*w*.44; top=foot[1]+drop; s.strap(T+d*L,d,w*.82,w*.92,.022); s.beam(p+Y*.004,np.array([p[0],top+.152,p[2]]),.012,.012,up=d,mat='rope',ch=.002,wob=0,**g)
        if load:
            q=np.array([p[0],top,p[2]]); s.pot(q); 
            for k in (-1,1): s.beam(q+sd*k*.058+Y*.062,q+Y*.158+sd*k*.004,.011,.011,up=d,mat='iron',ch=0.,**g)
            s.box(q+Y*.155,(.026,.022,.026),'iron',ch=.004,group='crane'); s.lights.append((q+Y*.10,.09,(255,112,20)))
        return p
    def shovel(s,foot,top,w=.055):
        """shovel leaning from foot to top"""
        a,b=np.asarray(foot,float),np.asarray(top,float); d=N(b-a); s.beam(a+d*.055,b,.015,.015,mat='honey',mid=False,group='axe'); s.beam(b-N(np.cross(d,Y))*.028,b+N(np.cross(d,Y))*.028,.016,.016,up=d,mat='honey',mid=False,group='axe'); s.beam(a,a+d*.075,w,.007,mat='iron',ch=.002,mid=False,group='axe')
    def cross_gable(s,X1,E,zc,ww,XF,rows=3,over=.055,tw=.14,kw=None):
        """roof of a wing: ridge along x at zc over the walls zc-ww..zc+ww, from the +x slope of a main roof (its wall at X1, same eaves E) to the gable face at XF"""
        ov=over/Q; tb=ww/Q; e=.014; kw={**dict(rows=rows,tw=tw,over=ov),**(kw or {})}
        for sd in (1,-1):
            O=np.array([0,E,zc+sd*ww]); S=np.array([sd*1.,0,0]); T=np.array([0,Q,-sd*Q]); a,b=X1-ww-.04,XF-e; lo,hi=sorted((sd*a,sd*b)); s.tiles(O,S,T,t1=tb-.012,s0=lo,s1=hi,cuts=[((-sd*1.,-Q),-X1-.004)],**kw)
            i=ov-.012; q=[[X1+i*Q,-i],[b,-i],[b,tb],[X1-tb*Q,tb]]; q=[[sd*x,y] for x,y in q]; s.add(loft(s.mat('deck'),O,np.array([np.cross(S,T),S,T]),[(-.022,np.array(q if sd>0 else q[::-1])),(-.0005,np.array(q if sd>0 else q[::-1]))],0.,group='deck',dens=.25))
        return E+ww
