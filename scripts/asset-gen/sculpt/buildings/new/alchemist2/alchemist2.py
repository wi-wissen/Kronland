"""alchemist level 2 (laboratory): stone ground floor with an open work bay, half-timbered upper floor with round coloured windows, round copper-domed tower
behind, flue where the game puts the smoke, front yard with still, cauldron and bottles"""
import sys,numpy as np
from blib.lab import *
from blib import mats as M
G=-.952; Yg=G+.074; F1=-.372; E=.055; XO,XE,ZO,ZS=-.565,.395,-.390,.285; J=.030        # ground, yard, floors, stone walls, jetty
U0,U1,V0,V1=XO-J,XE+J,ZO-.004,ZS+J; HZ=(V1-V0)/2; ZR=(V0+V1)/2; TAN=.86; YR=E+HZ*TAN  # upper walls, ridge
XB,ZB=.055,.045                                                                       # inner corner of the work bay
TC=H_(-.185,0,-.430); T0,T1=.235,.180; YS,YT=.215,.575                                 # tower: radii, shoulder, top
SM=(.305,.851,-.349)                                                                  # start of the smoke (Renderer CHIMNEY, model units)
def build(seed=7):
    b=LB(seed); tl=M.worn(M.tile(((152,54,29),(141,46,25),(164,66,37),(128,39,22),(148,50,27),(156,59,36)),(206,108,66),(112,40,22)),(206,128,88),.45,(6,6,6),.56); tl.st=.44; tl.cav=M.A(.74,.50,.40); tl.w=.013; tl.wear=.95; b.m['tile']=tl; b.m['earth']=M.sand((178,128,78),(124,82,46),(208,160,104),path=[[(-.38,.80),(-.38,.36),(.10,.42),(.42,.36),(.50,.0),(.45,-.62),(-.18,-.72)]])
    ground(b); lab(b); upper(b); tower(b); roof(b); yard(b)
    b.settle(lambda V:np.stack([V[...,0],np.maximum(V[...,1],G),V[...,2]],-1)); V=np.concatenate([p.arr(0)[0].reshape(-1,3) for p in b.parts]); lo,hi=V.min(0),V.max(0); a,c=np.array([-.772,-.804]),np.array([.774,.809]); k=[0,2]; sc=(c-a)/(hi-lo)[k]; print('fit to the old footprint, scale',sc.round(3),'top',hi[1].round(3))
    def fit(V): o=V.copy(); o[...,k]=(V[...,k]-lo[k])*sc+a; return o
    b.fit=fit; b.settle(fit); print('flue at',fit(H_(*SM)[None])[0].round(3)); return b
def arch_hole(u,s,r,t=.040): return dict(rounds=[(u,s,r+t)],holes=[(u-r-t,u+r+t,G,s)])
def ground(b):
    pts=[(XO,ZS),(XB,ZS),(XB,ZB),(XE,ZB),(XE,ZO),(XO,ZO)]; R=5; dr=.082; ds=Yg+.205; du=.185; oc=.066
    op={0:dict(rounds=[(du,ds,dr+.040),(.445,Yg+.315,oc+.002)],holes=[(du-dr-.040,du+dr+.040,G,ds)]),5:dict(rounds=[(.36,Yg+.30,oc+.002)]),3:dict(rounds=[(.24,Yg+.30,oc+.002)])}
    W=b.stone_poly(pts,G,F1,R+1,open=op,size=(.100,.165),qcap=0.,quoin=.088,quoins=(0,1,3,4,5),skip=(4,5),hs=[Yg-G-.004]+[(F1-Yg+.004)/R]*R); i=.006
    b.m['rubble']=M.rubble((F1-Yg+.004)/R,.108,Yg-.004)
    for k,L in ((4,XE-XO),(5,ZS-ZO)): b.slab(W[k],[[0,G],[L,G],[L,F1],[0,F1]],0,.0015,'rubble',group='stone')
    for x0,x1,z0,z1 in ((XO+i,XB-i,ZO+i,ZS-i),(XB-i,XE-i,ZO+i,ZB-i)): b.box(((x0+x1)/2,(G+F1)/2,(z0+z1)/2),(x1-x0,F1-G,z1-z0),'mortar',ch=0.,group='core',dens=.3)
    w=W[0]; b.arch(w,du,ds,dr,G+.02,t=.042,n=7,jambs=2,proud=.026); b.door(w,du,Yg,2*dr,ds+dr-Yg,planks=5,rec=.006)
    b.oculus(w,.445,Yg+.315,oc,'ggreen'); b.oculus(W[5],.36,Yg+.30,oc,'gamber'); b.oculus(W[3],.24,Yg+.30,oc,'gamber')
    b.box((XO+du,Yg+.012,ZS+.062),(.235,.030,.110),'stone',ch=0.,capch=(0.,.009),jit=.004,group='foot')
    b.awning(w,du-.145,du+.145,F1-.018,.165,.105,rows=2,tw=.115,kw=dict(th=.018,wild=1.7,gap=.003)); b.W=W
    for k,u in enumerate((-.090,-.030,.040,.096)): b.herbs(w.at(du+u,F1-.158,.140),.085*b.u(.85,1.1),.021,'dry' if k%2 else 'herb')
def lab(b):
    """open bay under the south-east corner: posts, shelves, table with vessels"""
    W=b.W; yb=F1-.004; px,pz=XE-.012,ZS-.012; b.post(px,pz,Yg-.004,yb-.040,.062,foot=(.105,.060)); 
    b.beam((XB-.02,yb-.020,pz),(px+.036,yb-.020,pz),.052,.052,mat='board',mid=False,group='frame'); b.beam((px,yb-.0205,ZB-.02),(px,yb-.0205,pz+.036),.052,.052,mat='board',mid=False,group='frame')
    b.knee((px-.02,yb-.150,pz),(px-.120,yb-.040,pz),.032); b.knee((px,yb-.150,pz-.02),(px,yb-.040,pz-.120),.032); b.knee((XB-.004,yb-.140,pz),(XB+.095,yb-.040,pz),.032)
    w=W[2]; b.shelf(w,.045,.290,Yg+.240,items=(('bottle',.075,'pamber'),('round',.080,'pred'),('cone',.070,'pgreen'))); 
    h=b.table((XB+.175,Yg,ZS-.075),0.,.235,.120,.165); t=lambda x,z:(XB+.175+x,Yg+h,ZS-.075+z)
    b.flask(t(-.080,.012),.085,'cone','pteal'); b.flask(t(-.015,-.012),.105,'round','pamber'); b.flask(t(.092,-.010),.095,'bottle','pgreen')
def upper(b):
    pr=.022; sill=.050; v0,v1=F1+sill,E-.040; vm=(v0+v1)/2+.002; lx,lz=U1-U0,V1-V0; P=dict(S=Wall((U0,0,V1),(1,0,0)),E=Wall((U1,0,V1),(0,0,-1)),N=Wall((U1,0,V0),(-1,0,0)),W=Wall((U0,0,V0),(0,0,1))); b.P=P
    b.box(((U0+U1)/2,F1+.012,(V0+V1)/2),(lx-.03,.020,lz-.03),'board',ch=0.,group='core')
    for n,w in P.items():
        L=lx if n in 'SN' else lz; b.slab(w,[[0,F1],[L,F1],[L,E],[0,E]],-.03,0,'plaster',group='plaster'); e=.004 if n in 'SN' else -.02
        b.strip(w,(-e*0-.02,F1+sill/2),(L+.02,F1+sill/2),sill,pr+.012+(.003 if n in 'SN' else 0),.052,'board',capch=0,group='frame'); b.strip(w,(-.01,E-.020),(L+.01,E-.020),.042,pr+(.002 if n in 'SN' else 0),.05,'beam',capch=0,group='frame')
    for x,sx in ((U0,-1),(U1,1)):
        for z,sz in ((V0,-1),(V1,1)): b.beam((x+sx*(pr-.028),v0-.004,z+sz*(pr-.028)),(x+sx*(pr-.028),v1+.004,z+sz*(pr-.028)),.064,.064,up=(1,0,0),mat='beam',mid=False,group='frame'); b.box((x+sx*.006,F1+sill/2,z+sz*.006),(.092,.076,.092),'honey',ch=.016,puff=.14,jit=.003,group='knob')
    for i in range(4): x=U0+.10+(lx-.2)*i/4; b.beam((x,F1-.022,ZS-.02) if x<XB else (x,F1-.022,V1-.03),(x,F1-.022,V1+.020),.034,.036,mat='beam',capch=.004,mid=False,group='joist') if x<XB else None
    post=lambda n,u,t=.038:b.strip(P[n],(u,v0-.004),(u,v1+.004),t*b.u(.94,1.08),pr-.004+b.r(.0015),group='frame',mid=False); brace=lambda n,a,c,t=.030:b.strip(P[n],(a,v0-.002),(c,v1+.002),t,pr-.010,group='frame',mid=False,ch=0.)
    r=.074
    for u,g in ((.185,'gamber'),(lx-.185,'ggreen')): b.oculus(P['S'],u,vm,r,g)
    with b.share('w',1): b.window(P['S'],lx/2,vm,.105,.150,shutters=True)
    for u in (.335,lx-.335): post('S',u)
    for u,g in ((.158,'ggreen'),(lz/2,'gteal'),(lz-.158,'gamber')): b.oculus(P['E'],u,vm,r-.008,g,n=9)
    for u,g in ((.158,'gamber'),(lz/2,'gteal'),(lz-.158,'ggreen')): b.oculus(P['W'],u,vm,r-.008,g,n=9)
    for n in 'EW':
        for sd in (-1,1): post(n,lz/2+sd*.096,.030)
    b.oculus(P['N'],lx-.110,vm,r-.012,'gamber',n=9); post('N',lx-.215) if 0 else None; post('N',.30); brace('N',.035,.13); brace('N',.28,.18)
    for n in 'EW':                                                          # gables
        w=P[n]; t=lambda u:E+(HZ-abs(u-HZ))*TAN-.012; b.slab(w,[[0,E-.01],[lz,E-.01],[HZ,t(HZ)]],-.03,0,'plaster',group='plaster')
        with b.share('g'): b.window(w,HZ,E+.110,.070,.080,shutters=False)
        for sd in (-1,1): b.strip(w,(HZ+sd*.092,E-.004),(HZ+sd*.092,t(HZ+sd*.092)-.01),.034,pr-.004,mid=False,group='frame'); b.strip(w,(HZ+sd*.255,E-.004),(HZ+sd*.108,E+.100),.028,pr-.010,mid=False,ch=0.,group='frame')
def tower(b):
    n=10; vd=Yg+.170; w0=2*T0*np.tan(np.pi/n); dr=.055; fz=5; yo=-.145
    W=b.drum_walls(TC,T0,n); b.drum(TC+Y*G,[(0,T0+.016),(Yg-G+.03,T0+.014),(Yg-G+.045,T0),(YS-G,T0)],14,12,n)
    for w in (W[fz],): b.arch(w,w0/2,vd,dr,G+.02,t=.026,n=5,jambs=2,proud=.020); b.door(w,w0/2,Yg,2*dr,vd+dr-Yg,planks=3,rec=.006); b.oculus(w,w0/2,yo,.052,'ggreen',n=9,t=.022)
    b.box(TC+[0,Yg+.011,-T0-.045],(.150,.028,.075),'stone',ch=0.,capch=(0.,.009),jit=.004,group='foot')
    # stone collar, copper skirt, narrow drum with windows, dome
    m=n; R_=T0+.026
    b.collar(TC+Y*(YS-.004),R_,.036,n,15)
    b.shoulder(TC+Y*(YS+.030),T0+.004,T1+.006,.060,n); w1=2*T1*np.tan(np.pi/n); y0=YS+.05; yw=(y0+YT)/2+.004
    W=b.drum_walls(TC,T1,n); b.drum(TC+Y*y0,[(0,T1),(YT-y0+.004,T1)],6,10,n)
    for k in (0,1,2,8,5):
        with b.share('t'): b.window(W[k],w1/2,yw,.056,.128,arch=True)
        b.arch(W[k],w1/2,yw+.064-.028,.028,yw-.058,t=.020,n=3,jambs=1,proud=.014)
    top=b.dome(TC+Y*YT,T1+.018,.190,n,finial=.105,lip=.016); print('dome tip',round(top,3))
def roof(b):
    i0=len(b.parts); co=1/np.hypot(1,TAN); si=TAN*co; tl=HZ/co; ov=.070/co; g0,g1=U0-.052,U1+.052; kw=dict(t1=tl-.012,rows=5,tw=.158,over=ov,th=.021,wild=1.7,lap=1.24,gap=.003)
    for O,S,T,s0,s1 in ((H_(0,E,V1),H_(1,0,0),H_(0,si,-co),g0,g1),(H_(0,E,V0),H_(-1,0,0),H_(0,si,co),-g1,-g0)):
        b.tiles(O,S,T,s0=s0+.010,s1=s1-.010,**kw); b.deck(O,S,T,[[s0+.012,-ov+.012],[s1-.012,-ov+.012],[s1-.012,tl],[s0+.012,tl]],4)
    h=.020; b.m['ridgewood']=b.m['ridge']; b.ridge_beam((g0-.020,YR+h,ZR),(g1+.020,YR+h,ZR),w=.084,h=.066,knobs=(.122,.122),straps=(.42,.80),n=6)
    for x,o in ((g0-.004,-1),(g1+.004,1)):
        for sd in (-1,1):
            f=H_(x,E-.075*TAN,ZR+sd*(HZ+.075)); t=H_(x,YR+.002,ZR); b.barge(t,f,(o,0,0),w=.076,T=.044,lift=.020); a=N(f-t); up=N(Y-a*a[1]); b.strap(t+(f-t)*.88+up*.020,a,.076,.044,.040,up=(o,0,0))
    S=lambda x:x*x*(3-2*x); cl=lambda x:np.clip(x,0,1)
    def sag(V): f=S(cl((V[...,0]-g0)/.42))*S(cl((g1-V[...,0])/.42)); k=np.clip((V[...,1]-E)/(YR-E),0,1.15); o=V.copy(); o[...,1]-=.016*f*k; return o
    b.settle(sag,b.parts[i0:])
    # copper gutter along the front with a down pipe into the rain barrel
    y=E-.082*TAN-.004; z=V1+.094; b.pipe([(U1+.020,y+.006,z),(U0-.010,y,z),(U0-.010,y-.075,z-.020),(U0-.075,y-.135,V1+.030),(U0-.075,Yg+.155,V1+.030),(U0-.066,Yg+.100,V1+.050)],.0165,6,'pipe',bend=.035,cap=(True,False),bands=(.03,.14,.45),group='pipe')
    # flue: stone stack through the back slope, copper pipe up to the start of the smoke
    zf=SM[2]; yf=E+(zf-V0)*TAN; L=.285; H=SM[1]-L-(yf-.09); b.flue((SM[0],yf-.09,zf),.150,H,6,(.040,L+.004),taper=.86)
    b.box((SM[0],yf+.020,zf),(.196,.024,.196),'lead',R=np.array([H_(1,0,0),H_(0,co,-si),H_(0,si,co)]),ch=.004,group='flash') 
    # copper pipe from the tower to the flue
    yp=.395; b.pipe([TC+H_(T1-.01,yp-.045,.0),TC+H_(T1+.075,yp-.045,.0),H_(TC[0]+T1+.105,yp+.035,-.40),H_(SM[0]-.04,yp+.035,zf)],.019,6,'pipe',bend=.045,bands=(.86,),group='pipe')
    # flag at the west end of the ridge
    fx=U0+.075; b.box((fx,YR+h+.036,ZR),(.070,.030,.098),'iron',ch=.007,group='strap'); b.flag((fx,YR+h+.045,ZR),.946-.028-(YR+h+.045),(.80,0,-.60),size=(.215,.140),r=.0115)
def yard(b):
    x1,z0,z1=.734,-.766,.771; t=.062; H=.150; gd=(XO+.185-.110,XO+.185+.110); gb=(TC[0]-.10,TC[0]+.10); kw=dict(H=H,T=t,cope=.036)
    b.yard([[(-x1,z0),(x1,z0),(x1,z1),(-x1,z1)][::-1]],Yg,mat='earth',dens=.50)
    b.curb((-x1+.04,G,z1),(gd[0]-.035,G,z1),**kw); b.curb((gd[1]+.035,G,z1),(x1-.04,G,z1),**kw); b.curb((x1,G,z1-.04),(x1,G,z0+.04),**kw); b.curb((x1-.04,G,z0),(gb[1]+.035,G,z0),**kw); b.curb((gb[0]-.035,G,z0),(-x1+.04,G,z0),**kw); b.curb((-x1,G,z0+.04),(-x1,G,z1-.04),**kw)
    for x in (-x1,x1):
        for z in (z0,z1): b.beam((x,G,z),(x,G+.182,z),.086,.086,up=(1,0,0),mat='beam',mid=False,ch=.012,capch=.010,group='cpost'); b.strap((x,G+.118,z),Y,.086,.086,.028,up=(1,0,0),nails=((np.sign(x),0,0),(0,0,np.sign(z))))
    for x in gd: b.pillar((x,G,z1),.080,.178)
    for x in gb: b.pillar((x,G,z0),.074,.170)
    b.box(((gd[0]+gd[1])/2,G+.030,z1+.0),(.140,.062,.076),'stone',ch=0.,capch=(0.,.009),jit=.003,group='foot'); b.box(((gb[0]+gb[1])/2,G+.030,z0),(.126,.062,.076),'stone',ch=0.,capch=(0.,.009),jit=.003,group='foot')
    g=lambda x,z:H_(x,Yg-.002,z)
    # still on its oven, neck runs into the cooling tub, bottle under the spout
    o=g(.545,.520); h=b.oven(o,(.235,.230),.172,'S'); tub=g(.205,.560); b.still(o+Y*h,tub+[.030,.124,-.004],H=.215,r=.108)
    b.barrel(tub,.074,.135); b.lathe(tub+Y*.108,Y,[(0,.064),(.003,.03),(.004,.002)],9,'gteal',group='brew',info=dict(cy=0,cz=0,w=.2,h=.2))
    b.pipe([tub+[-.060,.050,.030],tub+[-.108,.050,.050],tub+[-.108,.022,.050]] if 0 else [tub+[-.058,.062,.020],tub+[-.112,.060,.036],tub+[-.114,.046,.037]],.010,6,'pipe',bend=.02,k=2,group='still'); b.flask(tub+[-.114,0,.037],.050,'jar','pamber',cork=False)
    # cauldron and bottle table in the east yard
    b.cauldron(g(.572,.120),.092); hz=b.table(g(.575,-.225),np.pi/2,.300,.150,.155)
    for x,z,k,hh,m in ((.545,-.110,'round',.115,'pgreen'),(.612,-.150,'cone',.095,'pamber'),(.548,-.205,'bottle',.100,'pred'),(.606,-.238,'round',.105,'pteal'),(.545,-.290,'cone',.090,'pyellow'),(.612,-.325,'jar',.080,'pred')): b.flask(g(x,z)+Y*hz,hh,k,m)
    # herbs drying under the east jetty, sulphur, wood, rain barrel
    p=b.P['E']; ya=F1-.014
    b.barrel(g(U0-.034,V1+.070),.050,.120) if 0 else b.barrel(g(-.655,.385),.046,.118,fine=False); b.cask(g(-.090,.650),.056,.110); b.open_sack(g(-.005,.560),.050,.080); b.open_sack(g(-.110,.505),.044,.070) if 0 else None
    b.cask(g(-.625,.625),.054,.112); b.cask(g(.610,-.585),.060,.120); b.open_sack(g(.480,-.560),.052,.085); b.crate(g(.330,-.560),(.120,.095,.110),yaw=.15); b.flask(g(.330,-.560)+Y*.094,.075,'round','pamber')
    b.log_pile(g(-.590,-.590),.04,L=.215,r=.036,rows=(3,2,1),n=6,stakes=False,mid=False,bev=0.);
def proxies():
    """stone walls of the far level as plain boxes"""
    p=LB(3); i=.006; bx=lambda x0,x1,y0,y1,z0,z1:p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),'stone',ch=0); bx(XO-i,XB+i,G,F1,ZO-i,ZS+i); bx(XB+i,XE+i,G,F1,ZO-i,ZB+i)
    for r,a,c in ((T0+.007,G,YS+.03),(T1+.007,YS+.03,YT+.01)): p.add(loft(p.m['stone'],TC+Y*a,frame(Y),[(x,ngon(10,r/np.cos(np.pi/10),0.)) for x in (0,c-a)],0.,cap=(False,False)))
    o=H_(.545,0,.520); bx(o[0]-.1175,o[0]+.1175,G,Yg+.172,o[2]-.115,o[2]+.115); return p
if __name__=='__main__':
    from blib import far
    b=build(); p=proxies(); p.settle(b.fit)
    for g in ('gamber','ggreen','gteal','glass'): far.window_slabs(b.parts,p,b.m[g],'plaster',shut=2.0,skip=lambda T,n:T[...,1].min()<F1+.02 or (T[...,1].min()>YS) and abs(n[0])<.9 or T[...,2].max()<-.55)
    far.export(b,G,'alchemist2','alchemie2',p.parts,lambda q:q.group not in ('stone','win','door','core','leaf','pebble','ocu','arch','band','nail','oven','cork'),quick='quick' in sys.argv,low=.02)
