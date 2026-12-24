import sys,json,numpy as np
from blib.farmkit import *
G=-.10
def cottage(b,cx,cz,hw=1.05,hd=.86,yr=1.62,ye=.40,dx=.22,K=5,chim=True,tuft=.23):
    """the first cottage: hardly any wall, a straw cap down to the knees, lifted like an eyebrow over the round door"""
    x0,x1,z0,z1=cx-hw+.27,cx+hw-.27,cz-hd+.25,cz+hd-.27; W=b.house(x0,x1,z0,z1,.74,base=.26,rows=1,open=dict(S=[(cx+dx-x0-.38,cx+dx-x0+.38)]),plate=False,post=.16,quoin=.30)
    w=W['S']; u=cx+dx-x0; w2=Wall(w.O+w.N*.13*U,w.U); b.slab(w2,X([[u-.50,-.05],[u+.50,-.05],[u+.46,1.16],[u-.46,1.16]]),-.17*U,0,'cream',group='wall',dens=.8); b.door_(w2,u,h=1.0)
    E=b.mop((cx,cz),hw,hd,yr,ye,hw*.50,K=K,tuft=tuft,brows=[(dx,hd,.74,.86)],eyes=[(hw,0,2,.42,.24)],horn=.09,sway=.05); b.eye(E[0],.34,.22)
    a,c=b.ridge_; b.whisk(a+[-.03,-.02,0],(-.55,1,.0),.36,.085); b.whisk(c+[.03,-.02,0],(.55,1,.0),.36,.085)
    if chim: b.chimney(X(cx-.30,yr-.42,cz-.30),.36*U,.66*U,4); 
def suns(b,*P):
    for x,z,h in P: b.sunflower((x,z),h)
def cottage_far(p,cx,cz,hw=1.05,hd=.86,yr=1.62,ye=.40,dx=.22,**k): p.mop((cx,cz),hw,hd,yr,ye,hw*.50,K=k.get('K',5),brows=[(dx,hd,.74,.86)],eyes=[(hw,0,2,.42,.24)],horn=.09,sway=.05,far=20)
def spots(name,S,shift): json.dump([dict(x=round(x+shift[0],3),z=round(z+shift[1],3),y=0,yaw=round(yaw,3),clip=c,what=w) for x,z,yaw,c,w in S],open(f'final/{name}.spots.json','w'),indent=1)
KEEP=lambda q:q.group not in ('core','nail','thatch','inner','strap','tool')
def run(b,name,p,SP,scale=1.):
    """centre the model on its plot (as the game does), write spots and all levels"""
    V=np.concatenate([q.arr(1)[0].reshape(-1,3) for q in b.parts if len(q.arr(1)[0])])/U; lo,hi=V.min(0)*scale,V.max(0)*scale; sh=(-(lo[0]+hi[0])/2,-(lo[2]+hi[2])/2); print('shift',np.round(sh,3),'size',(hi-lo).round(2)); spots(name,[(x*scale,z*scale,*r) for x,z,*r in SP],sh); finish(b,name,G,p.parts,KEEP,'quick' in sys.argv,sh,'sketch' in sys.argv,scale)
