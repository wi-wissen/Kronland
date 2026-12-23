"""Banker's parts: white ashlar strongroom with corner piers and iron corner fittings, round vault door, barred windows, golden domes,
counter window, colonnade on a curved plan, chests, scales, coins. All measures of the VB methods written here are in TILES (T = tiles -> model units)."""
import numpy as np
from .forge import *
from . import mats as M, bake as BK
from .mats import mix,ss,fbm,vn,A,Mat
KU=.58                                                                          # model units per tile (all paint and bevels of the library are tuned to them)
T=lambda *a:np.array(a[0] if len(a)==1 else a,float)*KU
SUN=N(A(16,30,26)); EYE=N(A(.378,.809,.45)); HV=N(SUN+EYE)
def gold(base=(210,138,38),dark=(108,56,16),light=(248,196,92),spark=(255,243,196),seams=0,plates=0,k=1.,edge=1.):
    """painted gilded metal: colour follows the direction of the face like a reflection (bright sky, dark horizon, warm bounce below), one sharp sun glint, beaten dents, plate seams"""
    def seam(c,L):
        th=(np.arctan2(L[:,2],L[:,1])/2/np.pi)*seams; r=np.hypot(L[:,1],L[:,2]); a=np.abs(th-np.round(th))*2*np.pi/seams*r; q=L[:,0]/max(c.info.get('pl',.1),1e-6)+.5*(np.floor(th+.5)%2); b=np.abs(q-np.round(q))*c.info.get('pl',.1); return a,b,np.floor(q+.5)*7+np.floor(th+.5)*13
    def col(c):
        n=N(c.N+.16*np.stack([vn(c.P,24,c.seed+i)-.5 for i in range(3)],1)); y=n[:,1]; g=(n*HV).sum(1); m=fbm(c.P,(12,12,12),c.seed)
        o=mix(np.tile(A(*base)*.86,(len(y),1)),A(*dark),ss(.02,.16,y)*ss(.50,.26,y)*.72); o=mix(o,A(*base),ss(.34,.62,y)); o=mix(o,A(*light),ss(.62,.99,g)*.74); o=mix(o,A(*spark),ss(.955,.988,g)*.92)
        o=mix(o,A(*dark)*1.15,ss(.56,.82,m)*.30); o=mix(o,A(255,226,150),ss(.60,.72,vn(c.P,(9,38,9),c.seed+4))*ss(.2,.6,y)*.18)
        if seams and plates:
            a,b,i=seam(c,c.L); t=np.modf(np.abs(np.sin(i*12.99)*4375.85))[0]; o=o*(1+.13*(t-.5))[:,None]; o=mix(o,A(*dark),ss(.0065,.0025,b)*.62); o=mix(o,A(*spark),np.exp(-((b-.0095)/.003)**2)*.40)
        return o
    def rel(c,L): return .004*k*(fbm(L,24,c.seed)-.5)+(.004*ss(.001,.006,seam(c,L)[1]) if seams and plates else 0)
    m=Mat(col,rel,A(*spark),.75*edge,.0055,(.56,.36,.20),.80); return m
def coins(base=(226,158,48),dark=(128,70,20),light=(255,226,130)):
    """heap of coins: little bright discs with dark gaps"""
    def d(c,L,f): q=c.P[:,[0,2]]*f+c.P[:,1:2]*f*.6; i=np.floor(q); r=q-i-.5+.24*np.stack([np.sin(i[:,0]*7.1+i[:,1]*3.3),np.cos(i[:,0]*2.7+i[:,1]*5.9)],1); return np.hypot(r[:,0],r[:,1])
    def col(c): a=d(c,c.L,34); o=mix(np.tile(A(*base),(len(a),1)),A(*light),ss(.30,.10,a)*.75); o=mix(o,A(*light),np.exp(-((a-.36)/.05)**2)*.5); return mix(o,A(*dark),ss(.42,.52,a)*.8)
    return Mat(col,lambda c,L:.010*ss(.5,.36,d(c,L,34)),None,0.,.01,(.66,.44,.26),.6)
def stack(base=(224,156,46),dark=(130,72,20),light=(255,228,136)):
    """pile of coins, one line per coin"""
    def col(c): y=c.P[:,1]*105; t=np.abs(y-np.round(y))*2; o=mix(np.tile(A(*base),(len(y),1)),A(*dark),ss(.72,.98,t)*.75*(1-ss(.6,.9,c.N[:,1]))); return mix(o,A(*light),ss(.6,.95,c.N[:,1])*.75+ss(.45,.1,t)*.25)
    return Mat(col,None,A(*light),.6,.005,(.66,.44,.26),.7)
W_=((232,222,200),(222,211,188),(238,229,209),(227,214,188),(233,221,195))
def ashlar(base=W_,light=(255,250,234),dark=(188,170,138),var=.10):
    """pale cream limestone, smooth, with soft warm stains"""
    def col(c):
        r=np.random.default_rng(c.seed); b=A(*base[int(r.integers(len(base)))])*(1+var*(r.random()-.5)); q=c.P; o=np.tile(b,(len(q),1)); o=mix(o,A(*dark),ss(.50,.84,fbm(q,11,c.seed+2))*.42); o=mix(o,A(*light),ss(.52,.85,vn(q,14,c.seed+4))*.45); o=mix(o,A(204,176,128),ss(.62,.80,fbm(q,(16,7,16),c.seed+7))*.28); return o*(1+.07*(vn(q,48,c.seed+3)-.5))[:,None]
    return Mat(col,lambda c,L:.005*(fbm(L,22,c.seed+2)-.5)+.0015*(vn(L,70,c.seed+3)-.5),A(*light),.75,.010,(.66,.55,.42),.74)
class VB(SB):
    def __init__(s,seed=1):
        super().__init__(seed); a=ashlar(); s.m.update(stone=a,cap=ashlar(((242,234,216),(236,227,206),(246,239,223))),paving=ashlar(((214,201,174),(204,190,162),(222,210,184)),dark=(170,150,116)),step=ashlar(((226,216,194),(216,204,180),(231,222,201)),dark=(172,152,118)),mortar=M.mortar((158,136,104)),
            gold=gold(seams=12,plates=1),goldrib=gold((224,158,54),edge=1.15),goldlo=gold((206,136,40)),coins=coins(),stack=stack(),coin=gold((226,152,42),(120,64,18),(255,214,112),edge=1.25),vault=M.iron((86,81,78),(190,178,164)),rim=M.iron((132,124,116),(222,212,196)),gold10=gold(seams=10,plates=1),coinbed=M.mortar((206,134,40)),iron=M.iron((74,67,58),(166,154,138)),stud=M.iron((112,106,102),(214,204,190)),dim=M.glass((255,196,92),(150,78,30)),inside=M.flat((88,54,30)),chest=M.worn(M.wood((138,74,34),(84,42,18),(214,138,74)),k=.35))
        for k in ('iron','vault'): s.m[k].st=.8
    # ---- primitives in tiles
    def bx(s,x0,x1,y0,y1,z0,z1,mat='stone',ch=.018,jit=.004,**k): return s.box(T((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),T(x1-x0,y1-y0,z1-z0),mat,ch=ch*KU,**{**dict(jit=jit*KU,puff=.12,group='blk'),**k})
    def bm(s,p,q,w,h,**k): return s.beam(T(p),T(q),w*KU,h*KU,**{**dict(mid=False),**k})
    def turned(s,c,prof,n=10,mat='stone',ax=Y,**k): return s.lathe(T(c),ax,[(a*KU,r*KU) for a,r in prof],n,mat,**k)
    def ring(s,c,h0,h1,y0,y1,t,n,turn_=0,mat='stone',**k): s.course(T(c),T((h0,h0)),T(c),T((h1,h1)),y0*KU,y1*KU,t=t*KU,n=n,turn_=turn_,mat=mat,**k)
    # ---- strongroom
    def cube(s,c,h,ys,pier=.34,proud=.06,open=None,bands=(),studs=(-.09,.09),size=(.36,.50),base=True):
        """square room round c (plan) with half width h, ys = heights of the courses; walls between corner piers of whole blocks, iron fittings on the piers. open = holes and rounds per side S,E,N,W in tiles, u from the left end of the wall"""
        x,z=c; o=open or {}; L=2*h; i0=len(s.parts); W=dict(S=Wall(T(x-h,0,z+h),(1,0,0)),E=Wall(T(x+h,0,z+h),(0,0,-1)),N=Wall(T(x+h,0,z-h),(-1,0,0)),W=Wall(T(x-h,0,z-h),(0,0,1)))
        s.box(T(x,(ys[0]+ys[-1])/2,z),T(L-.02,ys[-1]-ys[0],L-.02),'mortar',ch=0.,group='core',dens=.6); hs=np.diff(ys)
        for n,w in W.items():
            q=o.get(n,{}); s.stones(w,(pier-proud)*KU,(L-pier+proud)*KU,ys[0]*KU,ys[-1]*KU,len(hs),hs=hs*KU,size=T(size),proud=(.0,.012),gap=.006,depth=.005,holes=[tuple(T(a)) for a in q.get('holes',())],rounds=[tuple(T(a)) for a in q.get('rounds',())])
        for sx in (-1,1):
            for sz in (-1,1):
                a,b=x+sx*(h+proud-pier/2),z+sz*(h+proud-pier/2)
                for r,(y0,y1) in enumerate(zip(ys[:-1],ys[1:])): e=pier/2+(.045 if r==0 and base else 0)+s.r(.008); s.bx(a-e,a+e,y0+.004,y1-.004,b-e,b+e,'cap' if r%2 else 'stone',ch=.024,group='pier')
                for y in bands:
                    e=pier/2+.022; s.bx(a-e,a+e,y,y+.085,b-e,b+e,'iron',ch=.0,jit=0,group='iron')
                    for (dx,dz) in ((sx,0),(0,sz)):
                        for t in studs: s.stud((a+dx*e+dz*t*0+(t if dz else 0),y+.043,b+dz*e+(t if dx else 0)),(dx,0,dz),.021)
        return W
    def stud(s,c,n,r=.022,h=.018,mat='stud'): return s.lathe(T(c),np.asarray(n,float),[(0,r*KU),(h*KU,r*.45*KU)],4,mat,cap=(False,True),round=False,group='nail',lod2=False,lod1=False)
    def piercap(s,x,z,y,e=.21,H=.24): s.bx(x-e,x+e,y,y+.11,z-e,z+e,'cap',ch=.022,group='pier'); e-=.025; q=lambda k:[T(x+a*k*e,z+b*k*e) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]; s.blk(q(1.),q(.30),(y+.108)*KU,(y+H)*KU,'cap',cc=.006,group='pier')
    def barred(s,w,u,v,a=.22,h=.30,bars=2,f=.085,arch=False,key=None):
        """tiny barred window in a thick stone frame; centre (u,v)"""
        U=lambda *q:tuple(T(q))
        with s.share('bar',a,h,f,arch):
            r=a/2; t=np.linspace(0,np.pi,7); g=[[u-r,v-h/2],[u+r,v-h/2],[u+r,v+h/2],[u-r,v+h/2]] if not arch else np.r_[[[u-r,v-h/2],[u+r,v-h/2]],np.stack([u+r*np.cos(t),v+h/2-r+r*np.sin(t)],1)]
            s.slab(w,T(g),-.004,.004,'dim',group='win',shut=False)
            sl=lambda q,d,m='cap':s.slab(w,T(q),-.004,d*KU,m,capch=.008,puff=.12,group='frame')
            hh=h/2-(r if arch else 0)
            for sd in (-1,1): x0,x1=sorted((u+sd*r,u+sd*(r+f))); sl([[x0,v-h/2],[x1,v-h/2],[x1,v+hh],[x0,v+hh]],.055)
            sl([[u-r-f*1.35,v-h/2-f],[u+r+f*1.35,v-h/2-f],[u+r+f*1.35,v-h/2-.004],[u-r-f*1.35,v-h/2-.004]],.085)
            if arch:
                k=3
                for i in range(k): a0,a1=np.pi*i/k+.02,np.pi*(i+1)/k-.02; am=(a0+a1)/2; R=r+f*(1.35 if i==k//2 else 1.); y=v+h/2-r; sl([[u+R*np.cos(a0),y+R*np.sin(a0)],[u+R*np.cos(am),y+R*np.sin(am)],[u+R*np.cos(a1),y+R*np.sin(a1)],[u+r*np.cos(a1),y+r*np.sin(a1)],[u+r*np.cos(a0),y+r*np.sin(a0)]],.07 if i==k//2 else .055)
            else: sl([[u-r-f,v+h/2+.004],[u+r+f,v+h/2+.004],[u+r+f*.7,v+h/2+f*1.15],[u-r-f*.7,v+h/2+f*1.15]],.07)
            for i in range(bars): x=u-r+a*(i+1)/(bars+1); s.strip(w,U(x,v-h/2),U(x,v+h/2-(0 if not arch else r*.2)),.030*KU,.036*KU,.03*KU,'iron',ch=0.,mid=False,group='win')
            s.strip(w,U(u-r,v),U(u+r,v),.028*KU,.028*KU,.03*KU,'iron',ch=0.,mid=False,group='win')
    def vault_door(s,w,u,v,r=.45,f=.15):
        """round strongroom door in a ring of wedge stones: iron disc with raised rim, studs, bolts and a golden hand wheel"""
        P=lambda a,l,d=0.:w.at(*(T(u+l*np.cos(a),v+l*np.sin(a))),d*KU); n=11
        for i in range(n):
            a0=np.pi/2-np.pi/n+2*np.pi*i/n+.018; a1=a0+2*np.pi/n-.036; am=(a0+a1)/2; R=r+f*(1.22 if i==0 else s.u(.95,1.07)); s.slab(w,T([[u+l*np.cos(t),v+l*np.sin(t)] for t,l in ((a0,R),(am,R*1.01),(a1,R),(a1,r),(a0,r))]),-.006,(.085 if i==0 else .062+s.r(.006))*KU,'cap',capch=.009,puff=.14,group='arch')
        F=w.N; m=18; tr=lambda pr,mt,**k:s.lathe(P(0,0),F,[(d*KU,l*KU) for d,l in pr],m,mt,ph=0.,**k)
        tr([(.034,r-.10),(.040,.13),(.062,.115),(.066,.004)],'vault',group='door',dens=1.2); tr([(.048,r+.004),(.068,r-.012),(.070,r-.090),(.034,r-.105)],'rim',group='door',dens=1.2)
        for i in range(10): a=2*np.pi*(i+.5)/10; s.lathe(P(a,r-.058,.064),F,[(0,.029*KU),(.016*KU,.022*KU),(.026*KU,.004*KU)],6,'stud',group='door',lod2=False)
        for i in range(4): a=np.pi/4+i*np.pi/2; s.beam(P(a,.10,.046),P(a,r-.10,.046),.075*KU,.030*KU,up=F,mat='stud',ch=.003,mid=False,group='door')
        R=.20
        for i in range(10): a,b=2*np.pi*i/10,2*np.pi*(i+1)/10; s.beam(P(a-.02,R,.125),P(b+.02,R,.125),.042*KU,.042*KU,up=F,mat='goldrib',ch=.004,mid=False,wob=0,group='wheel')
        for i in range(4): a=i*np.pi/2; s.beam(P(a,.0,.125),P(a,R+.07,.125),.036*KU,.034*KU,up=F,mat='goldrib',ch=0.,mid=False,group='wheel')
        s.lathe(P(0,0,.06),F,[(0,.055*KU),(.075*KU,.055*KU),(.10*KU,.035*KU),(.108*KU,.002)],8,'goldrib',group='wheel')
        for sd in (-1,1):                                                       # hinges
            q=np.pi+sd*.42; c=P(q,r+.035); s.lathe(c+F*.075*KU-Y*.075*KU,Y,[(0,.043*KU),(.15*KU,.043*KU),(.17*KU,.012*KU)],7,'vault',group='door'); e=P(q,r-.20,.070); s.beam(c+F*.072*KU,e,.075*KU,.030*KU,up=F,mat='vault',ch=.003,mid=False,group='door')
    # ---- domes
    def gdome(s,c,r,H,n=24,ribs=12,rr=.032,lift=.05,rows=4,ring=True,far=True):
        """ribbed golden dome; c = middle of its foot; returns the height of its top"""
        x,y,z=c; t=np.linspace(0,1,7); a=t*np.pi/2; pr=lambda o:[(lift+H*np.sin(q)+o*np.sin(q),(r+o)*np.cos(q)**.90*(1+.035*np.sin(q*2))) for q in a]; P=pr(0.); P[-1]=(P[-1][0],.03)
        d=s.turned(c,[(0,r)]+P,n,'gold10' if ribs==10 else 'gold',ph=0.,group='dome',thin=(3,),dens=1.1); L=np.hypot(np.diff([p[0] for p in P]),np.diff([p[1] for p in P])).sum()+lift; d.info['pl']=L/rows*KU
        if ring: s.turned(c,[(-.07,r+.02),(-.06,r+.065),(.0,r+.075),(.035,r+.05),(.045,r-.01)],n,'goldrib',ph=0.,group='gring')
        for i in range(ribs):
            with s.share('rib',r,H,ribs):
                g=2*np.pi*(i+(0 if ribs%4 else .5))/ribs; e=A(np.sin(g),0,np.cos(g)); q=[T(c)+(e*b+Y*h)*KU for h,b in [(0.,r)]+pr(.006)[:-1]]; s.pipe(q,rr*KU,4,'goldrib',bend=0,k=0,group="rib",taper=.62,lod2=far)
        return y+lift+H
    def lantern(s,c,r=.17,H=.30,n=6):
        """open lantern on the dome: small white columns, warm light, golden cap"""
        x,y,z=c; s.turned(c,[(-.05,r+.09),(.0,r+.085),(.03,r+.05),(.035,.02)],12,'goldrib',group='gring'); s.turned((x,y+.02,z),[(0,r-.06),(H,r-.06)],8,'dim',group='lantern',info=dict(cy=0,cz=0,w=9,h=9))
        for i in range(n):
            with s.share('lcol'): g=2*np.pi*(i+.5)/n; s.turned((x+r*np.sin(g),y+.02,z+r*np.cos(g)),[(0,.052),(.04,.038),(H-.04,.036),(H,.052)],6,'cap',ph=0.,group='lantern')
        s.turned((x,y+H,z),[(0,r+.02),(0,r+.075),(.06,r+.075),(.065,r+.02)],12,'cap',group='lantern'); return s.gdome((x,y+H+.06,z),r+.03,.17,n=12,ribs=6,rr=.018,lift=.01,rows=1,ring=False,far=False)
    def finial(s,c,H=.22): s.turned(c,[(-.02,.075),(.02,.065),(.045,.035),(.08,.032),(.10,.07),(.15,.088),(.20,.068),(H,.022)],8,'goldrib',group='finial')
    def banner(s,c,H,to=(.77,0,-.64)): s.flag(T(c),H*KU,to,size=(.40*KU,.25*KU),r=.021*KU)
    # ---- banker's gear
    def pile(s,c,h=.10,r=.052,n=7): return s.turned(c,[(0,r),(h,r)],n,'stack',cap=(False,True),round=False,group='coin',lod2=h>.11)
    def heap_(s,c,r,h,n=9,rx=1.,k=0,yaw=0.,rc=.058):
        """heap of coins: low mound with k big coins lying on it at all angles; rx = how much longer it is along yaw"""
        c=np.asarray(c,float); e=A(np.cos(yaw),0,-np.sin(yaw)); f=A(np.sin(yaw),0,np.cos(yaw)); i0=len(s.parts); s.turned(c,[(0,r),(h*.62,r*.70),(h*.95,r*.30),(h,.004)],n,'coins' if not k else 'coinbed',group='coin',dens=.8); 
        if rx!=1.: s.settle(lambda V:V+(((V-T(c))@e)*(rx-1))[...,None]*e,s.parts[i0:])
        for i in range(k):
            a=i*2.39996+.5; q=np.sqrt((i+.35)/k)*.80; u=e*np.cos(a)*rx+f*np.sin(a); up=h*(1-q**2.1)+.012; nn=N(Y+(e*np.cos(a)/rx+f*np.sin(a))*q*h/r*1.1+A(s.r(.22),0,s.r(.22))); s.lathe(T(c+u*r*q+Y*up),nn,[(-.006*KU,rc*KU),(.016*KU,rc*KU)],6,'coin',cap=(False,True),round=False,group='coin',lod2=i%3==0,lod1=i%2==0 or i%3==0,dens=1.1)
    def scales(s,c,yaw=0.,H=.40,L=.19):
        """pair of scales, one pan a little lower"""
        c=np.asarray(c,float); e=A(np.cos(yaw),0,-np.sin(yaw)); s.turned(c,[(0,.085),(.025,.08),(.045,.03),(.10,.022),(H*.5,.030),(H*.55,.018),(H-.02,.018),(H,.042),(H+.045,.032),(H+.06,.003)],7,'goldrib',group='scales'); t=.035; a,b=c+Y*(H-.02-t)-e*L,c+Y*(H-.02+t)+e*L; s.bm(a-e*.02,b+e*.02,.030,.034,mat='goldrib',ch=0.,group='scales')
        for q in (a,b):
            for g in (0,2.1,4.2): s.bm(q,q+A(np.sin(g)*.085,-.17,np.cos(g)*.085),.011,.011,mat='iron',ch=0.,group='scales',lod2=False,lod1=False)
            s.turned(q-Y*.195,[(0,.03),(.02,.09),(.034,.105),(.024,.075)],8,'goldrib',group='scales'); s.heap_(q-Y*.18,.075,.05,6,k=3,rc=.042)
    def chest(s,c,yaw=0.,L=.44,W=.29,H=.23,open=1.05,fill=True):
        """iron-bound chest full of coins, lid thrown back; its front looks to yaw (0 = +z)"""
        c=np.asarray(c,float); e=A(np.cos(yaw),0,-np.sin(yaw)); f=A(np.sin(yaw),0,np.cos(yaw)); R=np.array([e,Y,f]); P=lambda x,y,z:c+e*x+Y*y+f*z; B=lambda p,sz,m,**k:s.box(T(p),T(sz),m,R=R,**{**dict(ch=.006,group='chest'),**k}); t=.035
        for sd in (-1,1): B(P(0,H/2,sd*(W/2-t/2)),(L,H,t),'chest'); B(P(sd*(L/2-t/2),H/2,0),(t,H-.005,W-2*t),'chest',ch=0.)
        for x in (-.30,.30): B(P(x*L,H/2,W/2+.004),(.05,H+.012,.016),'iron',ch=0.,capch=.003)
        B(P(0,H*.80,W/2+.012),(.085,.10,.030),'goldrib',ch=.004)
        if fill: 
            s.heap_(P(0,H*.60,0),W*.47,.17,8,rx=(L-.06)/W/.94,k=10,yaw=yaw)
        co,si=np.cos(open),np.sin(open); h=P(0,H,-W/2+.01); u,v=f*co+Y*si,Y*co-f*si; g=np.linspace(0,np.pi,6); q=np.stack([W/2+W/2*np.cos(g),.045+W*.42*np.sin(g)],1); q=np.r_[[[0,0],[W,0]],q]; Rl=np.array([e,u,v]); o=np.cross(u,v)@e; q=q if o>0 else q[::-1]
        s.add(loft(s.mat('chest'),T(h-e*L/2),Rl,[(0,q*KU),(L*KU,q*KU)],0.,capch=(.004,.004),group='chest'))
        for x in (-.30,.30): s.add(loft(s.mat('iron'),T(h+e*(x*L-.025)),Rl,[(0,(q*[1.03,1.10]-[.004,.004])*KU),(.05*KU,(q*[1.03,1.10]-[.004,.004])*KU)],0.,group='chest'))
    def ctable(s,c,yaw=0.,L=.62,W=.32,H=.34,mat='stone'):
        """counting table: stone slab on two stone blocks"""
        c=np.asarray(c,float); e=A(np.cos(yaw),0,-np.sin(yaw)); f=A(np.sin(yaw),0,np.cos(yaw)); R=np.array([e,Y,f])
        for sd in (-1,1): s.box(T(c+e*sd*(L/2-.11)+Y*(H-.07)/2),T(.12,H-.07,W-.07),'stone',R=R,ch=.009,puff=.12,group='table')
        s.box(T(c+Y*(H-.035)),T(L,.075,W),'cap',R=R,ch=.010,puff=.08,jit=.003,group='table'); return lambda x,z:c+e*x+f*z+Y*H
    def counter(s,w,u,v0=.44,a=.60,h=.44,canopy=True,out=.36):
        """counter window: opening with warm light, stone sill that juts far out on corbels, little stone canopy"""
        sl=lambda q,d,m='cap',**k:s.slab(w,T(q),-.004,d*KU,m,**{**dict(capch=.008,puff=.12,group='frame'),**k}); r=a/2; Q=lambda x,v,d:w.at(x*KU,v*KU,d*KU)
        sl([[u-r,v0],[u+r,v0],[u+r,v0+h],[u-r,v0+h]],.007,'dim',capch=0.,puff=0.,group='win',shut=False)
        for x in (-.18,0,.18): s.strip(w,T(u+x,v0+h*.52),T(u+x,v0+h),.026*KU,.036*KU,.03*KU,'iron',ch=0.,mid=False,group='win')
        s.strip(w,T(u-r,v0+h*.52),T(u+r,v0+h*.52),.034*KU,.044*KU,.03*KU,'iron',ch=0.,mid=False,group='win')
        for sd in (-1,1): x0,x1=sorted((u+sd*r,u+sd*(r+.12))); sl([[x0,v0-.02],[x1,v0-.02],[x1,v0+h+.03],[x0,v0+h+.03]],.075)
        box=lambda x0,x1,y0,y1,d0,d1,m='cap',**k:s.box(Q((x0+x1)/2,(y0+y1)/2,(d0+d1)/2),T(x1-x0,y1-y0,d1-d0),m,R=np.array([w.U,Y,w.N]),**{**dict(ch=.010,puff=.12,group='counter'),**k})
        box(u-r-.17,u+r+.17,v0-.10,v0,-.02,out)
        for sd in (-1,1): x=u+sd*(r-.02); box(x-.07,x+.07,v0-.24,v0-.095,-.02,out*.67); box(x-.06,x+.06,v0-.36,v0-.235,-.02,out*.36)
        y=v0+h+.03; x0,x1=u-r-.18,u+r+.18
        if not canopy: box(x0+.05,x1-.05,y,y+.11,-.02,.10); return lambda x,d:np.asarray(Q(u+x,v0,d))/KU
        for sd in (-1,1): x=u+sd*(r+.06); box(x-.05,x+.05,y-.13,y+.02,-.02,.15,group='counter')
        n=3; O=Q(0,y+.02,.27); Tn=N(-w.N*.27+Y*.20); L=np.hypot(.27,.20); nn=np.cross(w.U,Tn)
        for i in range(n): a_,b_=x0+(x1-x0)*i/n+.004,x0+(x1-x0)*(i+1)/n-.004; s.box(T(0,0,0)+O+(w.U*(a_+b_)/2+Tn*L/2+nn*(.045+s.r(.004)))*KU,T(b_-a_,.085,L+.03),'cap',R=np.array([w.U,nn,-Tn]),ch=.010,puff=.12,group='canopy')
        return lambda x,d:np.asarray(Q(u+x,v0,d))/KU
    # ---- curved plan: nodes (base point, outward direction)
    def band(s,nd,o0,o1,y0,y1,mat='stone',cc=.010,gap=.005,**k):
        """one block between every pair of neighbouring nodes, from offset o0 to o1"""
        for (b0,d0),(b1,d1) in zip(nd[:-1],nd[1:]):
            p=lambda b,d,o:np.asarray(b,float)+np.asarray(d,float)*o; g=gap; t=N(p(b1,d1,o1)-p(b0,d0,o1))*g; i0=p(b0,d0,o0); i1=p(b1,d1,o0); j=s.r(.004); q=[p(b0,d0,o1+j)+t,p(b1,d1,o1+j)-t,i1-t*.5]; q+= [i0+t*.5] if np.linalg.norm(i1-i0)>.03 else []
            s.blk(T(q),T(q),(y0+.002)*KU,(y1-.002)*KU,mat,cc=cc,**k)
    def column(s,c,H,r=.125):
        x,y,z=c
        with s.share('column',H):
            s.box(T(x,y+.045,z),T(.34,.09,.34),'cap',ch=0.,capch=(0.,.010),puff=.12,group='column'); s.turned((x,y+.088,z),[(0,r+.040),(.035,r+.042),(.055,r+.006),(.06+(H-.24)*.45,r+.004),(H-.215,r-.018),(H-.20,r+.012),(H-.175,r+.012),(H-.165,r-.012),(H-.12,r+.045)],10,'stone',ph=0.,group='column',thin=(1,5,6)); s.box(T(x,y+H-.03,z),T(.33,.075,.33),'cap',ch=0.,capch=.008,puff=.12,group='column')
