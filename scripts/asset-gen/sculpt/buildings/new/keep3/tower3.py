"""tower level 3 (cannon tower): battered square stone shaft with iron bands and gun ports, corbelled gun deck with four bronze cannons under a tiled roof.
Half unit = about one tile; the muzzles touch the edge of the 2x2 plot"""
import sys,numpy as np
from blib.keep import *
P0,P1,Q0,Q1,SH,CT,DK=.07,.37,.455,.415,1.62,1.79,1.87          # plinth, shaft, corbels, deck
A0,A1=.396,.356; HD=.482; EV=2.47; RF=.245                      # shaft half width below and above, deck, eaves, posts
def build(seed=5):
    b=KB(seed)
    # foot slab and battered plinth with the door
    b.course(.508,.508,0,P0,.13,3); b.box((0,P0/2-.004,0),(.90,P0-.01,.90),'mortar',ch=0.,group='core')
    dr,ds=.088,P0+.150; sq=lambda a:[(-a,a),(a,a),(a,-a),(-a,-a)]; i0=len(b.parts)
    W=b.stone_poly(sq(Q0),P0,P1,2,open={0:dict(holes=[(Q0-dr-.045,Q0+dr+.045,P0,ds)],rounds=[(Q0,ds,dr+.045)])},size=(.20,.32),quoin=.17,foot=.004); b.box((0,(P0+P1)/2,0),(2*Q0-.012,P1-P0,2*Q0-.012),'mortar',ch=0.,group='core',dens=.3)
    lean=lambda y0,y1,a,c:(lambda V:np.stack([V[...,0]*(1+(c/a-1)*np.clip((V[...,1]-y0)/(y1-y0),0,1)),V[...,1],V[...,2]*(1+(c/a-1)*np.clip((V[...,1]-y0)/(y1-y0),0,1))],-1))
    b.arch(W[0],Q0,ds,dr,P0+.004,t=.045,n=7,jambs=2,proud=.022); b.door(W[0],Q0,P0,2*dr,ds+dr-P0,planks=5,rec=.006); b.settle(lean(P0,P1,Q0,Q1),b.parts[i0:])
    b.course(Q1+.006,Q1+.006,P1-.004,.050,.10,3); b.box((0,P0+.012,.500),(.250,.030,.080),'stone',ch=0.,capch=(0.,.009),jit=.004,group='foot')
    # shaft: gun ports half way up, slits above and below
    i0=len(b.parts); gy,gr=1.075,.072; sy=(.665,1.44); L=2*A0; hs=[.157]*8
    op={i:dict(rounds=[(A0,gy,gr+.040)],holes=[(A0-gr-.040,A0+gr+.040,gy-.085,gy)]) for i in range(4)}
    W=b.stone_poly(sq(A0),P1+.03,SH,8,open=op,size=(.17,.30),quoin=.145,foot=0.,hs=hs); b.box((0,(P1+SH)/2,0),(2*A0-.012,SH-P1,2*A0-.012),'mortar',ch=0.,group='core',dens=.3)
    for w in W:
        with b.share('port'):
            b.arch(w,A0,gy,gr,gy-.085,t=.044,n=5,jambs=1,proud=.024); q=np.linspace(0,np.pi,7); b.slab(w,np.r_[[[A0-gr,gy-.085],[A0+gr,gy-.085]],np.stack([A0+gr*np.cos(q),gy+gr*np.sin(q)],1)],-.02,-.001,'slit',group='slit'); b.box(w.at(A0,gy-.103,.018),(.25,.036,.07),'stone',R=np.array([w.U,w.V,w.N]),ch=.008,puff=.12,group='slit'); b.cannon(w.at(A0,gy-.020,-.115),w.N,.235,.044,'gun',carriage=False)
        with b.share('slit'): b.slit(w,A0,sy[0],.040,.150); b.slit(w,A0,sy[1],.040,.130)
    b.settle(lean(P1,SH,A0,A1),b.parts[i0:]); at=lambda y:A0+(A1-A0)*(y-P1)/(SH-P1)
    for y in (.50,1.285): b.bands(at(y),at(y),y,.055,.018,4)
    # corbels, deck, parapet with a gun gap in the middle of every side
    b.box((0,(SH+DK)/2-.01,0),(2*A1-.01,DK-SH,2*A1-.01),'mortar',ch=0.,group='core',dens=.3)
    for k,(o,u) in enumerate(FOUR):
        w=Wall(o*A1-u*A1,u)
        with b.share('corb'):
            for x in (-.245,0,.245): b.corbel(w,A1+x,CT,.090,HD-A1-.012,CT-SH+.03)
        c=(o+u)*(A1+.045)
        with b.share('corbc'): b.box(c+Y*(CT-.045),(.125,.085,.125),'stone',R=np.array([u,Y,o]),ch=.012,puff=.14,group='corbel'); b.box((o+u)*(A1+.018)+Y*(CT-.125),(.085,.085,.085),'stone',R=np.array([u,Y,o]),ch=.012,puff=.14,group='corbel')
    b.course(HD,HD,CT,DK-CT,.12,3); pl=2*(HD-.09)
    for i in range(7): b.beam((-pl/2,DK-.012,-pl/2+pl*(i+.5)/7),(pl/2,DK-.012,-pl/2+pl*(i+.5)/7),pl/7-.004,.03,mat='grey',ch=0.,mid=False,group='floor',dens=.8)
    T,h=.075,.115
    for k,(o,u) in enumerate(FOUR):
        w=Wall(o*(HD-.012)-u*(HD-.012),u); l=2*(HD-.012)
        with b.share('para',k%2): 
            if k%2: b.parapet(w,T,l-T,DK,h,T,[(l/2-.170,.150),(l/2+.170,.150)],mh=.125)
            else: b.parapet(w,0,l,DK,h,T,[(.070,.140),(l/2-.170,.150),(l/2+.170,.150),(l-.070,.140)],mh=.125)
    # four bronze guns, muzzles over the parapet
    ax=DK+.165
    for o,u in FOUR:
        with b.share('gun'): b.cannon(o*.075+Y*ax,o,.460,.056,'bronze',foot=.152)
    b.balls((.315,DK,.315),.036); b.balls((-.315,DK,-.315),.036)
    for x,z in ((-.315,.315),(.315,-.315)): b.barrel((x,DK,z),.052,.125,fine=False)
    # open roof on four posts
    tp=EV-.05
    for sx in (-1,1):
        for sz in (-1,1):
            p=H_(sx*(RF-.03),0,sz*(RF-.03)); b.box(p+Y*(DK+.022),(.092,.048,.092),'stone',ch=.010,puff=.14,group='foot'); b.beam(p+Y*(DK+.04),p+Y*tp,.058,.058,up=(1,0,0),mat='beam',mid=False,group='tframe')
            for d in (H_(-sx,0,0),H_(0,0,-sz)): b.beam(p+Y*(tp-.150)+d*.015,p+Y*(tp-.012)+d*.135,.034,.034,up=np.cross(d,Y),mat='beam',ch=0.,mid=False,group='tframe')
    for i,(o,u) in enumerate(FOUR): l=RF+.035; b.beam(o*(RF-.03)-u*l+Y*(tp+.004+.003*(i%2)),o*(RF-.03)+u*l+Y*(tp+.004+.003*(i%2)),.066,.066,mat='board',capch=.008,mid=False,group='tframe')
    b.tower_roof(H_(0,EV,0),RF,.44,over=.075,rows=4,tw=.150,th=.024,wild=1.6,finial=0,hip=.052); top=EV+.44
    b.beam((0,top-.055,0),(0,top+.030,0),.095,.095,up=(0,0,1),mat='iron',ch=.012,capch=.012,mid=False,taper=.72,group='strap')
    b.flag((0,top+.01,0),3.235-.030-top,(.80,0,-.60),size=(.300,.195),r=.0155)
    return rooted(b,.054)
def proxies():
    """stone of the far level as plain shapes"""
    p=KB(3); i=.008; f=lambda y0,y1,a,c:p.add(loft(p.m['stone'],(0,y0,0),frame(Y),[(0,rect(2*a,2*a)),(y1-y0,rect(2*c,2*c))],0.,cap=(False,True)))
    f(0,P0,.508,.508); f(P0,P1+.045,Q0+i,Q1+i+.004); f(P1+.045,SH,A0+i,A1+i); f(SH,CT,A1+i,HD-.012)
    for q in p.parts: q.dens=2.4
    return rooted(p,.054)
if __name__=='__main__':
    from blib import far
    b=build(); p=proxies()
    far.export(b,0.,'tower3','turm3',p.parts,lambda q:q.group not in ('stone','door','arch','core','slit','corbel','nail','iband','foot','carr','ball'),quick='quick' in sys.argv,tiles=(2,1.0))
