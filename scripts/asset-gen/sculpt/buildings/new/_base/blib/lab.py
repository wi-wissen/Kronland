"""Alchemist's parts: turned shapes, bent pipes, copper domes, still, cauldron, flasks, shelves, tables, herb bundles, round windows,
tiled awning, flue with copper pipe. LB = YB (yard) + B2 (castle) with these methods."""
import numpy as np
from .castle import *
from .yard import YB,rotY
from . import mats as M
class LB(YB,B2):
    def __init__(s,seed=1):
        super().__init__(seed); G_=M.glass
        s.m.update(copper=M.copper(green=.25),dome=M.copper((174,84,44),(98,42,22),(224,142,90),seams=10,green=.55),pipe=M.copper(green=.15),brew=M.brew(),glow=M.glow(),ember=M.glow((255,196,84),(238,108,24),(130,36,12)),sulfur=M.sulfur(),cork=M.flat((176,128,78)),
            gamber=G_((255,216,104),(214,126,36)),ggreen=G_((206,246,112),(58,146,34)),gteal=G_((176,244,206),(34,136,112)),gred=G_((255,170,96),(196,62,26)),
            pgreen=M.potion(),pamber=M.potion((248,176,40),(178,92,16)),pred=M.potion((222,70,34),(140,28,16)),pteal=M.potion((64,196,160),(18,104,84)),pyellow=M.potion((250,226,70),(196,150,24)),
            herb=M.leaf((104,142,52),(58,88,28),(168,196,92)),dry=M.leaf((176,146,70),(116,86,36),(222,194,112)),lead=M.iron((78,70,66),(120,110,104)),iron2=M.iron((112,112,118),(196,196,200)))
    # ---- turned shapes and pipes
    def lathe(s,c,ax,prof,n=12,mat='copper',ph=None,cap=(False,False),up=Y,round=True,info=None,**k):
        """solid of revolution. prof = [(height, radius), ...] in drawing order: up the outside, over the rim and down inside works too"""
        c=np.asarray(c,float); F=frame(ax,up); h=np.array([p[0] for p in prof],float); r=np.array([max(p[1],.0015) for p in prof]); d=np.r_[0,np.cumsum(np.maximum(np.hypot(np.diff(h),np.diff(r)),1e-5))]; ph=s.u(0,1) if ph is None else ph
        p=s.add(loft(s.mat(mat),c,F,[(x,ngon(n,q,ph)) for x,q in zip(d,r)],0.,round=round,cap=cap,warp=lambda V:V+F[0]*(np.interp((V-c)@F[0],d,h)-(V-c)@F[0])[...,None],**k)); p.info.update(r=r.max(),H=d[-1],h0=0.); p.info.update(info or {}); return p
    def pipe(s,pts,r=.018,n=6,mat='pipe',bend=.04,k=2,cap=(False,False),bands=(),taper=1.,**kw):
        """round pipe along a polyline, corners rounded with radius 'bend' in k steps; bands = positions 0..1 of iron rings"""
        P=[np.asarray(p,float) for p in pts]; Q=[P[0]]
        for a,b,c in zip(P[:-2],P[1:-1],P[2:]):
            u,v=N(a-b),N(c-b); t=min(bend,.48*np.linalg.norm(a-b),.48*np.linalg.norm(c-b)); p0,p1=b+u*t,b+v*t; Q+=[(1-x)**2*p0+2*x*(1-x)*b+x*x*p1 for x in np.linspace(0,1,k+1)]
        Q=np.array(Q+[P[-1]]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; T=N(np.gradient(Q,L,axis=0)); T[0]=N(Q[1]-Q[0]); T[-1]=N(Q[-1]-Q[-2]); f=frame(T[0]); F=[]
        for t in T: x=N(f[1]-t*(f[1]@t)); f=np.array([t,x,np.cross(t,x)]); F.append(f)
        F=np.array(F); ip=lambda x,A:np.stack([np.interp(x,L,A[:,j]) for j in range(3)],-1)
        w=lambda V:ip(V[...,0],Q)+ip(V[...,0],F[:,1])*V[...,1:2]+ip(V[...,0],F[:,2])*V[...,2:3]
        p=s.add(loft(s.mat(mat),(0,0,0),np.eye(3),[(x,ngon(n,r*(1+(taper-1)*x/L[-1]))) for x in L],0.,round=True,cap=cap,warp=w,**{'group':'pipe',**kw}))
        for b in bands: x=b*L[-1]; c=ip(np.array(x),Q); a=N(ip(np.array(x),T)); s.lathe(c-a*.008,a,[(0,r*.9),(.003,r+.008),(.015,r+.008),(.018,r*.9)],6,'iron',group='band',lod2=False)
        return p
    # ---- roofs and stacks
    def dome(s,c,r,H,n=12,ring=.030,finial=.10,mat='dome',lip=.030,stone=True):
        """copper dome on a round tower: stone ring, onion-shaped cap, turned finial. c = middle on top of the wall; returns the tip height"""
        c=np.asarray(c,float); y=0.
        if stone:
            s.collar(c,r+lip,ring,n); y=ring
        t=np.linspace(0,1,7); rr=(r+.004)*np.cos(t*np.pi/2)**.72*(1+.05*np.sin(t*np.pi)); hh=H*np.sin(t*np.pi/2)**1.06+H*.10*t**4; pr=[(0,r+.004)]+[(.012+h,max(q,.020)) for h,q in zip(hh,rr)]; s.lathe(c+Y*(y-.002),Y,pr,n,mat,ph=np.pi/2+np.pi/n,group='dome',thin=(2,6)); top=y+.010+hh[-1]
        s.lathe(c+Y*(top-.008),Y,[(0,.034),(.008,.036),(.018,.022),(finial*.36,.013),(finial*.52,.026),(finial*.68,.017),(finial,.002)],6,'pipe',group='finial'); return top-.008+finial
    def drum(s,c,prof,rows,nb=9,n=10,mat=None):
        """round tower wall in one piece with painted courses; prof = [(height, inner radius), ...]"""
        k=f'drum{rows}_{nb}'; s.m.setdefault(k,M.courses(((138,120,104),(124,107,92),(150,131,112),(130,114,100)),(198,176,150),(76,64,54),(88,74,62),nb=nb,sub=rows,j=.24,jw=.0044)); q=1/np.cos(np.pi/n); return s.lathe(c,Y,[(h,r*q) for h,r in prof],n,mat or k,ph=np.pi/2+np.pi/n,group='drum')
    def drum_walls(s,c,r,n=10):
        """the flat faces of a drum as wall planes, number 0 looks along +z"""
        hl=r*np.tan(np.pi/n); W=[]
        for i in range(n): a=2*np.pi*i/n; o=H_(np.sin(a),0,np.cos(a)); u=H_(np.cos(a),0,-np.sin(a)); W.append(Wall(H_(c[0],0,c[2])+o*r-u*hl,u))
        return W
    def collar(s,c,r,h,n=10,nb=13,b=.007,depth=.05):
        """projecting ring of stones round a drum"""
        s.m.setdefault('collar',M.courses(((150,131,112),(138,120,104),(160,142,122),(130,114,100)),(206,184,156),(84,70,58),(88,74,62),nb=nb,j=.16,jw=.0044)); q=1/np.cos(np.pi/n)
        return s.lathe(c,Y,[(0,(r-depth)*q),(0,(r-b)*q),(b,r*q),(h-b,r*q),(h,(r-b)*q),(h,(r-depth)*q)],n,'collar',ph=np.pi/2+np.pi/n,group='ring',info=dict(h0=depth-b,H=1.414*b*2+h-2*b))
    def shoulder(s,c,r0,r1,H,n=12,mat='dome'):
        """copper skirt between a wide drum (r0) and the narrower one on it (r1)"""
        t=np.linspace(0,1,5); return s.lathe(c,Y,[(0,r0)]+[(.008+H*np.sin(x*np.pi/2),r1+(r0-r1)*np.cos(x*np.pi/2)**.9) for x in t],n,mat,ph=np.pi/2+np.pi/n,group='dome')
    def flue(s,c,size=.15,H=.42,rows=6,pipe=(.046,.36),taper=.86):
        """square stone stack with a cap, a copper pipe with iron bands on it, open and sooty at the top; returns the height of the mouth"""
        c=np.asarray(c,float); h=H/rows; s.box(c+Y*(H/2-.01),(size*taper*.7,H-.03,size*taper*.7),'mortar',ch=0.,group='core')
        for r in range(rows):
            top=r==rows-1; a=size*(1+(taper-1)*r/max(rows-1,1))*(1.22 if top else 1.); t=a*.36; fl=r%2
            for i in range(4):
                g=i*np.pi/2; e=np.array([np.cos(g),0,np.sin(g)]); f=np.array([-np.sin(g),0,np.cos(g)]); L=a-t; ctr=c+Y*(h*(r+.5))+e*(a/2-t/2)+f*(t/2)*(1 if fl else -1); s.box(ctr,(t*s.u(.95,1.04),h-.003,L-.003),'stone',R=np.array([e,Y,np.cross(e,Y)]),ch=0.,capch=(0.,.010),puff=.14,jit=.004,group='chim')
        r,L=pipe; b=c+Y*(H-.004); s.box(b+Y*.004,(size*.9,.012,size*.9),'mortar',ch=0.,group='core'); s.lathe(b,Y,[(0,r+.022),(.012,r+.020),(.026,r+.004),(L*.82,r*.94),(L*.90,r*1.30),(L,r*1.42),(L,r*1.18),(L*.90,r*1.02)],10,'pipe',group='flue',thin=(1,)); s.lathe(b,Y,[(L*.905,r*1.04),(L*.86,.004)],10,'dark',group='flue')
        for x in (.30,.62): s.lathe(b+Y*L*x,Y,[(0,r*.9),(.003,r+.009),(.021,r+.009),(.024,r*.9)],8,'iron',group='band')
        return H-.004+L
    def awning(s,w,u0,u1,v,depth=.17,drop=.12,rows=2,tw=.12,brackets=None,kw=None):
        """tiled pent roof on a wall: v = height of the wall plate; carried by brackets at the given u"""
        O=w.at(0,v-drop,depth); T=N(-w.N*depth+Y*drop); L=np.hypot(depth,drop); s.tiles(O,w.U,T,t1=L-.004,rows=rows,tw=tw,s0=u0,s1=u1,over=.022,**(kw or {})); s.deck(O,w.U,T,[[u0+.006,-.012],[u1-.006,-.012],[u1-.006,L],[u0+.006,L]])
        s.beam(w.at(u0-.012,v+.026,.018),w.at(u1+.012,v+.026,.018),.036,.036,up=w.N,mat='board',ch=0.,mid=False,group='awn')
        s.beam(w.at(u0+.004,v-drop-.036,depth-.026),w.at(u1-.004,v-drop-.036,depth-.026),.034,.034,mat='beam',capch=.005,mid=False,group='awn')
        for u in (u0+.030,u1-.030) if brackets is None else brackets:
            s.beam(w.at(u,v-drop-.040,-.01),w.at(u,v-drop-.040,depth-.012),.034,.032,mat='beam',ch=0.,mid=False,group='awn'); s.beam(w.at(u,v-drop-.19,.004),w.at(u,v-drop-.05,depth-.055),.028,.028,up=w.U,mat='beam',ch=0.,mid=False,group='awn')
        for u in (u0-.004,u1+.004): s.beam(w.at(u,v+.014,.004),w.at(u,v-drop-.012,depth+.024),.040,.028,up=w.U,mat='beam',ch=0.,mid=False,group='awn')
    # ---- windows
    def oculus(s,w,u,v,r=.07,glass='gamber',t=.026,n=10,proud=.024,mat='stone',bars='beam'):
        """round window: ring of small stones, lit coloured glass, cross bars"""
        a=np.arange(10)*2*np.pi/10; s.slab(w,np.stack([u+(r+.004)*np.cos(a),v+(r+.004)*np.sin(a)],1),-.01,.004,glass,group='win',shut=False,oc=True)
        s.strip(w,(u,v-r),(u,v+r),.011,.013,.012,bars,ch=0.,mid=False,group='win'); s.strip(w,(u-r,v),(u+r,v),.011,.011,.012,bars,ch=0.,mid=False,group='win')
        s.m.setdefault('voussoir',M.courses(((150,131,112),(138,120,104),(160,142,122),(130,114,100)),(206,184,156),(84,70,58),(88,74,62),nb=n,j=.12,jw=.0040)); s.lathe(w.at(u,v),w.N,[(0,r+t),(proud-.002,r+t-.003),(proud-.003,r+.003),(.006,r-.001)],12,'voussoir',group='ocu',info=dict(h0=-1.,H=9.,r=r+t*.6))
    # ---- vessels
    def flask(s,c,h=.10,kind='round',mat='pgreen',n=6,cork=True,**k):
        """glass vessel standing on c. kind: round (long neck), cone, bottle, jar"""
        S=dict(round=[(0,.16),(.05,.32),(.24,.42),(.42,.34),(.55,.13),(.90,.11),(1.,.16)],cone=[(0,.38),(.05,.42),(.60,.13),(.88,.11),(1.,.16)],bottle=[(0,.22),(.05,.25),(.55,.25),(.70,.12),(.92,.10),(1.,.14)],jar=[(0,.28),(.05,.33),(.66,.33),(.80,.24),(.88,.27),(1.,.26)])[kind]
        c=np.asarray(c,float); s.lathe(c,Y,[(a*h,b*h) for a,b in S],n,mat,cap=(False,True),info=dict(H=sum(np.hypot(np.diff([a*h for a,_ in S]),np.diff([b*h for _,b in S])))),**{'group':'flask','thin':(1,len(S)-2),'dens':1.2,**k})
        if cork: r=S[-1][1]*h*.72; s.lathe(c+Y*h*.97,Y,[(0,r),(.13*h,r*1.12)],5,'cork',cap=(False,True),group='cork',lod2=False,lod1=False)
    def still(s,c,out,H=.20,r=.105,n=10,pr=.017):
        """copper still (alembic): onion body on c, helmet, swan neck pipe that runs down to the point 'out'"""
        c=np.asarray(c,float); s.lathe(c,Y,[(0,r*.62),(H*.06,r*.80),(H*.30,r*1.0),(H*.48,r*.97),(H*.68,r*.70),(H*.80,r*.42),(H*.92,r*.40)],n,'copper',group='still',thin=(1,)); s.lathe(c+Y*H*.40,Y,[(0,r*.96),(0,r*1.05),(.014,r*1.05),(.014,r*.96)],n,'iron',group='band')
        s.lathe(c+Y*H*.88,Y,[(0,r*.44),(.012,r*.50),(H*.16,r*.60),(H*.34,r*.48),(H*.41,r*.27),(H*.42,r*.02)],n,'copper',group='still'); o=np.asarray(out,float); t=c+Y*H*1.32; d=N((o-c)*[1,0,1]); s.pipe([t-Y*.03+d*.0,t+Y*.055+d*.035,t+Y*.050+d*.115,o+Y*.06-d*.03,o],pr,6,'pipe',bend=.05,bands=(.125,.42),taper=.85,group='still')
        for i in range(4): a=np.pi/4+i*np.pi/2; e=H_(np.cos(a),0,np.sin(a)); s.lathe(c+Y*H*.435+e*r*1.03,e,[(0,.008),(.007,.004)],5,'iron2',cap=(False,True),group='nail',lod2=False,lod1=False)
    def oven(s,c,size=(.24,.24),H=.19,mouth='S',r=.050,rows=3,quoin=.06,mat='stone'):
        """low square furnace with a glowing arched mouth; returns the height of its top"""
        c=np.asarray(c,float); a,d=size; x0,x1,z0,z1=c[0]-a/2,c[0]+a/2,c[2]-d/2,c[2]+d/2; m=(a if mouth in 'SN' else d)/2; v0=c[1]+.022; sp=v0+.050; t=.028
        s.m.setdefault('ovenst',M.rubble(H/rows,.062,c[1],j=.20,jw=.0036)); W=dict(S=Wall((x0,0,z1),(1,0,0)),E=Wall((x1,0,z1),(0,0,-1)),N=Wall((x1,0,z0),(-1,0,0)),W=Wall((x0,0,z0),(0,0,1))); w=W[mouth]; k=np.linspace(0,np.pi,7); g=np.r_[[[m-r-.004,v0-.02],[m+r+.004,v0-.02]],np.stack([m+(r+.004)*np.cos(k),sp+(r+.004)*np.sin(k)],1)]
        s.add(loft(s.mat('mortar'),(c[0],c[1],c[2]),frame(Y),[(0,rect(d-.006,a-.006)),(H,rect(d-.006,a-.006))],0.,group='core',dens=.3))
        for n_,q in W.items(): l=a if n_ in 'SN' else d; s.slab(q,[[0,c[1]],[l,c[1]],[l,c[1]+H],[0,c[1]+H]],-.0006,.0004,'ovenst',group='oven')
        s.slab(w,g,-.01,.003,'glow',group='win',dens=1.3,shut=False).info['low']=.24; s.arch(w,m,sp,r,c[1],t=t,n=7,jambs=1,proud=.018)
        for u,q in ((-.45,.016),(.30,.018)): s.log(w.at(m+r*u,v0-.006,.0),w.at(m+r*u*.4,v0+.002,.042),q*.7,5,0,mid=False,bev=0,lod2=False)
        s.box(c+Y*(H+.012),(a+.030,.028,d+.030),'stone',ch=.010,puff=.14,jit=.004,group='slab'); return H+.026
    def cauldron(s,c,r=.09,n=10,brew='brew',fire=True):
        """iron cauldron with a glowing brew on three legs over a small fire ringed with stones"""
        c=np.asarray(c,float); y=.050; H=r*1.25; s.lathe(c+Y*y,Y,[(0,r*.45),(H*.14,r*.80),(H*.42,r*1.0),(H*.70,r*.93),(H*.86,r*.80),(H*.90,r*.94),(H*1.0,r*.94),(H*1.0,r*.78),(H*.84,r*.74)],n,'iron',group='cauld',thin=(1,)); p=s.lathe(c+Y*(y+H*.86),Y,[(0,r*.77),(.0045,r*.40),(.006,.006)],n,brew,cap=(False,True),group='brew',dens=1.5); p.info['r']=r*.77
        for i in range(3): a=.5+i*2*np.pi/3; e=H_(np.cos(a),0,np.sin(a)); s.beam(c+e*r*1.02-Y*.0,c+e*r*.74+Y*(y+H*.30),.020,.020,up=e,mat='iron',mid=False,ch=.004,group='cauld')
        for a in (.0,np.pi): e=H_(np.cos(a+.9),0,np.sin(a+.9)); s.pipe([c+e*r*.92+Y*(y+H*.62)+np.cross(e,Y)*.022,c+e*r*1.24+Y*(y+H*.58)+np.cross(e,Y)*.022,c+e*r*1.24+Y*(y+H*.58)-np.cross(e,Y)*.022,c+e*r*.92+Y*(y+H*.62)-np.cross(e,Y)*.022],.006,5,'iron',bend=.014,k=2,group='cauld',lod2=False)
        for i in range(3): p=c+Y*(y+H*.90)+H_(s.r(r*.42),0,s.r(r*.42)); s.lathe(p-Y*.006,Y,[(0,.012),(.007,.010),(.012,.001)],6,brew,group='brew',lod2=False,lod1=False).info['r']=.05
        if fire:
            s.lathe(c,Y,[(0,r*.62),(.016,r*.5),(.026,.004)],9,'ember',group='brew',info=dict(cy=0,cz=0,w=r*2,h=r*2,low=0.))
            for i in range(6): a=i*2*np.pi/6+s.r(.1); e=H_(np.cos(a),0,np.sin(a)); q=s.u(.034,.046); s.box(c+e*r*1.30+Y*q*.36,(q*.9,q*.8,q*1.35),'stone',R=np.array([e,Y,np.cross(e,Y)]),ch=0.,capch=(0.,.010),puff=.3,jit=.004,group='pebble')
            for a in (.3,1.6,2.8,4.4): e=H_(np.cos(a),0,np.sin(a)); s.log(c+e*r*.95+Y*.016,c+e*r*.15+Y*.032,.010,5,0,mid=False,bev=0,lod2=False)
    def curb(s,p0,p1,H=.15,T=.062,cope=.036,seg=.21,rh=.057,mat='curb'):
        """low yard wall: small painted rubble on both faces, separate cope stones on top; p = points on the ground"""
        s.m.setdefault(mat,M.rubble(rh,.095)); p0,p1=np.asarray(p0,float),np.asarray(p1,float); L=np.linalg.norm(p1-p0); a=(p1-p0)/L; R=np.array([a,Y,np.cross(a,Y)]); h=H-cope
        for q,d in ((p0,a),(p1,-a)): w=Wall(q-np.cross(d,Y)*0,d); s.slab(w,[[0,0],[L,0],[L,h],[0,h]],0,T*.43,mat,group='lowwall')
        n=max(1,round(L/seg)); w=np.array([s.u(.68,1.35) for _ in range(n)]); w*=L/w.sum(); x=0
        for d in w: s.box(p0+a*(x+d/2)+Y*(h+cope/2),(d-.003,cope*s.u(.94,1.10),T*s.u(.97,1.08)),'stone',R=R,ch=0.,capch=(0.,.011),puff=.22,jit=.0045,group='lowwall'); x+=d
    # ---- furniture and herbs
    def table(s,c,yaw=0.,L=.30,W=.14,H=.15,shelf=True):
        """work table; returns the height of its top"""
        c=np.asarray(c,float); R=rotY(yaw); t=.022
        for sx in (-1,1):
            for sz in (-1,1): p=c+R[0]*sx*(L/2-.024)+R[2]*sz*(W/2-.020); s.beam(p,p+Y*(H-t+.002),.028,.028,up=R[0],mat='beam',mid=False,ch=0.,group='table')
        for i in (-1,1): s.beam(c+Y*(H-t/2)-R[0]*L/2+R[2]*i*W/4,c+Y*(H-t/2)+R[0]*L/2+R[2]*i*W/4,W/2-.002,t,mat='board',mid=False,ch=0.,capch=.004,group='table')
        if shelf: s.beam(c+Y*H*.36-R[0]*(L/2-.02),c+Y*H*.36+R[0]*(L/2-.02),W-.05,.014,mat='board',mid=False,ch=.003,group='table',lod2=False)
        return H
    def shelf(s,w,u0,u1,v,d=.075,items=(),n=6):
        """wall shelf on two brackets with vessels: items = [(kind, height, material), ...]"""
        s.beam(w.at(u0,v,d/2),w.at(u1,v,d/2),d,.016,mat='board',mid=False,ch=.004,group='shelf')
        for u in (u0+.03,u1-.03): s.beam(w.at(u,v-.055,.004),w.at(u,v-.006,d*.75),.016,.016,up=w.U,mat='beam',mid=False,ch=0.,group='shelf',lod2=False)
        for i,(k,h,m) in enumerate(items): s.flask(w.at(u0+(u1-u0)*(i+.5)/len(items)+s.r(.004),v+.008,d*.52),h,k,m,n,cork=False,lod2=False)
    def herbs(s,top,L=.09,r=.024,mat='herb',n=5):
        """bundle hanging head down from 'top', tied with rope"""
        top=np.asarray(top,float); a=N(H_(s.r(.10),-1,s.r(.10))); s.lathe(top,a,[(0,.004),(L*.24,r*.24),(L*.55,r*.62),(L*.92,r*1.10),(L*1.0,r*.85),(L*.86,r*.2)],n+1,mat,round=False,group='herb'); s.lathe(top+a*L*.16,a,[(0,r*.36),(L*.10,r*.36)],n,'rope',group='herb',lod2=False)
    def cask(s,c,r=.055,H=.12,fill='sulfur'):
        """open barrel with a heap in it"""
        c=np.asarray(c,float); s.barrel(c,r,H,fine=False); s.lathe(c+Y*H*.90,Y,[(0,r*.76),(.42*r,r*.50),(.76*r,.003)],7,fill,round=False,group='heap')
    def open_sack(s,c,r=.05,H=.085,fill='sulfur'):
        """sack with rolled rim and a heap in it"""
        c=np.asarray(c,float); n=8; s.lathe(c,Y,[(0,r*.86),(H*.35,r*1.06),(H*.82,r*.80),(H*1.02,r*.92),(H*.98,r*.68)],n,'sack',group='sack'); s.lathe(c+Y*H*.93,Y,[(0,r*.76),(r*.36,r*.48),(r*.68,.003)],n,fill,round=False,group='heap')
