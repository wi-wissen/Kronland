"""both levels of the bank as part lists (tiles); level 2 contains the strongroom of level 1"""
import sys,numpy as np; sys.path.insert(0,'.')
from blib.vault import *
G=-.10; Q_=np.sqrt(.5)
BAT=.075                                                                        # how far the walls lean in at the top, share of the width per 1.4 tiles
def batter(b,i0,c):
    c=T(c[0],0,c[1])
    def f(V): k=1-BAT*np.clip(V[...,1]/KU/1.4,0,1.); o=V.copy(); o[...,0]=c[0]+(V[...,0]-c[0])*k; o[...,2]=c[2]+(V[...,2]-c[2])*k; return o
    b.settle(f,b.parts[i0:])
def strongroom(b,c,lift=0.,h=.80,studs=(-.09,.09)):
    """the old cube; 'lift' = height of the floor in front of it. Returns walls and the height of its flat top"""
    i0=len(b.parts); ys=[G,.14+lift]+[.14+lift+.235*i for i in range(1,6)]; v=.70+lift; ddx=h
    W=b.cube(c,h,ys,bands=(.42+lift,1.02+lift),studs=studs,open=dict(S=dict(rounds=[(ddx,v,.52)]),E=dict(holes=[(.42,1.18,.40+lift,1.0+lift)]),N=dict(holes=[(.40,.64,.72+lift,1.0+lift),(.96,1.20,.72+lift,1.0+lift)]),W=dict(holes=[(.68,.92,.72+lift,1.0+lift)])))
    b.vault_door(W['S'],ddx,v); 
    for u in (.52,1.08): b.barred(W['N'],u,.86+lift)
    b.barred(W['W'],.80,.86+lift); batter(b,i0,c); return W,ys[-1]
def L1(seed=4):
    b=VB(seed); c=(-.36,-.36); h=.80; W,y=strongroom(b,c,.0); x,z=c
    b.ring(c,.80,.85,y,y+.16,.26,(4,4),mat='cap')
    for sx in (-1,1):
        for sz in (-1,1): b.piercap(x+sx*.665,z+sz*.665,y+.02,.235,.34)
    b.ring(c,.62,.55,y+.10,y+.25,.22,(3,3),1,mat='paving'); b.bx(x-.56,x+.56,y+.0,y+.15,z-.56,z+.56,'paving',ch=0.,group='core')
    r=.50; b.round_course(T(c),(r+.02)*KU,(r+.0)*KU,(y+.245)*KU,(y+.40)*KU,n=11,t=.12*KU,mat='cap'); t=b.gdome((x,y+.46,z),r-.01,.50,n=20,ribs=10,rr=.030,rows=3); b.finial((x,t,z)); b.banner((x,t+.18,z),.52); b.top=t+.70
    p=b.counter(W['E'],.80); b.scales(p(-.10,.245),np.pi/2)
    for q,d,k in ((.16,.27,.16),(.27,.23,.10),(.21,.15,.07),(-.32,.28,.09)): b.pile(p(q,d),k)
    # two round steps before the door
    X,Z=x,z+h
    for r_,y0,y1,n in ((.74,G,.075,7),(.50,.06,.155,5)):
        nd=[((X,Z+.02),(np.sin(a),np.cos(a))) for a in np.linspace(-np.pi/2,np.pi/2,n+1)]; b.band([(q,(d[0],d[1]*.62)) for q,d in nd],.0,r_,y0,y1,'step',group='step')
    # counting place on the grass
    tc=A(1.0,0,.93); yw=.70; s=b.ctable(tc,yw)
    for a,d,k in ((-.20,.05,.13),(-.09,.07,.20),(-.14,-.06,.08),(.02,-.02,.06)): b.pile(s(a,d),k)
    b.heap_(s(.17,.0),.10,.075,k=8)
    b.chest((.36,0,.94),.30)
    e=lambda x,z,yaw,clip,what:dict(x=x,z=z,y=0.,yaw=yaw,clip=clip,what=what)
    b.spots=[e(tc[0]-np.sin(yw)*.38,tc[2]-np.cos(yw)*.38,yw,'hammer','counts and stamps coins at the counting table'),e(x+h+.36+.24,z-.0,-np.pi/2,'idle','weighs money at the counter window')]
    return b
def L2(seed=6):
    b=VB(seed); c=(-.50,-.50); h=.80; F=.24; W,y=strongroom(b,c,F-.10,studs=(0,)); x,z=c; C=(x+h,z+h); xl=x-h-.02; zb=z-h-.02
    arc=lambda n:[(C,(np.sin(a),np.cos(a))) for a in np.linspace(0,np.pi/2,n+1)]; xa=xl+.75; left=lambda n:[((xa,C[1]),(-.70*np.cos(a),np.sin(a))) for a in np.linspace(0,np.pi/2,4)[:-1]]+[((q,C[1]),(0,1.)) for q in np.linspace(xa,C[0],n+1)[:-1]]; back=lambda n:[((C[0],q),(1.,0)) for q in np.linspace(C[1],zb,n+1)[1:]]
    b.band(left(2)+arc(4)+back(4),.0,.86,G,F,'paving',cc=.012,group='step'); b.band(left(2)+arc(5)+back(3),.70,1.045,G,F/2,'step',cc=.012,group='step')
    # colonnade: from the corner of the strongroom round to the back
    H=1.20; yt=F+H; r=.66; nd=[((C[0]+.03,C[1]),(0,1.)),((C[0],C[1]-.04),(1.,0)),((C[0],C[1]-.74),(1.,0)),((C[0],zb+.17),(1.,0))]
    for q,d in nd: b.column((q[0]+d[0]*r,F,q[1]+d[1]*r),H)
    e0=[((C[0]-.12,C[1]),(0,1.))]; rn=e0+arc(4)+back(3); b.band(rn,.52,.79,yt,yt+.17,'cap',group='entab'); b.band(e0+arc(4)+back(3),.40,.85,yt+.17,yt+.27,'paving',cc=.010,group='entab'); b.band(e0+arc(2)+back(2),.0,.41,yt+.17,yt+.268,'paving',cc=.010,group='entab')
    b.band(rn,.71,.85,yt+.27,yt+.36,'cap',group='entab')
    yy=yt+.27
    for q,d in [((C[0]-.01,C[1]),(0,1.)),(C,(Q_,Q_)),((C[0],C[1]-.36),(1.,0)),((C[0],zb+.10),(1.,0))]:
        p=(q[0]+d[0]*.76,q[1]+d[1]*.76); t=np.arctan2(d[0],d[1]); R=np.array([[np.cos(t),0,-np.sin(t)],Y,[np.sin(t),0,np.cos(t)]]); b.box(T(p[0],yy+.10,p[1]),T(.24,.24,.24),'cap',R=R,ch=.012,puff=.12,group='entab'); b.turned((p[0],yy+.21,p[1]),[(0,.045),(.03,.058),(.085,.090),(.14,.064),(.165,.004)],8,'goldrib',group='finial')
    # upper storey
    b.ring(c,.80,.84,y,y+.14,.30,(4,4),mat='cap'); y+=.14; h2=.70; ys=[y,y+.22,y+.44,y+.66,y+.86]; m=y+.44; L=2*h2
    hol=[(u-.16,u+.16,m-.24,m+.24) for u in (.45,.95)]; W2=b.cube(c,h2,ys,pier=.30,proud=.05,open={k:dict(holes=hol) for k in 'SENW'},bands=(y+.60,),studs=(0,),base=False)
    for w in W2.values():
        for u in (.45,.95): b.barred(w,u,m,.24,.48,2,.07,True)
    y=ys[-1]; b.ring(c,.80,.86,y,y+.16,.30,(4,4),mat='cap'); b.bx(x-.56,x+.56,y+.0,y+.15,z-.56,z+.56,'paving',ch=0.,group='core')
    for sx in (-1,1):
        for sz in (-1,1): b.piercap(x+sx*.69,z+sz*.69,y+.04,.185,.32)
    r=.78; b.round_course(T(c),(r+.03)*KU,(r+.01)*KU,(y+.155)*KU,(y+.30)*KU,n=14,t=.20*KU,mat='cap'); t=b.gdome((x,y+.36,z),r,.72,n=24,ribs=12,rr=.040,rows=4)
    t=b.lantern((x,t-.02,z)); b.finial((x,t,z)); b.banner((x,t+.18,z),.50); b.top=t+.68
    # old counter under the porch, counting tables between the columns
    p=b.counter(W['E'],.80,v0=.44+F-.10,canopy=False,out=.17); b.pile(p(-.2,.09),.16); b.pile(p(.2,.09),.10)
    b.spots=[]; e=lambda x,z,yaw,clip,what:b.spots.append(dict(x=x,z=z,y=F,yaw=yaw,clip=clip,what=what))
    a=.74; d=A(np.sin(a),0,np.cos(a)); O=A(C[0],F,C[1]); tc=O+d*.80; q=b.ctable(tc,a,.60,.30)
    for u,v,k in ((-.21,.05,.12),(-.10,.06,.20),(-.17,-.07,.07),(.02,.04,.10)): b.pile(q(u,v),k)
    b.heap_(q(.17,.0),.10,.075,k=7); e(*(O+d*.42)[[0,2]],a,'hammer','counts and stamps coins at the counting table in the open corner of the porch')
    tc=A(C[0]+.40,F,C[1]-.39); q=b.ctable(tc,np.pi/2,.40,.28); b.scales(q(.02,.0),np.pi/2,.38,.15); e(tc[0]+.36,tc[2],-np.pi/2,'idle','weighs money at the scales between the columns')
    b.chest((xl+.45,F,C[1]+.56),.10); e(x+.12,C[1]+.40,np.pi,'carry','brings a chest to the strongroom door')
    return b
if __name__=='__main__':
    import json,collections
    for n,f in (('s1',L1),('s2',L2)):
        b=f(); S=BK.soup(b.parts,0); ok=np.zeros(len(S['P']),bool); P=S['P']/KU; print(n,'tris raw',len(P),'top',round(b.top,2),'box',P.reshape(-1,3).min(0).round(2),P.reshape(-1,3).max(0).round(2)); print(dict(collections.Counter(b.parts[i].group for i in S['I'])))
        v=np.concatenate([P.reshape(-1,3).astype('<f4').ravel(),S['N'].reshape(-1,3).astype('<f4').ravel(),S['U'].reshape(-1,2).astype('<f4').ravel()]); open(f'out/{n}.bin','wb').write(v.tobytes()); json.dump(dict(n=len(P)*3,material='x',node='x'),open(f'out/{n}.json','w'))
