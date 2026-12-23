"""smithy level 1: round stone forge, split open like a hood round its bowl of embers; a low black roof huddles against it"""
import sys,numpy as np
from blib.forge import *
from blib import mats as M
K=1.7445; DX,DZ=.061,-.0195                                                            # tiles per model unit, plot centre in model units
G=-.055; CX,CZ=-.395,.115; R0=.305; HF=.262
X0,X1=-.005,.685; ZF,ZB=.125,-.595                                                 # posts of the shed
RX0,RX1,ZR,YR,ZE,YE,ZN,YN=-.095,.790,-.25,.875,.190,.535,-.740,.440
def build(seed=11): b=SB(seed); forge(b); shed(b); yard(b); return b
def forge(b):
    c=(CX,CZ); y=[G,.085,.175,HF]; d=.42
    for i in range(3): b.round_course(c,R0+(.018,.004,.020)[i],R0+(.012,.0,.016)[i],y[i],y[i+1],n=(11,12,11)[i],t=.09,ph=b.u(0,1),mat='cap' if i==2 else 'stone')
    b.lathe((CX,G,CZ),Y,[(0,R0-.030),(.17,R0-.030),(.171,.004)],12,'mortar',group='core',dens=.4); b.lathe((CX,.10,CZ),Y,[(0,R0-.05),(.12,R0-.05),(.125,.004)],12,'soot',group='core',dens=.4); i0=len(b.parts)
    rr=[.318,.322,.300,.258,.210,.168,.145,.136,.130,.126,.124]; hs=[.087,.087,.087,.087,.085,.092,.098,.098,.098,.098]; op=[1.42,1.36,1.22,1.0,.66,0,0,0,0,0]; yy=HF; ce=lambda k:np.array([CX-.020*min(k,5)*np.sin(d),CZ-.020*min(k,5)*np.cos(d)])
    for k,(h,o) in enumerate(zip(hs,op)):
        b.round_course(ce(k),rr[k],rr[k+1],yy,yy+h,n=(12,12,11,10,9,8,7,7,7,7)[k],t=.075 if k<6 else .06,ph=k*.77,open=(d,o) if o else None,c1=ce(k+1),mat='stone' if k<6 else 'sooty',cc=.010,gap=.002); yy+=h
    c5=ce(6); b.lathe((c5[0],HF+.375,c5[1]),Y,[(0,.02),(.001,.125),(yy-HF-.375,.090),(yy-HF-.374,.004)],9,'dark',group='core',dens=.4)
    b.round_course(c5,.158,.160,yy,yy+.062,n=7,t=.062,ph=.4,mat='cap'); b.round_course(c5,.136,.128,yy+.062,yy+.105,n=6,t=.042,ph=.9,mat='sooty')
    b.hoop((c5[0],yy-.19,c5[1]),.138,.028,10,'iron2')
    def lean(V): t=np.clip((V[...,1]-.6)/.6,0,1.3); o=V.copy(); o[...,0]-=.045*t*t; o[...,2]-=.02*t; return o
    b.settle(lean,b.parts[i0:]); b.top=yy+.105
    b.bed((CX+.01,HF-.050,CZ+.02),R0-.075,.088,n=13,lumps=20)
    for x,z,h,q in ((-.02,-.07,.24,.058),(.075,-.06,.17,.044),(-.10,-.04,.16,.042),(.02,.03,.13,.036),(-.05,.05,.09,.028),(.10,.05,.08,.026)): b.flames((CX+x,HF+.005,CZ+z),h,q,lean=(b.r(.02),-.01))
    b.lights+=[((CX+.03,HF+.10,CZ+.02),.46,(255,122,28)),((CX+.14,.36,CZ+.36),.30,(255,122,28))]
    # key of the open hood: a flat lintel stone where the split ends
def shed(b):
    for x,yt,z in ((X0,YE-.02,ZF),(X1,YE-.03,ZF),(X0,YN+.02,ZB),(X1,YN+.01,ZB)): b.post(x,z,G,yt,.108,foot=(.165,.13))
    b.beam((X0-.10,YE-.035,ZF),(X1+.10,YE-.050,ZF),.092,.088,mat='beam',capch=.008,group='frame'); b.beam((X0-.08,YN+.01,ZB),(X1+.10,YN,ZB),.085,.080,mat='beam',capch=.008,group='frame')
    for x in (X0,X1): b.beam((x,YN+.02,ZB),(x,YE-.03,ZF),.075,.075,up=(1,0,0),mat='beam',mid=False,group='frame'); b.beam((x,.48,ZR),(x,YR-.04,ZR),.080,.080,up=(1,0,0),mat='beam',mid=False,group='frame')
    for x,s in ((X0,1),(X1,-1)): b.knee((x,.33,ZF),(x+s*.13,YE-.06,ZF),.056); b.knee((X1,.31,ZF-.0),(X1,YE-.06,ZF-.13),.056) if s<0 else None
    b.plank_wall(Wall((X1+.02,0,ZB),(-1,0,0)),0,X1-X0+.04,G,YN+.02,6,d=.012,uneven=.0); b.plank_wall(Wall((X1+.030,0,-.20),(0,0,-1)),0,-.20-ZB,G,YN+.03,4,d=.0,uneven=.0)
    for n,x,o in (('E',X1,1),): b.plank_wall(Wall((x,0,ZF),(0,0,-1)),0.05,ZF-ZB-.05,.50,lambda u:.50+(YR-.05-.50)*np.clip(np.minimum(u/(ZF-ZR),(ZF-ZB-u)/(ZR-ZB)),0,1)+.020,5,d=.030,back=False)
    i0=len(b.parts); a=b.slope((RX0,YE,ZE),(RX1,YE,ZE),(RX0,YR,ZR),None,4,tw=.200,yaw=.05); c=b.slope((RX1,YN,ZN),(RX0,YN,ZN),(RX1,YR,ZR),None,4,tw=.215,yaw=.05)
    b.patch(*a[:3],.27,.36,.21,.18,.14); b.patch(*a[:3],.66,.20,.19,.15,-.10,lift=.062); b.patch(*a[:3],.62,.41,.14,.14,.22,lift=.066); b.patch(*c[:3],.35,.30,.22,.18,.1)
    b.ridge_beam((RX0-.03,YR+.010,ZR),(RX1+.03,YR+.010,ZR),w=.092,h=.070,n=5,knobs=(.0,.115),mat='beam',straps=(.52,))
    for x,o in ((RX0+.006,-1),(RX1-.006,1)):
        for z,y in ((ZE+.010,YE-.018),(ZN-.010,YN-.018)): b.barge((x,YR-.005,ZR),(x,y,z),(o,0,0),w=.080,T=.050,lift=.022)
    f=b.swag(i0,RX0,RX1,YR,YE,.075,ends=.030,kick=.025)
    x=RX1-.13; b.box((x,YR+.050,ZR),(.062,.026,.095),'iron',ch=.006,group='strap'); b.flag((x,YR+.045,ZR),.25,(.62,0,-.78),size=(.215,.140),r=.0115)
    # tool beam in front of the eaves
    w=Wall((X0,0,ZF+.118),(1,0,0)); y=.465
    for u in (.0,X1-X0): b.beam((X0+u,y,ZF),(X0+u,y,ZF+.150),.048,.048,mat='beam',mid=False,ch=0.,group='frame')
    b.beam(w.at(-.05,y+.036),w.at(X1-X0+.05,y+.030),.050,.050,mat='board',capch=.006,group='frame'); z=.038
    b.tongs(w.at(.17,y+.02,z),w,.25); b.hammer(w.at(.33,y+.005,z),-Y,w.U,.19,1.6); b.horseshoe(w,.49,y-.060,.062,.022,.024,n=6)
    # bench with raw iron inside
    b.table((.36,0,-.42),0.,.44,.22,.198); b.box((.27,.226,-.43),(.16,.055,.08),'forged',ch=.006,group='tool')
SM=(.075,.500,-.35); EM=(CX-.232,CZ+.420,-.505+np.pi)                                # where the smith stands (x, z, yaw): anvil, bowl of embers
def yard(b):
    b.work_anvil(*SM,K,stump=.150)
    # trough cut from a trunk
    x0,x1,z,h=.395,.785,.615,.165; t=.040
    for sd in (-1,1): b.beam((x0,h*.46,z+sd*.092),(x1,h*.46+.004,z+sd*.092),t,h*1.0,mat='board',capch=.008,ch=.010,group='trough')
    for x in (x0+.034,x1-.034): b.beam((x,h*.40,z-.08),(x,h*.40,z+.08),t,h*.92,mat='board',mid=False,ch=0.,group='trough')
    b.box(((x0+x1)/2,h*.66,z),(x1-x0-.07,.02,.155),'water',ch=0.,group='water',dens=.8)
    for x in (x0+.085,x1-.085):
        for sd in (-1,1): b.box((x,h*.47,z+sd*.113),(.034,h*1.04,.010),'iron',ch=0.,group='strap')
        b.beam((x,.006,z-.13),(x,.006,z+.13),.06,.040,mat='beam',mid=False,ch=0.,capch=.005,group='trough')
    # coal behind the forge
    b.coal_heap((-.46,G*.3,-.475),.215,.190,.215,lumps=20,r=.042,n=10); b.shovel((-.36,.13,-.50),(-.235,.50,-.56),.085)
def proxies():
    p=SB(3); sc=lambda pr,x,z:p.lathe((x,0,z),Y,pr,10,'stone',group='pstone'); sc([(G,.325),(HF,.322),(HF,.23)],CX,CZ); return p
if __name__=='__main__':
    from blib import far
    from blib import bake as BK; BK.SCALE=K; BK.SHIFT=np.array([-DX,0,-DZ])
    b=build(); print('chimney top',round(b.top,3)); p=proxies(); far.export(b,G,'smithy','smithy',p.parts,lambda q:q.group not in ('core','nail','lump','tool','band','hoop','inner','shoe','strap','axe','table','foot','brace') and not (q.group=='blk' and q.arr(1)[0][...,1].max()<HF+.012) and not (q.group=='flame' and np.ptp(q.arr(1)[0][...,1])<.10),quick='quick' in sys.argv,low=.0,lights=b.lights)
