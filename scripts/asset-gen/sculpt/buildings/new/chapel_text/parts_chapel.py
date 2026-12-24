"""the old village chapel: stands alone in level 1 and lives on, smaller, at the side of the church and of the cathedral"""
from blib.church import *
def belfry(b,x,z,y0,H,w,apex,flag=False,bell=.17,post=.12,over=.10,vis=.24):
    """open wooden belfry with its bell; y0 = foot of the posts (inside the roof), H = height of the top plate"""
    for sx in (-1,1):
        for sz in (-1,1): b.beam((x+sx*w*1.06,y0,z+sz*w*1.06),(x+sx*w,H,z+sz*w),post,post,up=(1,0,0),mat='beam',ch=.02,mid=False,group='beam')
    for sd in (-1,1):
        b.beam((x-w-.09,H,z+sd*w),(x+w+.09,H,z+sd*w),post*1.0,post*.95,mat='beam',ch=.018,capch=.012,mid=False,group='beam'); b.beam((x+sd*w,H+.01,z-w-.09),(x+sd*w,H+.01,z+w+.09),post*.9,post*.85,mat='beam',ch=.018,capch=.012,mid=False,group='beam')
        l=H-w*2.9; b.beam((x-w-.03,l-.10,z+sd*w*1.03),(x+w+.03,l-.10,z+sd*w*1.03),post*.8,post*.8,mat='board',ch=.012,mid=False,group='beam'); b.beam((x+sd*w*1.03,l-.12,z-w-.03),(x+sd*w*1.03,l-.12,z+w+.03),post*.8,post*.8,mat='board',ch=.012,mid=False,group='beam')
        for e in (-1,1): b.beam((x+e*w,H-.24,z+sd*w),(x+e*(w-.17),H-.03,z+sd*w),.06,.06,up=(0,0,1),mat='beam',ch=0.,mid=False,group='brace')
    b.bell((x,H-bell*1.35,z),bell); h=apex-H; r=w+over; b.spire((x,H+.05,z),4,[(0,r),(h*.22,r*.70),(h-.05,.03)],vis=vis,tw=.36,cap='gold' if not flag else True)
def chapel(b,hw,z0,z1,E,R,G=-.1,wins=2,bel=None,flag=False,door=(.5,1.0),full=True,rows=3,over=.15,ocu=.15,sag=.09,bk={},wv=(.50,.56,.30),st=.24):
    """front gable faces +z. bel = (z, half width, height of the plate, apex)"""
    W=b.walls(-hw,hw,z0,z1,G,E,'plaster',gab=dict(S=R-.06,N=R-.06)); L=z1-z0; h=(.42-G)/rows; hd=door[0]/2+.12
    for n,w in W.items():
        if n=='N' and not full: continue
        l=2*hw if n in 'SN' else L
        for r in range(rows): b.blocks(w,.16,l-.16,G+h*r,G+h*(r+1),size=.38,proud=.055-.012*r,mat='field',skip=[(hw-hd,hw+hd)] if n=='S' else ())
    for x,sx in ((-hw,-1),(hw,1)):
        for z,sz in ((z1,1),(z0,-1)):
            if sz<0 and not full: continue
            q=dict(mat='field',proud=.05,big=min(.33,hw-door[0]/2+.02),small=min(.19,hw-door[0]/2))
            if not full: b.quoins(x,z,sx,sz,G,E-.02,h=.19,ph=int(sx*sz>0),**q); continue
            b.quoins(x,z,sx,sz,G,.42,h=.173,ph=int(sx*sz>0),**q); b.quoins(x,z,sx,sz,.42+.19*(sx*sz>0),E-.02,h=.19,every=2,ph=0,**{**q,'small':q['big']*.9})
    w=W['S']; b.door(w,hw,0,door[0],door[1]); b.frame_(w,hw,0,door[0],door[1],fr=.13,proud=.075,j=3,m=2,mat='field',cc=.018); b.slab(w,[[hw-.36,G],[hw+.36,G],[hw+.36,.05],[hw-.36,.05]],0,st,'field',capch=.02,group='stone',puff=.1)
    if ocu: b.rosewin(w,hw,door[1]+(R-door[1])*.40,ocu,spokes=False,ring=9,t=.10,proud=.06)
    for n in 'EW':
        w=W[n]
        for i in range(wins): b.lancet(w,L*(i+.5)/wins+(.0 if wins>1 else 0),*[wv[0],wv[2],wv[1]],'stained' if (i+(n=='W'))%2 else 'stainedr',proud=.05,m=2,j=1)
    if full:
        b.rosewin(W['N'],hw,1.30,.17,spokes=False,ring=9,t=.10,proud=.06)
        for u,v,a in ((.36,.62,.30),(.62,.62,.22),(.50,.82,.28),(1.05,.46,.3),(.30,1.32,.26)): b.scatter(W['N'],[(u,v,a)],'field')
        for u,v,a in ((.36,1.02,.26),(1.12,.46,.24),(.98,1.36,.26)): b.scatter(W['S'],[(u,v,a)],'field')
    # roof
    i0=len(b.parts); p0=len(b.px.parts); za,zb=z0-(.16 if full else 0),z1+.18; ch=[]
    b.gable_roof(0,hw,za,zb,E,R,over=over,wild=2.1,yaw=.05); co=N(H_(hw,R-E,0))
    for z,o in ((zb,1),(za,-1)):
        if o<0 and not full: continue
        for sd in (-1,1): 
            t=H_(0,R+.02,z-o*.03); f=H_(sd*(hw+over*1.02),E-(R-E)/hw*over*1.02,z-o*.03); a=N(f-t); up=N(Y-a*(a@Y)); b.beam(t+up*.02,f+up*.02,.075,.15,up=H_(0,0,o)*0+up,mat='beam',ch=.016,capch=.012,mid=False,group='barge')
    def f(V): t=np.clip((V[...,2]-za)/(zb-za),-.05,1.05); k=np.clip((V[...,1]-E)/(R-E),-.3,1.1); o=V.copy(); o[...,1]+=-sag*np.sin(np.clip(t,0,1)*np.pi)**1.2*(.3+.7*k)+.03*np.abs(2*t-1)**3+.05*np.clip(1-k*2.4,0,1.5)**2; return o
    b.settle(f,b.parts[i0:]); b.settle(f,b.px.parts[p0:])
    if bel: z,w_,H,ap=bel; i1=len(b.parts); belfry(b,0,z,R-(R-E)/hw*w_-.10,H,w_,ap,flag,bell=w_*.74,**bk); return W,i1
    return W,None
def turn_x(b,i0,p0,x,z):
    """turns finished parts so that their front looks along +x"""
    f=lambda V:np.stack([V[...,2]+x,V[...,1],-V[...,0]+z],-1); n=lambda v:np.array([v[2],v[1],-v[0]])
    for P in (b.parts[i0:],b.px.parts[p0:]):
        b.settle(f,P)
        for p in P:
            for d in (0,1): p.tri[d]=[tuple((v[0],n(v[1]),v[2],v[3]) for v in t[:3])+(t[3],) for t in p.tri[d]]
