"""farm level 2: the cottage has got a tall farmhouse at its back, and a post mill turns beside it"""
from common import *
C=(-.92,.37); H=(-.72,-.50); MC=(.85,-.64); YAW=.42
CK=dict(hw=.84,hd=.78,yr=1.50,dx=.20,K=4,chim=False)
def hall(b):
    cx,cz=H; hw,hd=1.05,.80; x0,x1,z0,z1=cx-hw+.22,cx+hw-.22,cz-hd+.2,cz+hd-.2; W=b.house(x0,x1,z0,z1,1.36,base=.36,rows=2,open=dict(S=[(1.15,1.69)]))
    b.door_(W['S'],1.38,h=1.0); 
    e=W['E']; b.win(e,.60,.78); b.stud(e,.28,.40,1.4,.11,.10); b.stud(e,.92,.40,1.4,.11,1.10); b.win(W['N'],.6,.78); b.win(W['N'],1.3,.78)
    E=b.mop((cx,cz),hw,hd,2.72,1.16,hw*.52,K=6,tuft=.30,brows=[(.38,hd,.62,.22)],eyes=[(.34,hd,2,.42,.28),(hw,0,2,.40,.26)],horn=.12,sway=.08)
    for q in E: b.eye(q,.36,.26)
    a,c=b.ridge_; b.whisk(a+[-.03,-.02,0],(-.55,1,0),.40,.095); b.whisk(c+[.03,-.02,0],(.55,1,0),.40,.095); b.chimney(X(cx-.42,2.02,cz-.24),.36*U,.86*U,5)
def postmill(b,c=MC,yaw=YAW):
    P0=np.array([c[0],0,c[1]]); f=np.array([np.sin(yaw),0,np.cos(yaw)]); r=np.array([np.cos(yaw),0,-np.sin(yaw)]); P=lambda x,y,z:P0+r*x+Y*y+f*z; R=np.array([r,Y,f])
    for k in range(4):                                                              # trestle: feet, cross trees, raking struts
        a=np.pi/4+k*np.pi/2; e=(np.cos(a),np.sin(a)); b.block(P(e[0]*.60,.05,e[1]*.60),(.30,.30,.30),R=R); b.bar(P(e[0]*.56,.24,e[1]*.56),P(e[0]*.08,1.06,e[1]*.08),.15)
    for s in (1,-1): b.bar(P(-.50,.25,-.50*s),P(.50,.25,.50*s),.17,.15)
    b.bar(P(0,.15,0),P(0,1.25,0),.24); 
    w,d,y0,y1=.80,.92,1.10,2.20
    for x in (-w/2+.06,w/2-.06): b.bar(P(x,y0,-d/2-.06),P(x,y0,d/2+.06),.15,.17)
    b.box(X(P(0,(y0+y1)/2,0)),X(w-.05,y1-y0,d-.05),'dark',R=R,ch=0.,group='core')
    for O,U_,L in ((P(-w/2,0,d/2),r,w),(P(w/2,0,d/2),-f,d),(P(w/2,0,-d/2),-r,w),(P(-w/2,0,-d/2),f,d)):
        q=Wall(X(O),U_); b.plank_wall(q,0,L*U,(y0+.02)*U,y1*U,4 if L==w else 5,back=False,t=.05*U); b.strip(q,X(0,1.42),X(L,1.42),.09*U,.035*U,.07*U,'beam',mid=False,group='frame'); 
        for u in (.02,L-.02): b.strip(q,X(u,y0-.03),X(u,y1),.12*U,.045*U,.12*U,'beam',mid=False,group='frame')
        if L==d: b.win(q,L/2,1.80,.24,.26,False)
    b.mop((c[0],c[1]),.56,.66,2.86,2.08,.0,K=3,tuft=.25,th=.075,eave=.12,sway=0,horn=0,yaw=yaw,n=3.2,bulge=.25) if 0 else mcap(b,c,yaw)
    hub=P(0,2.12,d/2+.20); b.bar(P(0,2.12,.2),hub+f*.02,.13); b.wheel_(hub,yaw,1.04,.40,np.pi/4+.14)
    b.bar(P(-.13,1.14,-d/2),P(-.17,.0,-d/2-.34),.07); b.bar(P(.13,1.14,-d/2),P(.17,.0,-d/2-.34),.07)
    for k in range(4): t=(k+.6)/4.6; b.bar(P(-.18,1.14*(1-t),-d/2-.34*t),P(.18,1.14*(1-t),-d/2-.34*t),.05,.06)
    b.whisk(P(0,2.90,0),(0,1,0),.30,.09); b.flag_(P(0,2.86,-.24),1.08)
def mcap(b,c,yaw,far=False): b.mop(c,.66,.56,2.92,2.10,.34,K=3,tuft=.25,th=.075,eave=.12,sway=.02,horn=.03,yaw=yaw+np.pi/2,n=3.,bulge=.30,far=far,lip=.14)
def haystack(b,x,z,r=.40,h=.98,far=False):
    b.mop((x,z),r,r,h,.06,0,K=4,tuft=.21,th=.07,eave=.07,n=2.,sway=0,horn=0,bulge=1.0,cap=False,far=far,lip=.10,mat='hay2')
    if not far: b.bar((x,h-.2,z),(x+.02,h+.22,z),.07,mat='board'); b.lathe(X(x,h-.06,z),Y,[(0,.11*U),(.05*U,.12*U),(.09*U,.05*U)],8,'rope',group='whisk')
def yard(b):
    b.bed(.62,1.74,.42,.80,1,'x',('cab',),step=.29); b.bed(.62,1.74,1.02,1.34,1,'x',('pump',),step=.30) if 0 else None
    b.hen((.34,.30),.9,'henb'); b.hen((-.02,1.22),2.7,'hen',peck=True)
def build(seed=4):
    b=HB(seed); cottage(b,*C,**CK); hall(b); postmill(b)
    b.bed(.46,1.64,.42,1.29,3,'x',('carrot','cab','pump'),step=.27); haystack(b,.10,1.02,.34,.92); b.hen((.40,.06),.9,'henb'); b.hen((-.30,1.28),2.6,'hen',peck=True)
    suns(b,(1.74,.60,.92),(1.74,.94,.78)); return b
SP=[(1.12,.12,0,'hammer','vegetable bed'),(.10,.42,0,'hammer','haystack')]
if __name__=='__main__':
    b=build(); p=HB(3); cottage_far(p,*C,**CK); p.mop(H,1.05,.80,2.72,1.16,.57,K=6,brows=[(.38,.80,.62,.22)],eyes=[(.34,.80,2,.42,.28),(1.05,0,2,.40,.26)],horn=.12,sway=.08,far=20); mcap(p,MC,YAW,12); haystack(p,.10,1.02,.34,.92,12); run(b,'farm2',p,SP,.93)
