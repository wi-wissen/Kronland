"""barracks level 2 (garrison): L-shaped house round a sandy yard, stone ground floor, timbered upper floor, battlements outside, corner tower"""
import sys,numpy as np
from blib.castle import *
from blib import mats as M
G=-.742; XO,ZO=-.885,-.885; HZ=.32; XI,ZI=XO+2*HZ,ZO+2*HZ; ZS=.875; XE=.655; F1=-.250; E=.095; TAN=.82; TC=np.array([.733,0,-.727]); TR=.166; TW,TS=TC[0]-TR,TC[2]+TR
Yg=G+.026; GX,GR=.165,.142                                                  # yard level, gate: middle, half width
def build(seed=11):
    b=B2(seed); b.m.update(lead=M.iron((78,70,66),(120,110,104)),iron2=M.iron((112,112,118),(196,196,200)),ridgewood=M.wood((168,96,40),(112,60,24),(230,154,78)),glass=M.glass((214,150,66),(110,62,28)),sand=M.sand(path=[[(GX,-.25),(.30,.20),(.46,.86),(.46,1.)],[(-.22,.34),(.30,.30)]]),honey=M.wood((186,114,48),(130,74,28),(236,172,94),wear=.6),burlap=M.sack((186,148,96),(126,88,50),(214,182,132)),mortar=M.mortar((104,90,78)))
    # ---- ground floor: stone, plan S gable, yard side, gate side, short end, back, outer side
    pts=[(XO,ZS),(XI,ZS),(XI,ZI),(XE,ZI),(XE,TS),(TW,TS),(TW,ZO),(XO,ZO)]; ww,wh,wy=.096,.125,0; HS=(.112,.112,.156,.112)
    def hole(*q): return dict(rounds=[(a[0],a[1],a[2]+.05) for a in q if len(a)==4],holes=[(a[0]-a[2]-.05,a[0]+a[2]+.05,a[3],a[1]) if len(a)==4 else (a[0]-.074,a[0]+.074,G+.226,G+.378) for a in q])
    win=lambda u:(u,); gs=G+.240; gu=GX-XI; dr=.098; ds=G+.215; du=.535    # armoury door in the long yard wall
    e1=[win(.165),win(.88),(du,ds,dr,G)]; s0=[win(.33)]; g2=[(gu,gs,GR,G),win(.70)]; n6=[win(.32),win(.70),win(1.08)]; w7=[win(.40),win(.88),win(1.36)]
    OP={0:hole(*s0),1:hole(*e1),2:hole(*g2),6:dict(hole(*n6),size=(.20,.32)),7:dict(hole(*w7),size=(.20,.32))}
    W=b.stone_poly(pts,G,F1,4,open=OP,skip=(4,5),hs=HS,upto={1:2,2:2},size=(.16,.26)); c=.006; co=lambda x0,x1,z0,z1,y0=G,y1=F1:b.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),'mortar',ch=0.,group='core',dens=.15)
    co(XO+c,XI-c,ZO+c,ZS-c); gz=ZI-.15; co(XI-c,GX-GR,ZO+c,ZI-c); co(GX+GR,XE-c,ZO+c,ZI-c); co(GX-GR,GX+GR,ZO+c,gz); co(GX-GR,GX+GR,gz,ZI-c,gs+GR+.004,F1)
    for i,L in ((0,s0),(1,[e1[0],e1[1]]),(2,[g2[1]]),(6,n6),(7,w7)):
        for q in L:
            with b.share('win',ww,wh): b.window(Wall(W[i].at(0,0,.006 if i in (1,2) else 0),W[i].U),q[0],G+.302,ww,.108,shutters=False,proud=.024)
    # yard sides: plaster and posts above a low stone plinth
    v0=G+sum(HS[:2])*(F1-G)/sum(HS); L1,L2=ZS-ZI,XE-XI; b.panel(W[1],.07,L1,v0,F1,[(du,ds,dr+.02)]); b.panel(W[2],0,L2-.07,v0,F1,[(gu,gs,GR+.02)])
    pst=lambda w,u,c=0.,t=.044:b.strip(w,(u,v0-.002),(u+c,F1+.004),t*b.u(.95,1.08),.026-(.006 if c else 0),mid=False,group='frame',**(dict(ch=0.) if c else {}))
    for u in (.265,.735,L1-.022): pst(W[1],u)
    pst(W[1],.30,.06,.034); pst(W[1],.775,-.0) if 0 else None; pst(W[1],L1-.05,-.07,.034)
    pst(W[2],.030); pst(W[2],.066,.07,.034)
    # gate: deep stone arch, open leaves of the portcullis above, plank gate at the back
    w=W[2]; b.arch(w,gu,gs,GR,G,t=.062,n=9,jambs=3,proud=.034); bk=Wall((XI,0,gz),(1,0,0)); b.slab(bk,[[gu-GR,G],[gu+GR,G],[gu+GR,gs+GR],[gu-GR,gs+GR]],-.01,.001,'dark',group='gate')
    for i in range(6): u=gu-GR+2*GR*(i+.5)/6; b.slab(bk,[[u-GR/6+.002,Yg],[u+GR/6-.002,Yg],[u+GR/6-.002,gs+GR],[u-GR/6+.002,gs+GR]],0,.012+b.u(0,.003),'board',capch=.003,grain='v',group='gate')
    for y in (.09,.25): b.strip(bk,(gu-GR,G+y),(gu+GR,G+y),.024,.022,.012,'iron',ch=.003,mid=False,group='gate')
    for sd in (-1,1): s_=np.array([-sd,0,0]); b.slab(Wall((GX+sd*GR,0,ZI-.02 if sd>0 else gz),(0,0,-sd)),[[0,G],[.13,G],[.13,gs+GR],[0,gs+GR]],-.004,0,'stone',group='gate',dens=.6)
    p=Wall((XI,0,ZI-.045),(1,0,0))
    for i in range(5): u=gu+GR*(-.8+.4*i); b.strip(p,(u,gs+GR*.02),(u,gs+GR),.019,0,.019,'board',ch=.003,mid=False,group='gate'); b.add(loft(b.m['iron2'],p.at(u,gs+GR*.02+.004,-.0095),frame((0,-1,0)),[(0,rect(.020,.020)),(.030,rect(.003,.003))],0.,cap=(False,True),group='gate',lod2=False))
    for v in (.22,.60): b.strip(p,(gu-GR,gs+GR*v),(gu+GR,gs+GR*v),.018,.006,.015,'beam',ch=.003,mid=False,group='gate')
    # armoury door
    w=W[1]; b.arch(w,du,ds,dr,G,t=.052,n=7,jambs=3); b.door(w,du,Yg,2*dr,ds+dr-Yg,planks=5,rec=.008); b.swords(w,du,ds+dr+.092,L=.155,d=.024,shield=.046)
    P1=W[1].at(du,Yg-G+G-.002,.055); b.box(P1+Y*.010,(.10,.026,.235),'stone',ch=.008,jit=.004,group='step')
    upper(b); tower(b); roof(b); yard(b)
    for p in b.parts:                                                       # less texture on the outer sides, which the game camera hardly sees
        a=p.arr(1)[0].reshape(-1,3).mean(0)
        if p.group in ('stone','frame','win','batt','merlon','plaster') and (a[0]<XO+.04 or a[2]<ZO+.04): p.dens*=.8
    b.settle(lambda V:np.stack([V[...,0],np.maximum(V[...,1],G),V[...,2]],-1))
    V=np.concatenate([p.arr(0)[0].reshape(-1,3) for p in b.parts]); lo,hi=V.min(0),V.max(0); a,c=np.array([-.953,-.945]),np.array([.959,.944]); k=[0,2]; sc=(c-a)/(hi-lo)[k]; print('fit to the old footprint, scale',sc.round(3))
    def fit(V): o=V.copy(); o[...,k]=(V[...,k]-lo[k])*sc+a; return o
    b.fit=fit; b.settle(fit); return b
def upper(b):
    """timbered upper floor"""
    pr=.024; sill=.062; plate=.05; v0=F1+sill; v1=E-plate; vm=(v0+v1)/2+.004; wa,wb=.088,.105
    Wl=dict(S=(Wall((XO,0,ZS),(1,0,0)),2*HZ),YE=(Wall((XI,0,ZS),(0,0,-1)),ZS-ZI),YS=(Wall((XI,0,ZI),(1,0,0)),XE-XI),EE=(Wall((XE,0,ZI),(0,0,-1)),ZI-TS),N=(Wall((TW,0,ZO),(-1,0,0)),TW-XO),W=(Wall((XO,0,ZO),(0,0,1)),ZS-ZO))
    beamends=dict(S=(.030,.030),YE=(.030,0),YS=(0,.030),EE=(.030,-.01),N=(-.01,.030),W=(.030,.030))
    for n,(w,L) in Wl.items():
        a,c=beamends[n]; b.slab(w,[[0,F1],[L,F1],[L,E],[0,E]],-.03,0,'plaster',group='plaster',dens=.9 if n in 'NW' else 1.)
        k=max(3,int(L/.4)); 
        for y,h,m,d in ((F1+sill/2-.004,sill+.008,'board',.030),(E-plate/2,plate,'beam',.020)): b.strip(w,(-a,y),(L+c,y),h,d+(.004 if n in ('S','YS','N') else 0),.05,m,capch=0,group='frame')
    # corner posts and block ends of the main beam
    for x,z,sx,sz in ((XO,ZS,-1,1),(XI,ZS,1,1),(XE,ZI,1,1),(XO,ZO,-1,-1)):
        b.beam((x+sx*(pr-.034),v0-.004,z+sz*(pr-.034)),(x+sx*(pr-.034),v1+.004,z+sz*(pr-.034)),.078,.078,up=(1,0,0),mat='beam',mid=False,group='frame'); b.box((x+sx*.004,F1+sill/2-.004,z+sz*.004),(.128,.104,.128),'honey',ch=.020,puff=.14,jit=.003,group='knob')
    post=lambda n,u,t=.044:b.strip(Wl[n][0],(u,v0-.004),(u,v1+.004),t*b.u(.92,1.1),pr-.004+b.r(.002),group='frame',mid=False); brace=lambda n,a,c,t=.034:b.strip(Wl[n][0],(a,v0-.002),(c,v1+.002),t,pr-.010,group='frame',mid=False,ch=0.)
    def wn(n,u,a=wa,sh=False):
        if sh: b.window(Wl[n][0],u,vm,a,wb,shutters=True)
        else:
            with b.share('up',a): b.window(Wl[n][0],u,vm,a,wb,shutters=False)
    wn('S',.33,sh=True); post('S',.165); post('S',.495); brace('S',.045,.13); brace('S',.615,.53)
    L=ZS-ZI
    for u in (.20,.55,.87): wn('YE',u)
    post('YE',.375); post('YE',.71); brace('YE',.045,.115); brace('YE',L-.035,L-.095)
    LS=XE-XI; wn('YS',.22); wn('YS',.62); post('YS',.42); brace('YS',.035,.10); brace('YS',LS-.045,LS-.12); brace('YS',.40,.33); brace('YS',.44,.51)
    brace('EE',.05,.16); post('EE',.19)
    LN=TW-XO
    for u in (.36,1.02): wn('N',u)
    post('N',.17); post('N',.69); brace('N',.67,.55); brace('N',.71,.83); brace('N',LN-.045,LN-.16)
    LW=ZS-ZO
    for u in (.34,.92,1.48): wn('W',u)
    post('W',.62); post('W',1.20); brace('W',.045,.15); brace('W',.60,.50); brace('W',1.22,1.32); brace('W',LW-.045,LW-.13)
    # south gable, half gable against the tower
    w,_=Wl['S']; t=lambda u:E+(HZ-abs(u-HZ))*TAN-.012; b.slab(w,[[0,E-.01],[2*HZ,E-.01],[HZ,t(HZ)]],-.03,0,'plaster',group='plaster'); b.window(w,HZ,E+.118,.082,.085,shutters=False)
    for sd in (-1,1): b.strip(w,(HZ+sd*.098,E-.004),(HZ+sd*.098,t(HZ+sd*.098)-.01),.040,pr-.004,mid=False,group='frame'); b.strip(w,(HZ+sd*.285,E-.006),(HZ+sd*.115,E+.112),.032,pr-.010,mid=False,group='frame')
    w,l=Wl['EE']; b.slab(w,[[0,E-.01],[l+.02,E-.01],[l+.02,E+(l+.02)*TAN-.012]],-.03,0,'plaster',group='plaster'); b.strip(w,(.19,E-.004),(.19,E+.19*TAN-.03),.040,pr-.004,mid=False,group='frame')
    # brackets under the eaves beam in the yard
def roof(b):
    i0=len(b.parts); V0,V1=XE+.036,ZS+.034; r=b.roof_l(XO,ZO,HZ,E,TAN,V0,V1,over=.048,strips=4,inset=.052,rows=4,tw=.185,th=.022,x1b=TW+.01,wild=1.9,lap=1.24); yr=r['yr']; cx,cz=r['x'],r['z']; h=.022
    b.ridge_beam((cx,yr+h,V1+.012),(cx,yr+h,cz-.035),w=.092,h=.074,knobs=(.142,0),straps=(.30,)); b.ridge_beam((cx+.040,yr+h-.002,cz),(TW-.034,yr+h-.002,cz),w=.086,h=.070,straps=(.52,))
    d=lambda q:(XO+q,E+q*TAN+.018,ZO+q); b.ridge_beam(d(HZ-.03),d(.062),w=.070,h=.056,n=2)                 # hip to the outer corner
    # verge boards: gable, half gable
    zb=V1+.006; yb=lambda q:E+q*TAN
    b.barge((cx,yb(HZ)+.002,zb),(XI+.054,yb(-.054),zb),(0,0,1),w=.088,T=.048,lift=.022); b.barge((cx,yb(HZ)+.002,zb),(XO+.056,yb(.056),zb),(0,0,1),w=.088,T=.048,lift=.022)
    xb=V0+.006; b.barge((xb,yb(ZI-TS-.034),TS+.034),(xb,yb(-.054),ZI+.054),(1,0,0),w=.076,T=.044,lift=.022)
    for q in (.262,):                                                       # iron bands near the feet of the boards
        c=N(np.array([1,-TAN,0])); up=N(Y-c*c[1]); b.strap(np.array([cx,yb(HZ)+.002,zb])+(np.array([XI+.054,yb(-.054),zb])-np.array([cx,yb(HZ)+.002,zb]))*.86+up*.022,c,.088,.048,L=.048,up=(0,0,1)); c=c*[-1,1,1]; up=up*[-1,1,1]; b.strap(np.array([cx,yb(HZ)+.002,zb])+(np.array([XO+.056,yb(.056),zb])-np.array([cx,yb(HZ)+.002,zb]))*.84+up*.022,c,.088,.048,L=.048,up=(0,0,1))
        c=N(np.array([0,-TAN,1])); up=N(Y-c*c[1]); f0,f1=np.array([xb,yb(ZI-TS),TS-.004]),np.array([xb,yb(-.054),ZI+.054]); b.strap(f0+(f1-f0)*.84+up*.022,c,.076,.044,L=.046,up=(1,0,0))
    # flag on the ridge corner
    b.box((cx,yr+h+.012,cz),(.096,.070,.096),'iron',ch=.012,group='strap'); b.flag((cx,yr+h+.045,cz),.734-.028-(yr+h+.045),(.80,0,-.60),size=(.225,.150),r=.0125)
    S=lambda x:x*x*(3-2*x); cl=lambda x:np.clip(x,0,1)
    def sag(V):
        u=np.maximum(V[...,0]-cx,V[...,2]-cz); L=np.where(V[...,0]-cx>V[...,2]-cz,TW-cx,ZS-cz); f=S(cl(u/.5))*S(cl((L-u)/.4)); k=np.clip((V[...,1]-E)/(yr-E),0,1.15); o=V.copy(); o[...,1]-=.017*f*k; return o
    b.settle(sag,[p for p in b.parts[i0:] if p.group not in ('barge','flag','pole')])
    # gutters and parapets on the outer sides
    q=.050; g=E+.024; b.beam((XO+q,g,ZS+.02),(XO+q,g,ZO+.04),.05,.03,mat='lead',ch=0.,mid=False,group='gutter'); b.beam((XO+.04,g,ZO+q),(TW+.01,g,ZO+q),.05,.03,mat='lead',ch=0.,mid=False,group='gutter')
    y=E-.004; b.battlements((XO,y,ZS+.030),(XO,y,ZO-.030),(-1,0,0),merlon_ends=(True,True)); b.battlements((TW+.004,y,ZO),(XO+.045,y,ZO),(0,0,-1),merlon_ends=(True,False))
def tower(b):
    y1=.357; HT=np.array([.122,.118,.146,.122,.140,.122,.146,.120]); HT=HT*(y1-G)/HT.sum(); ya,yb=G+HT[:2].sum(),G+HT[:6].sum(); hh=HT[2]
    Q={0:[yb],1:[ya,yb],2:[ya,yb]}; W=b.tower(TC+[0,G,0],TR,G,y1,8,open={k:dict(holes=[(TR-.052,TR+.052,y+.004,y+hh-.004) for y in v]) for k,v in Q.items()},quoin=.085,size=(.15,.24),hs=HT)
    for k,v in Q.items():
        for y in v:
            with b.share('tw'): b.window(W[k],TR,y+hh/2+.002,.056,hh-.046,shutters=False,proud=.026)
    # string course, platform, open top floor
    for y,h,o in ((F1+.02,.050,.030),(y1+.024,.056,.044)):
        for i,(d,t) in enumerate(((np.array([1.,0,0]),np.array([0,0,1.])),(np.array([1.,0,0]),np.array([0,0,-1.])),(np.array([0,0,1.]),np.array([1.,0,0])),(np.array([0,0,1.]),np.array([-1.,0,0])))):
            L=TR+o if i<2 else TR+o-.06; m=1
            for j in range(m): a=-L+2*L*j/m; q=2*L/m; b.box(TC+d*(a+q/2)+t*(TR+o-.030)+Y*y,(q-.004,h,.06) if i<2 else (.06,h,q-.004),'stone',ch=.012,puff=.14,jit=.002,group='ring')
    yp=y1+.052; b.box(TC+Y*(yp-.02),(2*TR,.03,2*TR),'grey',ch=0.,group='floor',dens=.5); yt=yp+.110
    for sx in (-1,1):
        for sz in (-1,1): b.beam(TC+[sx*(TR-.018),yp-.01,sz*(TR-.018)],TC+[sx*(TR-.018),yt,sz*(TR-.018)],.056,.056,up=(1,0,0),mat='beam',mid=False,group='tframe')
    for i,(d,t) in enumerate(((np.array([1.,0,0]),np.array([0,0,1.])),(np.array([1.,0,0]),np.array([0,0,-1.])),(np.array([0,0,1.]),np.array([1.,0,0])),(np.array([0,0,1.]),np.array([-1.,0,0])))):
        L=TR+.012; b.beam(TC+t*(TR-.018)-d*L+Y*(yt-.014),TC+t*(TR-.018)+d*L+Y*(yt-.014),.05,.046,mat='board',mid=False,capch=.005,group='tframe')
        b.box(TC+t*(TR-.018)+Y*(yp+.020),(.115,.040,.045) if i<2 else (.045,.040,.115),'stone',ch=.010,puff=.14,group='ring')
    b.box(TC+Y*(yp+.05),(.11,.10,.11),'dark',ch=0.,group='floor') if 0 else None
    b.tower_roof(TC+Y*(yt+.008),TR,.176,over=.026,rows=3,tw=.13,th=.021,wild=1.8,finial=.062,hip=.050)
def yard(b):
    x1,z1=.878,.866; xo,zo=.900,.905; ox=(.335,.585)
    b.yard([[(XI-.0,ZI),(xo-.03,ZI),(xo-.03,zo-.03),(XI-.0,zo-.03)]],Yg,dens=.62); b.yard([[(XE-.02,TS-.0),(xo-.03,TS),(xo-.03,ZI),(XE-.02,ZI)],[(GX-GR,ZI-.15),(GX+GR,ZI-.15),(GX+GR,ZI),(GX-GR,ZI)]],Yg,dens=.62)
    b.yard([[(ox[0]+.01,zo-.03),(ox[1]-.01,zo-.03),(ox[1]+.035,.918),(ox[1]+.012,.934),(ox[1]-.07,.943),(ox[0]+.10,.939),(ox[0]+.01,.944),(ox[0]-.030,.930),(ox[0]-.04,.914)]],Yg-.0004,dens=.8,warp=lambda V:V-Y*(np.clip((V[...,2]-(zo-.02))/.057,0,1)*.024)[...,None])
    b.low_wall((XI+.012,G,z1),(ox[0]-.045,G,z1)); b.low_wall((ox[1]+.045,G,z1),(x1-.045,G,z1)); b.low_wall((x1,G,z1-.045),(x1,G,TS+.018))
    b.pillar((x1,G,z1),.098,.185); 
    for x in ox: b.pillar((x,G,z1),.094,.215)
    g=lambda x,z:np.array([x,Yg-.002,z])
    b.dummy(g(.655,.30),yaw=np.radians(-62),H=.262,lean=.03,helmet=True); b.dummy(g(.725,.055),yaw=np.radians(-75),H=.252,lean=-.05,shield=False)
    b.weapon_rack(g(.02,.655),yaw=np.radians(28),L=.36,H=.135,spears=5,shields=2)
    b.barrel(g(-.135,.045),.050,.125); b.barrel(g(-.145,-.080),.046,.115); b.crate(g(.520,-.150),(.105,.085,.10),yaw=.18); b.bale(g(.735,.62),1.2,(.15,.08,.095)); b.bale(g(.790,.485),1.75,(.15,.08,.095))
    for x,z,s in ((.44,.30,.022),(.28,.10,.016),(.80,.72,.024),(.74,-.36,.024),(.83,-.28,.017)): b.box(g(x,z)+Y*s*.25,(s*1.3,s*.8,s),'stone',R=frame(H_(b.r(),0,b.r())+[.1,0,0])[[0,2,1]]*[[1],[1],[-1]],ch=0.,puff=.8,jit=s*.1,group='pebble',lod2=False,lod1=False)
def proxies():
    """stone walls of the far level as plain boxes"""
    p=B2(3); i=.004; bx=lambda x0,x1,y0,y1,z0,z1:p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),'stone',ch=0)
    bx(XO-i,XI+i,G,F1,ZO-i,ZS+i); gz=ZI-.15; bx(XI,GX-GR,G,F1,ZO-i,ZI+i); bx(GX+GR,XE+i,G,F1,ZO-i,ZI+i); bx(GX-GR,GX+GR,G+.240+GR*.75,F1,gz,ZI+i); bx(GX-GR,GX+GR,G,F1,ZO-i,gz-.001)
    t=TR+.008; bx(TC[0]-t,TC[0]+t,G,.362,TC[2]-t,TC[2]+t)
    return p
if __name__=='__main__':
    from blib import far
    b=build(); p=proxies(); p.settle(b.fit); far.window_slabs(b.parts,p,b.m['glass'])
    far.export(b,G,'barracks2','kaserne2',p.parts,lambda q:q.group not in ('stone','win','door','core','leaf','pebble'),quick='quick' in sys.argv)
