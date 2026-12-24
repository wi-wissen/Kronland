"""castle level 2 (fortress): the keep of level 1 with a timbered top storey and hip roof, its two stair towers and the hall, now inside a stone curtain wall with four corner towers and a gate block"""
import sys
from blib.burg import *
HT=3.40; C=H_(-.08,0,-.10); A=.36; D=.86; HW=.50; TX=.832; g=1.60; GX=.86
def build(seed=6): b=CB(seed); keep(b); b.hall((C[0]+.13,0,.455),.36,.195,0,.50,tan=1.02,wins=(-.20,.06),posts=(-.07,.20),sides='SEW'); wall(b); return rooted(b,DEPTH)
def keep(b):
    a=A; b.course(a+.045,a+.045,0,.13,.12,4,c=(C[0],C[2]),lod1=False); W=b.shaft(C,a,.10,g+.02,9,wins=(1.27,),slits=((-.19,1.04),(.19,1.04)),size=(.17,.28))
    w=W[1]; dr=.085; ds=.24; b.back(w,a-.125,a+.125,.0,ds+.125,.040,arched=True); b.arch(w,a,ds,dr,.0,t=.046,n=7,jambs=2,proud=.066); b.door(w,a,0,2*dr,ds+dr,planks=5,rec=.040)
    b.course(a+.022,a+.022,.82,.045,.06,3,c=(C[0],C[2])); b.gallery(C,a,.445,g,.200); ye=2.20; b.storey(C,.410,g+.11,ye,wins=(-.15,.15),posts=(0,),win=(.100,.150),knobs=False,brace=.07)
    H=.74; b.main_roof(C,.410,ye,H,flag=HT-ye-H,over=.058,rows=5,tw=.195); x,y,z=b.smoke(HT); b.stack(x,z,2.44,y,.125,5)
    for x,z in ((-1,1),(1,-1)): b.round_tower(C+H_(x*(a+.03),0,z*(a+.03)),.160,1.16,.44,foot=.040,slits=((0,.97),(3,.97),(8,.97)),key='kt',gold=False,crown=False,over=.055,band=.78)
def wall(b):
    a=TX-.14
    for x in (-1,1):
        for z in (-1,1): b.round_tower((x*TX,0,z*TX),.178,.92,.56,slits=((0,.74),(1,.40),(3,.74),(6,.74)),band=.60,gold=False,key='ct')
    for k,(o,u) in enumerate(FOUR):
        if k==1: continue
        with b.share('cur'): b.curtain(Wall(o*D-u*a,u),2*a,HW,3,size=(.22,.36))
    o,u=FOUR[1]; gz=.10; hw=.235                                              # gate block, a little north of the hall
    for z0,z1 in ((a,gz+hw),(gz-hw,-a)): b.curtain(Wall(H_(D,0,z0),u),z0-z1,HW,3,size=(.2,.32))
    x=D+.10; w=Wall(H_(x,0,gz+hw),u); L=2*hw; gh=.74; r=.140; sp=.235; T=.36; sq=[(x-T,gz+hw),(x,gz+hw),(x,gz-hw),(x-T,gz-hw)]
    b.stone_poly(sq,0,gh,5,open={1:dict(rounds=[(hw,sp,r+.052)],holes=[(hw-r-.052,hw+r+.052,0,sp)])},size=(.13,.22),quoin=.115,foot=0.,skip=(3,),quoins=(1,2)); b.box((x-T/2,gh/2,gz),(T-.012,gh-.004,L-.012),'mortar',ch=0.,group='core',dens=.3)
    W2=Wall((x-T,0,gz-hw),(0,0,1)); b.slab(W2,[[0,0],[L,0],[L,gh],[0,gh]],-.002,.004,'curb',group='inner',dens=.6); b.gate(w,hw,sp,r,top=.10)
    for q in (-.075,.075): b.slit(w,hw+q,.560,.034,.115,lit=True)
    b.course(T/2+.024,hw+.024,gh,.075,.062,2,c=(x-T/2,gz)); 
    for i,(o_,u_) in enumerate(FOUR):
        d,l=(hw,T/2) if i%2==0 else (T/2,hw)
        for q in ((-1,-.36,.36,1) if i%2 else (0,)): s=.105; b.box(H_(x-T/2,gh+.075+.04,gz)+o_*(d+.024-.031)+u_*q*(l+.024-s/2),(s,.088,.060),'stone',R=np.array([u_,Y,o_]),ch=.014,capch=(0.,.014),puff=.18,jit=.003,group='merlon')
    b.beam((x-T+.03,gh+.004,gz),(x-.03,gh+.004,gz),L-.06,.03,mat='grey',ch=0.,mid=False,group='walk')

def proxies(b,p,l):
    i=.008; c=C; q=A+i; bx=lambda x0,x1,y0,y1,z0,z1,m='stone':p.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),m,ch=0)
    a=TX-.14; j=D+i; T=.17; bx(c[0]-q,c[0]+q,0,g,c[2]-q,c[2]+q); b.far_towers(p,9 if l==1 else 8,l==2); bx(-a,a,0,HW+.004,D-T,j); bx(-a,a,0,HW+.004,-j,-D+T); bx(-j,-D+T,0,HW+.004,-a,a); bx(D-T,j,0,HW+.004,.10+.235,a); bx(D-T,j,0,HW+.004,-a,.10-.235)
    x=D+.10; bx(x-.36-i,x+i,0,.744,.10-.235-i,.10+.235+i)
    if l==2: b.far_halls(p); pyr(p,c+Y*2.20,.410,.74,.058)
if __name__=='__main__': b=build(); make('castle2','burgw2',b,proxies,lambda T,n:.55<T[...,1].min()<1.6 or T[...,0].min()>.8,quick='quick' in sys.argv)
