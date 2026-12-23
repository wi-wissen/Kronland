"""castle level 3 (citadel): curtain wall with four corner towers and a gate house, timbered palace with two stair towers, tall keep with gallery, turrets and hip roof"""
import sys
from blib.burg import *
HT=4.20; C0=H_(-.05,0,0); D=.86; HW=.60; TX=.832; Yg=0.
def build(seed=3):
    b=CB(seed); outer(b); palace(b); keep(b); return rooted(b,DEPTH)
def outer(b):
    sl=((0,.95),(1,.60),(3,.95),(6,.60),(8,.95))
    for x in (-1,1):
        for z in (-1,1): b.round_tower((x*TX,0,z*TX),.178,1.12,.60,slits=sl,band=.80,tip=.14)
    a=TX-.14
    for k,(o,u) in enumerate(FOUR):
        if k==1: continue
        with b.share('cur'): b.curtain(Wall(o*D-u*a,u),2*a,HW,3,size=(.22,.36))
        with b.share('butt'):
            for q in (-.24,.24): w=Wall(o*D+u*(q-.05),u); b.box(w.at(.05,.14,.020),(.115,.28,.055),'stone',R=np.array([w.U,w.V,w.N]),ch=0.,capch=(0.,.010),puff=.14,group='butt')
    # east side: gate house between two towers
    o,u=FOUR[1]; gx=.272; gd=.865
    for sd in (-1,1):
        w=Wall(o*D+u*(-a if sd<0 else gx),u); 
        with b.share('curE'): b.curtain(w,a-gx,HW,3)
        b.round_tower((gd-.004,0,sd*gx),.126,1.02,.47,slits=((1,.70),(2,.40),(3,.70)),key='gt',m=6,nb=7,tip=.115,rows=4,out=.034,foot=.035,h=.052,mh=.050)
    w=Wall(o*(gd+.045)-u*.18,u); L=.36; gh=.90; r=.135; sp=.215; b.stones(w,0,L,0,gh,6,size=(.12,.2),proud=(.002,.012),gap=.005,depth=.006,rounds=[(L/2,sp,r+.05)],holes=[(L/2-r-.05,L/2+r+.05,0,sp)]); b.box((gd+.045-.17,gh/2,0),(.33,gh-.004,L),'mortar',ch=0.,group='core',dens=.3)
    b.gate(w,L/2,sp,r,top=.04); b.box(w.at(L/2,.010,.055),(.34,.024,.07),'stone',R=np.array([w.U,w.V,w.N]),ch=0.,capch=(0,.008),group='foot')
    for q in (-.075,.075): b.slit(w,L/2+q,.665,.036,.13,lit=True)
    b.parapet(w,0,L,gh,.07,.06,[(.07,.10),(L-.07,.10)] if 0 else [(L/2-.12,.10),(L/2,.09),(L/2+.12,.10)],mh=.08,proud=.024); W2=Wall(w.at(L,0,-.335),-w.U); b.slab(W2,[[0,0],[L,0],[L,gh],[0,gh]],-.002,.001,'curb',group='inner',dens=.5)
    b.slab(Wall(w.at(0,gh,0),w.U,-w.N),[[0,.04],[L,.04],[L,.34],[0,.34]],-.02,.004,'grey',group='walk',dens=.6)
def palace(b):
    a=.515; f=.66; e=1.23; c=C0
    for k,(o,u) in enumerate(FOUR): 
        with b.share('pal',k%2): w=Wall(c+o*a-u*a,u); b.slab(w,[[0,0],[2*a,0],[2*a,f],[0,f]],-.02,0,'curb',group='pstone',dens=.75)
    b.course(a+.022,a+.022,f-.030,.055,.08,4,c=(c[0],c[2])); b.storey(c,a-.006,f+.020,e,wins=(-.29,0,.29),posts=(-.145,.145),win=(.120,.265),arch=True,brace=0,key='pal',knobs=False)
    b.tower_roof(c+Y*e,a,.70,over=.045,rows=5,tw=.19,th=.022,wild=1.6,finial=0,hip=.052,hseg=.2)
    b.door(Wall(c+H_(a,0,.10),(0,0,-1)),.10,Yg,.16,.30,planks=4,rec=.012); b.arch(Wall(c+H_(a,0,.10),(0,0,-1)),.10,Yg+.22,.08,Yg,t=.036,n=5,jambs=2,proud=.026)
    for x,z in ((-1,1),(1,-1)): b.round_tower(c+H_(x*a,0,z*a),.136,1.74,.54,y0=.30,foot=0,slits=((0,1.42),(3,1.42),(5,1.42),(8,1.42)),key='pt',m=6,nb=7,tip=.125,out=.034)
def keep(b):
    a=.340; y0,y1=1.36,2.30; c=C0; b.shaft(c,a,y0,y1,7,wins=(1.94,),slits=((-.19,1.74),(.19,1.74)))
    b.course(a+.022,a+.022,1.62,.045,.06,3,c=(c[0],c[2]))
    b.gallery(c,a,.422,y1,.185); yb=y1+.10; ye=2.86; b.storey(c,.390,yb,ye,wins=(-.135,.135),posts=(0,),win=(.092,.130),knobs=False,brace=0)
    H=.80; b.main_roof(c,.390,ye,H,flag=HT-ye-H,over=.065,rows=4,tw=.19)
    for x in (-1,1):
        for z in (-1,1): b.round_tower(c+H_(x*.420,0,z*.420),.096,2.92,.45,y0=2.36,foot=0,bottom=.17,slits=((1,2.72),(5,2.72)),key='tu',m=5,n=8,nb=6,rows=4,tip=.105,out=.026,h=.045,mh=.045,sl=(.022,.085),rh=.10)
    x,y,z=b.smoke(HT); b.stack(x,z,3.03,y,.125,5)
def proxies(b,p,l):
    i=.008; bx=lambda x0,x1,y0,y1,z0,z1,m='stone':p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),m,ch=0)
    a=TX-.14; j=D+i; T=.17
    bx(-a,a,0,HW+.004,D-T,j); bx(-a,a,0,HW+.004,-j,-D+T); bx(-j,-D+T,0,HW+.004,-a,a)
    for s in (-1,1): bx(D-T,j,0,HW+.004,*sorted((s*a,s*.25)))
    bx(.575,.918,0,.904,-.18,.18); c=C0; q=.340+i; bx(c[0]-q,c[0]+q,1.36,2.30,c[2]-q,c[2]+q); b.far_towers(p,10 if l==1 else 8,l==2)
    if l==2: pyr(p,c+Y*1.23,.515,.70,.045); pyr(p,c+Y*2.86,.390,.80,.065)
if __name__=='__main__': b=build(); make('castle3','burgw3',b,proxies,lambda T,n:T[...,1].min()<.5 or 1.3<T[...,1].min()<2.2,quick='quick' in sys.argv)
