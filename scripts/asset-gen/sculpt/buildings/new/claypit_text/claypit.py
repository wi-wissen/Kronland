"""Clay pit, three levels. python claypit.py 1|2|3 [block|quick]   (1 unit = 1.742 tiles, ground y = 0, rim polygon = hole in the terrain)"""
import sys,json,numpy as np
from blib.pit import *
from blib import mats as M, far, bake as K
SC=1.742; HALF=1.5/SC
def level1():
    b=PB(11); c0=S(.0,.02)[[0,2]]; th,O=outline([(.52,-.02),(.47,.30),(.20,.51),(-.16,.53),(-.45,.33),(-.54,-.02),(-.43,-.35),(-.12,-.52),(.24,-.49),(.45,-.31)],48,c0,4,(.026,.012)); D=S(-.02,-.04)[[0,2]]; E=S(.03,.0)[[0,2]]; W0=S(.06,.03); dep=.40
    b.pit(th,O,c0,[(.965,-.075,c0,.8,(0,0)),(.90,-.17,c0,1.2,(0,0)),(.80,-.265,D,1.,(0,0)),(.64,-.315,D,.9,(0,0)),(.42,-.365,E,.6,(0,0)),(.20,-.395,E,.2,(0,0))],dep,drop1=(3,6),bands=[(0,5),(5,8)],planar=(1,),sect=5)
    b.pud(S(.03,.02,-.374),.165); rt=lambda a,q:b.ring_t(O,c0,a,q)
    # spoil on the working side, turf hanging over elsewhere
    t=rt(.75,-.75); b.apron(O,t-.10,t+.09,.115,.036); t=rt(-.95,.30); b.apron(O,t-.055,t+.08,.095,.028); t=rt(.2,1.); b.apron(O,t-.05,t+.045,.06,.018)
    for a,q,w,d in ((-.6,-.8,.036,.07),(-.15,-1,.045,.085),(.30,-1,.030,.06),(1,.35,.032,.05),(.75,.8,.045,.05),(-.35,.95,.04,.045),(-1,-.25,.030,.06)): t=rt(a,q); b.sod(O,t-w,t+w,d,lod2=w>.031)
    # tripod of rough poles
    ap=S(.01,-.03,.93); feet=[S(-.605,.20,-.02),S(.47,.44,-.02),S(.30,-.60,-.02)]
    for f,e,r in zip(feet,(.17,.12,.21),(.034,.032,.033)): d=N(ap-f); q=np.cross(d,Y)*.026; b.pole(f,ap+d*e+q*1.0,r)
    b.lash(ap-Y*.015,Y+S(.05,.05),.078,.085,8,4); top=ap-Y*.06; bk=S(.0,-.03,.115); h=b.bucket(bk,.066,.100)
    b.wheel(ap-Y*.115,T_,.045,.024,.018,8,2,hub=.014); b.cord(ap-Y*.115,ap-Y*.03,.008); b.cord(h,ap-Y*.115+R_*.043,.0085); b.cord(ap-Y*.115-R_*.044,S(-.50,.19,.175),.0085)
    with b.opts(lod2=False): b.lash(feet[0]+N(ap-feet[0])*.215,N(ap-feet[0]),.040,.045,7,2)
    b.flag(ap+N(ap-feet[2])*.17+Y*.0,.17,S(.95,.25),size=(.175,.115),r=.011)
    b.ladder(S(-.30,.05,-.345),S(-.475,-.16,.115),.125,5,.028,side=S(.62,-.8))
    # spade, baskets, crumbs
    b.basket(S(.64,-.06,-.003),.070,.082,.060); b.basket(S(.60,-.225,-.003),.060,.074,.052); b.spade(S(.12,.60,-.045),S(.10,.22,1.),.27,S(1,-.1)); b.lump(S(.50,-.40,-.004),.085,.062); b.lump(S(.40,-.47,-.004),.055,.040,n=6)
    crumbs(b,O,rt,18,((.75,-.75,.11,.13),(-.95,.30,.08,.11),(.2,1.,.06,.07))); return b,O,[]
def crumbs(b,O,rt,n,where):
    for i in range(n):
        a,q,s_,w=where[i%len(where)]; p,o=b.rimat(O,rt(a,q)+b.r(s_)); d=w*b.u(.35,1.25); b.clod([p[0]+o[0]*d,0,p[1]+o[1]*d],b.u(.011,.021),lod2=False,lod1=i%2==0)
def level2():
    b=PB(22); c0=S(.02,.03)[[0,2]]; th,O=outline([(0.640,0.029),(0.574,0.405),(0.254,0.630),(-0.159,0.612),(-0.516,0.405),(-0.629,0.029),(-0.516,-0.347),(-0.197,-0.573),(0.198,-0.592),(0.518,-0.366)],56,c0,9,(.030,.017)); D=S(-.05,-.115)[[0,2]]; E=S(-.05,-.13)[[0,2]]; dep=.60
    b.pit(th,O,c0,[(.97,-.09,c0,.8,(0,0)),(.915,-.215,c0,1.,(0,0)),(.66,-.235,D,1.2,(.03,.04)),(.60,-.36,D,1.1,(0,0)),(.51,-.47,D,.9,(0,0)),(.32,-.555,E,.6,(0,0)),(.15,-.59,E,.2,(0,0))],dep,drop1=(2,5,7),bands=[(0,3),(3,4),(4,6),(6,9)],planar=(3,),sect=5)
    b.pud(S(-.05,-.10,-.566),.175); rt=lambda a,q:b.ring_t(O,c0,a,q)
    t=rt(.95,.25); b.apron(O,t-.10,t+.075,.12,.036); t=rt(-.9,.45); b.apron(O,t-.07,t+.07,.10,.03); t=rt(.5,-.9); b.apron(O,t-.05,t+.05,.085,.026)
    for a,q,w,d in ((-.7,-.75,.034,.07),(-.25,-1,.036,.08),(.15,-1,.026,.06),(.55,.85,.034,.05),(.0,1.,.03,.045),(-.45,.9,.030,.045),(-1,-.2,.030,.06)): t=rt(a,q); b.sod(O,t-w,t+w,d,lod2=w>.031)
    # winch house on two trunks across the back of the hole, turned a little to the view
    Ra=N(S(.94,-.30)); Ta=N(S(.30,.94)); o=S(-.04,-.215); W=lambda a,q,y=0.:o+Ra*a+Ta*q+Y*y; q1=.118; yb=.040; yd=.375
    for q,l0,l1 in ((-q1,-.64,.64),(q1,-.74,.68)): b.pole(W(l0,q,yb),W(l1,q+.01,yb+.004),.046,8)
    for a in (-.235,.235):
        for sg in (-1,1): b.beam(W(a,sg*q1,yb+.03),W(a,sg*.018,.565),.060,.060,up=Ra,mat='beam',group='post')
        b.beam(W(a,-q1+.05,.205),W(a,q1-.05,.205),.044,.044,mat='board',mid=False,group='post'); b.strap(W(a,0,.535),Y,.075,.090,.034,up=Ra); b.beam(W(a,0,.54),W(a,0,.655),.052,.052,up=Ra,mat='beam',mid=False,group='post')
    b.beam(W(-.29,0,.575),W(.29,0,.575),.048,.048,mat='beam',mid=False,group='post')
    b.pole(W(-.33,0,yd),W(.335,0,yd),.032,8); b.lathe(W(-.13,0,yd),Ra,[(0,.03),(.004,.058),(.22,.060),(.224,.03)],9,'rope',group='drum')
    b.wheel(W(-.325,0,yd),Ra,.125,.030,.026,9,2,hub=.026); e=W(-.345,0,yd)+Ta*.075+Y*.070; b.shaft(e,e-Ra*.085,.015,'honey',6)
    cr=W(.335,0,yd); b.beam(cr,cr+Ta*.065+Y*.095,.024,.024,up=Ra,mat='iron',mid=False,group='crank'); b.shaft(cr+Ta*.065+Y*.095-Ra*.01,cr+Ta*.065+Y*.095+Ra*.095,.015,'honey',6)
    b.hood(W(0,0,.690),Ra,.60,.205,.82,rows=3,tw=.105)
    h=b.bucket(W(0,.058,-.075),.074,.110); b.cord(h,W(0,.060,yd),.009)
    b.flag(W(.24,0,.71),.22,S(.95,.3),size=(.200,.130),r=.012)
    # gangway to the terrace, ladder into the deep part
    b.ramp(b.at(rt(.99,.02),1,.03)+Y*.016,b.at(rt(.86,.46),3,-.085)+Y*.022,.18); b.ladder(S(-.30,.03,-.50),S(-.44,.13,-.10),.115,4,.026,side=S(.45,.9))
    # barrow, drying board, baskets, spade
    b.barrow(S(-.36,.72,-.002),yaw=np.arctan2(.2,.9),k=1.05); 
    b.board_row(S(.875,-.16),S(.10,1.)); b.basket(S(.86,.17,-.003),.066,.08,.058); b.lump(S(-.62,.60,-.004),.095,.070); b.lump(S(-.71,.53,-.004),.06,.045,n=6); b.spade(S(-.63,.60,.03),S(-.15,-.1,1.),.27,S(.9,.4)); b.basket(b.at(rt(.45,.9),3,-.07)+Y*.004,.052,.066,.045)
    crumbs(b,O,rt,22,((.95,.25,.12,.13),(-.9,.45,.09,.12),(.5,-.9,.07,.11))); return b,O,[]
def board_row(b,c,d,n=5,L=.46):
    """row of clay lumps drying on a board on two trestles"""
    d=N(d); o=np.cross(d,Y); h=.082
    for x in (-.36,.36): b.beam(c+d*x*L-o*.075+Y*h*.45,c+d*x*L+o*.075+Y*h*.45,.045,h*.95,mat='beam',mid=False,group='stack')
    for z in (-.036,.036): b.beam(c-d*L/2+o*z+Y*(h+.010),c+d*L/2+o*z+Y*(h+.010),.068,.020,mat='honey',capch=.003,group='stack')
    for i in range(n): x=(i-(n-1)/2)*L*.94/n; R=rotY(np.arctan2(d[2],d[0])+b.r(.14)); b.box(c+d*x+o*b.r(.008)+Y*(h+.020+.026),(.066,.050,.092),'block',R=R,ch=.010,capch=(0,.012),puff=.25,jit=.005,group='block')
PB.board_row=board_row
def level3():
    b=PB(33); c0=S(.10,.0)[[0,2]]; th,O=outline([(0.779,0.019),(0.798,0.435),(0.628,0.747),(0.231,0.794),(-0.166,0.709),(-0.289,0.378),(-0.468,0.113),(-0.714,-0.095),(-0.780,-0.397),(-0.629,-0.699),(-0.261,-0.775),(0.061,-0.680),(0.306,-0.472),(0.590,-0.340)],60,c0,5,(.028,.016)); D=S(.08,-.07)[[0,2]]; E=S(.14,-.12)[[0,2]]; dep=.86
    b.pit(th,O,c0,[(.975,-.10,c0,.8,(0,0)),(.93,-.235,c0,1.,(0,0)),(.755,-.255,D,1.3,(.05,-.05)),(.715,-.38,D,1.1,(0,0)),(.665,-.50,D,.9,(0,0)),(.485,-.52,E,1.1,(-.05,.05)),(.44,-.66,E,.9,(0,0)),(.35,-.77,E,.7,(0,0)),(.19,-.835,E,.4,(0,0))],dep,drop1=(2,5,8),bands=[(0,3),(3,4),(4,6),(6,7),(7,11)],planar=(4,),sect=5)
    b.pud(S(.14,-.10,-.815),.170); rt=lambda a,q:b.ring_t(O,c0,a,q)
    t=rt(.9,-.12); b.apron(O,t-.075,t+.06,.11,.034); t=rt(-.75,.65); b.apron(O,t-.075,t+.06,.085,.030); t=rt(-.45,-.9); b.apron(O,t-.05,t+.05,.09,.028); t=rt(.3,1.); b.apron(O,t-.05,t+.05,.07,.024)
    for a,q,w,d in ((-.05,-1,.030,.07),(.45,-1,.030,.07),(.25,-1,.020,.06),(.75,.75,.028,.05),(-.2,1.,.025,.05),(-1,-.25,.028,.07)): t=rt(a,q); b.sod(O,t-w,t+w,d,lod2=w>.031)
    crane(b)
    # gangways winding down
    b.ramp(b.at(rt(-.02,-1),1,.03)+Y*.016,b.at(rt(-.30,-1),3,-.10)+Y*.022,.18); b.ramp(b.at(rt(-1,-.12),4,.05)+Y*.016,b.at(rt(-1,.35),6,-.085)+Y*.022,.15); b.ladder(b.at(rt(.95,.10),9,-.03),b.at(rt(1,-.02),7,.02)+Y*.09,.12,5,.027,side=S(-.1,1))
    # drying shed at the back left corner
    shed(b,.530,-.640)
    b.basket(S(.90,.20,-.003),.064,.078,.055); b.basket(S(.80,.335,-.003),.058,.072,.05); b.lump(S(-.62,-.62,-.004),.10,.075); b.spade(S(-.61,-.61,.03),S(-.2,-.1,1.),.27,S(.9,.4)); b.basket(b.at(rt(-.62,-1),3,-.07)+Y*.005,.052,.066,.045)
    crumbs(b,O,rt,24,((.9,-.12,.10,.13),(-.75,.65,.09,.12),(-.45,-.9,.06,.10),(.3,1.,.06,.07))); return b,O,[]
def crane(b):
    """treadwheel crane: braced mast on the left, walking wheel in front of it, long stayed jib over the pit"""
    ca,cb=-.72,-.055; H=1.46; m=lambda a,q,y:S(ca+a,cb+q,y); b.beam(m(0,0,-.01),m(0,0,H),.098,.098,up=T_,mat='beam',taper=.86,ch=.014,capch=.012,group='mast')
    for sg in (-1,1): b.beam(m(sg*.32,0,-.01),m(sg*.035,0,.86),.066,.062,up=T_,mat='beam',group='post')
    b.beam(m(0,-.32,-.01),m(0,-.035,.90),.062,.062,up=R_,mat='beam',group='post'); b.beam(m(-.37,0,.022),m(.37,0,.022),.075,.055,mat='board',capch=.008,group='post')
    for y in (.80,1.36): b.strap(m(0,0,y),Y,.098,.098,.05,up=T_)
    yc=.375; wb=.185; b.shaft(m(0,.02,yc),m(0,.345,yc),.032,'beam',8); b.treadwheel(m(0,wb,yc),T_,.345,.170)
    for sg in (-1,1): b.beam(m(sg*.13,.335,-.01),m(sg*.012,.315,yc+.045),.050,.046,up=T_,mat='beam',mid=False,group='post')
    p0,p1=m(.02,0,.84),S(.36,-.02,1.60); d=N(p1-p0); j=lambda x:p0+(p1-p0)*x
    b.beam(p0,p1,.104,.104,up=Y,mat='beam',taper=.74,ch=.014,capch=.010,group='jib')
    for x in (.07,.52,.955): b.strap(j(x),d,.104*(1-.26*x),.104*(1-.26*x),.048)
    b.beam(m(.03,0,.46),j(.42)-Y*.02,.056,.052,up=T_,mat='board',group='jib')
    mt=m(0,0,H-.045); b.cord(mt,j(.93)+Y*.04,.0105); b.cord(mt,j(.50)+Y*.04,.0085); b.cord(mt,m(-.35,-.02,.03),.0105)
    tip=j(.97); b.wheel(tip-Y*.080,T_,.060,.030,.020,8,2,hub=.018)
    for sg in (-1,1): b.beam(tip-Y*.11+T_*.026*sg,tip+T_*.026*sg,.028,.011,up=R_,mat='iron',mid=False,group='jib')
    x=tip-Y*.080; tb=x+R_*.058; h2=b.bucket(np.array([tb[0],.03,tb[2]]),.115,.155); b.cord(h2,tb,.0115); b.cord(x-R_*.05+Y*.02,m(.03,.075,yc+.03),.0105)
    b.lathe(m(0,.055,yc),T_,[(0,.03),(.003,.055),(.045,.055),(.048,.03)],8,'rope',group='drum')
    b.flag(m(0,0,H-.005),.27,S(.95,.3),size=(.235,.150),r=.0135)
def shed(b,x,z):
    """open drying shed: four posts, two racks of clay blocks, silvery split shingles; opens towards +z"""
    w,d=.215,.115
    for sx in (-1,1):
        for sz in (-1,1): b.beam((x+sx*w,-.004,z+sz*d),(x+sx*w,.335,z+sz*d),.046,.046,up=(1,0,0),mat='beam',mid=False,group='post')
        b.beam((x+sx*w,.335,z-d-.05),(x+sx*w,.335,z+d+.05),.042,.044,mat='beam',mid=False,group='post'); b.beam((x+sx*w,.34,z),(x+sx*w,.47,z),.04,.04,up=(1,0,0),mat='beam',mid=False,group='post')
    for sz in (-1,1): b.beam((x-w-.05,.352,z+sz*d),(x+w+.05,.352,z+sz*d),.044,.046,mat='board',mid=False,group='post')
    b.hood((x,.525,z),(1,0,0),.545,.205,.82,rows=3,tw=.105)
    for y in (.045,.180): b.beam((x-w,y,z+.01),(x+w,y,z+.01),.17,.018,mat='honey',mid=False,group='stack')
    b.bricks_((x-.0,.054,z+.045),0,5,2,1,(.068,.040,.062),miss=1); b.bricks_((x-.0,.189,z+.045),0,5,2,1,(.068,.036,.062),miss=2)
def quickblock(b,name,O):
    """grey/plain preview without baking: one texel per triangle"""
    Sx=K.soup(b.parts,0); n=len(Sx['P']); TX=int(np.ceil(np.sqrt(n)))+1; img=np.zeros((TX,TX,3)); uv=np.zeros((n,3,2)); k=0
    for p in b.parts:
        a=p.arr(0); m=len(a[4]); 
        if not m: continue
        x=K.C(); x.P,x.N,x.L=a[0].mean(1),N(a[1].mean(1)),a[2].mean(1); x.seed,x.tone,x.info,x.e=p.seed,p.tone,p.info,np.ones(m); c=p.mat.col(x)*p.tone; i=np.arange(k,k+m); img[i//TX,i%TX]=c; uv[i]=np.stack([i%TX+.5,i//TX+.5],1)[:,None]; k+=m
    K.Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(f'out/{name}_color.png'); K.write('out',name,Sx,uv,TX,material=name,node='Mesh_0',q=95,chroma='4:4:4',color=True,names=dict(color='Image_0'))
if __name__=='__main__':
    lv=int(sys.argv[1]); mode=sys.argv[2] if len(sys.argv)>2 else ''; name='clay_mine'+('' if lv==1 else str(lv)); b,O,px=(level1,level2,level3)[lv-1](); K.HOLE=O
    V=np.concatenate([p.arr(0)[0].reshape(-1,3) for p in b.parts]); lo,hi=V.min(0),V.max(0); sz=hi-lo; print(name,'size tiles',(sz*SC).round(2),'min',lo.round(3),'max',hi.round(3))
    s=min(3*.9/sz[0],3*.9/sz[2]); c=(lo+hi)/2
    json.dump(dict(model=name,outline=[[round(float(x),4),round(float(z),4)] for x,z in O],unitsPerTile=round(1/SC,4),groundY=0,ground=round(float(-lo[1]/sz[1]),4),fill=round(float(.9*SC/s),4),bbox=[lo.round(4).tolist(),hi.round(4).tolist()],outlineTiles=[[round(float((x-c[0])*SC),4),round(float((z-c[2])*SC),4)] for x,z in O]),open(f'out/{name}.pit.json','w'))
    if mode=='block': import collections; print(sum(len(p.tri[0]) for p in b.parts),dict(collections.Counter({g:sum(len(p.tri[0]) for p in b.parts if p.group==g) for g in {p.group for p in b.parts}}))); quickblock(b,name,O)
    else:
      pb=PB(5)
      for Oq,St,up,L,tl,t in getattr(b,'hoods',[]): nn=np.cross(St,up); q=np.array([[-L/2,-.004],[L/2,-.004],[L/2,tl],[-L/2,tl]]); pb.add(loft(pb.m['silver'],Oq+nn*.004,np.array([nn,St,up]),[(0,q),(t*1.3,q)],0.,group='hoodp')).info=dict(v0=0,v1=1)
      far.export(b,0.,name,name,pb.parts,lambda p:p.group not in ('tile','tool'),quick=mode=='quick',low=.02,noblock=('pit','pud','deck'))
