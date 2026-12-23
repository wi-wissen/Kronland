"""brickworks level 2: a long ring kiln has grown out of the old beehive; raw bricks dry on its warm deck and the spiral of stair bricks now climbs a very tall chimney"""
import sys; from blib.brick import *
C=(-.78,-.03); MOUTH=.36; ROWS=[-.10,.10,.25,.40,.55,.70,.85,1.0,1.14,1.27,1.39,1.50]
def prof(y): return .81*float(np.interp(y,[-.1,.1,.45,.75,1.0,1.2,1.35,1.5],[.735,.735,.73,.69,.60,.49,.375,.25]))
H=1.0; Q=.325; Z1,Z0=-.26,-1.33; X0,X1=-.52,1.33                               # ring kiln, corners cut by Q
PLAN=[(X0,Z1),(X1-Q,Z1),(X1,Z1-Q),(X1,Z0+Q),(X1-Q,Z0),(X0,Z0)]
S=(.20,-.83); YS=1.30; TOP=5.12                                                  # chimney
R=lambda y:.305-.135*(y-YS)/(TOP-YS)
CX=lambda y:(S[0]-.05*np.clip((y-YS)/4,0,1)**1.6,S[1])                           # it leans a hair
def inset_(d): c=np.array([.46,-.825]); o=[]; P=np.array(PLAN); e=N(np.roll(P,-1,0)-P); n=np.stack([-e[:,1],e[:,0]],1); n=n*np.sign(((P+np.roll(P,-1,0))/2-c)[:,:1]*n[:,:1]+((P+np.roll(P,-1,0))/2-c)[:,1:]*n[:,1:]); m=np.roll(n,1,0); return P-(n+m)/(1+(n*m).sum(1,keepdims=True))*d
def build():
    b=KB(23); b.hive(C,prof,ROWS,12,MOUTH,(3,-.75,.40),(.20,.18,1.84),hoops=(.52,)); ringkiln(b); chimney(b); yard(b); return b
def ringkiln(b):
    b.poly(inset_(.15),-.1,H,'joint'); W=[Wall((p[0],0,p[1]),(q[0]-p[0],0,q[1]-p[1])) for p,q in zip(PLAN,PLAN[1:]+PLAN[:1])]; L=[np.hypot(q[0]-p[0],q[1]-p[1]) for p,q in zip(PLAN,PLAN[1:]+PLAN[:1])]
    r=.152; t=.066; sp=.42; f=lambda u,k:(u,sp,r,k); A={0:[f(.49,'fire'),f(.925,'half'),f(1.345,'fire')],1:[f(L[1]/2,'fire')],2:[f(L[2]/2,'load')],3:[],4:[f(.72,'shut')],5:[]}
    for i,w in enumerate(W):
        if i==5: b.bricks(w,0,L[i],-.05,7,bl=.37,arches=[]); b.panel(Wall(w.O-w.N*.02,w.U),0,L[i],-.05,H,mat='joint',group='core',dens=.5); continue
        a=A[i]; b.panel(Wall(w.O-w.N*.02,w.U),0,L[i],-.05,H,arches=[(u,s_,r_+.03) for u,s_,r_,_ in a],mat='joint',group='core',dens=.5)
        b.bricks(w,.0,L[i],-.05,7,bl=.29 if i==0 else .37 if i>2 else .23,arches=[(u,s_,r_+t+.005) for u,s_,r_,_ in a],r0=i)
        for u,s_,r_,k in a:
            b.arch_(w,u,s_,r_,-.05,t=t,n=7 if k=='fire' else 5,jambs=3 if i<3 else 2,deep=.13,proud=.028,fill=dict(fire='hearth',half='glow',load='night',shut='burntpave')[k],back=-.04 if k=='shut' else None)
            if k=='fire': b.fire(w,u,r_,.13,d=-.055,h=.33,n=2)
            if k=='half':                                                      # being walled up, the glow shows above
                for j in range(3):
                    for x in ((-.5,.5) if j%2 else (0,)) : b.slab(w,[[u+(x-.5)*r_+.0 if j%2 else u-r_,-.03+j*.135],[u+(x+.5)*r_ if j%2 else u+r_,-.03+j*.135],[u+(x+.5)*r_ if j%2 else u+r_,.09+j*.135],[u+(x-.5)*r_ if j%2 else u-r_,.09+j*.135]],-.11,-.02+b.r(.008),b.pick(),capch=.014,puff=.14,group='brick',dens0=.6)
                b.lights+=[(w.at(u,.52,.12),.42,(255,120,28))]
            if k=='load':
                for j in range(3):
                    for x in (-.5,.5): b.slab(w,[[u+(x-.46)*r_,-.03+j*.14],[u+(x+.46)*r_,-.03+j*.14],[u+(x+.46)*r_,.095+j*.14],[u+(x-.46)*r_,.095+j*.14]],-.12,-.05+b.r(.02),'pale',capch=.014,puff=.14,group='loose')
    # cornice: a course of headers, then the kerb of the deck
    OU,IN=inset_(-.055),inset_(.15)
    for i,w in enumerate(W):
        n=max(2,round(L[i]/.20)); d=L[i]/n
        o0,o1,i0,i1=OU[i],OU[(i+1)%6],IN[i],IN[(i+1)%6]; m=lambda a,c,t:a+(c-a)*t; e=.009/L[i]
        for j in range(n): x,z=j/n+e,(j+1)/n-e; b.blk([m(o0,o1,x),m(o0,o1,z),m(i0,i1,z),m(i0,i1,x)],[m(o0,o1,x),m(o0,o1,z),m(i0,i1,z),m(i0,i1,x)],H-.005,H+.112+b.r(.005),'fresh',cc=.014,capch=(0.,.014),group='kerb')
    q=inset_(.10); b.poly(q,H-.05,H+.06,'pave',group='deck',dens=1.)
    # raw bricks drying on the warm deck
    y=H+.06
    for i in range(3):
        for j in range(5):
            if (i,j) in ((1,3),): continue
            b.one((.80+.20*i+b.r(.008),y,-1.12+.0+j*.17),b.r(.06),'pale',L=.17,W=.14,H=.13) if 0 else None
    for i,z in enumerate((-1.13,-.94,-.75,-.56)):
        for j,x in enumerate((.73,1.03)):
            if (i,j)==(1,1): continue
            b.one((x+b.r(.012),y,z),b.r(.06),'pale',L=.27)
    b.one((.88,y+.13,-1.03),.25,'pale',L=.27)
    # feed holes with iron lids along the front edge
    for x,o in ((-.02,0),(.42,1),(.80,0)):
        c=H_(x,y,-.42) 
        if o: b.lathe(c,Y,[(0,.095),(.03,.090),(.03,.062)],8,'iron2',group='lid'); b.disc(c+Y*.022,.066,'glow',9,group='lidglow'); b.lathe(c+H_(.13,.0,.02),N([.25,1.,.0]),[(0,.080),(.025,.072),(.034,.004)],7,'iron2',group='lid'); b.lights.append((c+Y*.05,.25,(255,130,30)))
        else: b.lathe(c,Y,[(0,.095),(.03,.090),(.05,.024),(.09,.020),(.091,.003)],7,'iron2',group='lid')
    b.flag((1.20,H+.04,-1.02+.0),.95,(.62,0,-.78),size=(.40,.25),r=.021) if 0 else b.flag((.62,H+.04,-.38),.98,(.62,0,-.78),size=(.40,.25),r=.021)
def chimney(b):
    for k,(y0,y1,h,n) in enumerate(((H+.0,H+.16,.36,(3,3)),(H+.16,H+.30,.345,(2,2)))): b.course(S,(h,h),S,(h,h),y0,y1,t=.14,n=n,turn_=k,mat='fresh' if k else 'brick',gap=.008,jit=.006)
    b.poly([(S[0]+x*.30,S[1]+z*.30) for x,z in ((-1,-1),(1,-1),(1,1),(-1,1))],H,H+.29,'joint')
    n=20; h=(TOP-YS)/n; sq=1.0
    for i in range(n):
        y0,y1=YS+i*h,YS+(i+1)*h; flare=lambda y:.055*np.clip(1-(y-YS)/.35,0,1); m='sooty' if i>=n-2 else 'burnt' if i in (6,13) else None
        b.ring(CX(y0),R(y0)+flare(y0)+.004,R(y1)+flare(y1)-.004,y0,y1,7 if i<8 else 6,t=.10,ph=.5*(i%2)+i*.11,mat=m,c1=CX(y1),jit=.007)
        if i<n-1: b.step(CX((y0+y1)/2),-.35+i*.52,R((y0+y1)/2)+flare(y0),(y0+y1)/2,w=.15,h=.115,L=.115,ch=0.)
    for i in (3,): pass
    ys=np.linspace(YS,TOP,7); 
    for a,c in zip(ys[:-1],ys[1:]): b.lathe((CX(a)[0],0,CX(a)[1]),Y,[(a,R(a)-.022),(c,R(c)-.022)],12,'joint',group='core',dens=.4)
    r=R(TOP); c=CX(TOP); ph=0
    for y0,y1,o in ((TOP,TOP+.11,.05),(TOP+.11,TOP+.25,.10),(TOP+.25,TOP+.38,.045)): b.ring(c,r+o,r+o+(.01 if o<.1 else 0),y0,y1,7,t=.13,ph=ph,mat='sooty' if o!=.10 else 'burnt',jit=.005); ph+=.5
    b.lathe((c[0],TOP+.22,c[1]),Y,[(0,r),(.01,.004)],12,'night',group='core',dens=.4)
    for y in (2.12,3.45): b.hoop(CX(y),R(y)+.010,y,.05,16)
def yard(b):
    b.table((.47,0,1.12),L=.58,W=.36); b.mould((.42,.34,1.09),-.05); b.one((.675,.34,1.12),1.5,'pale'); b.lump((.23,.385,1.19),.07,'loam')
    b.stack((1.09,0,.98),2,2,4,top=6); b.stack((-1.08,0,1.07),2,2,3,top=6)
def proxies():
    p=KB(3); ys=[-.1,.1,.45,.75,1.0,1.2,1.35,1.5]; p.lathe((C[0],0,C[1]),Y,[(y,prof(y)+.012) for y in ys]+[(1.5,.21),(1.55,.20),(1.56,.25),(1.84,.25),(1.84,.15)],12,'brick',group='px')
    d=H_(np.sin(MOUTH),0,np.cos(MOUTH)); u=H_(np.cos(MOUTH),0,-np.sin(MOUTH)); o=H_(C[0],0,C[1])+d*(prof(.2)+.21); x=np.linspace(0,np.pi,7); r=.285; w=Wall(o,u); p.slab(w,np.r_[[[-r,-.1],[r,-.1]],np.stack([r*np.cos(x),.36+r*np.sin(x)],1)],-.30,0,'brick',group='px')
    p.poly(inset_(-.02),-.1,H,'brick',group='px',dens=5.); p.poly(inset_(-.055),H-.005,H+.115,'brick',group='px')
    p.box((S[0],H+.18,S[1]),(.73,.24,.73),'brick',ch=0.,group='px'); ys=[YS,YS+.35,2.6,3.9,TOP]
    p.pipe([(CX(y)[0],y,CX(y)[1]) for y in (YS,TOP)],.3,10,'brick',group='px') if 0 else None
    for a,c in zip(ys[:-1],ys[1:]): p.lathe((CX((a+c)/2)[0],0,S[1]),Y,[(a,R(a)+.008+(.05 if a==YS else 0)),(c,R(c)+.008)],9,'brick',group='px')
    r=R(TOP); p.lathe((CX(TOP)[0],0,S[1]),Y,[(TOP,r+.05),(TOP+.11,r+.10),(TOP+.25,r+.10),(TOP+.38,r+.05),(TOP+.38,r-.05)],9,'brick',group='px')
    p.box((1.09,.30,.98),(.56,.52,.56),'brick',ch=0.,group='px'); p.box((-1.08,.23,1.07),(.56,.39,.56),'brick',ch=0.,group='px'); return p.parts
if __name__=='__main__':
    b=build(); L=('brickworks2',[(.11,.13,np.pi+.4,'hammer','tends the fire in the first arch of the ring kiln'),(.42,.74,0.,'hammer','fills the brick mould on the table'),(1.09,.36,0.,'carry','lifts finished bricks off the big stack')]);
    export(b,'brickworks2',proxies(),('ring','core','arch','back','embers','lump','clod','tool','hoop','skid','mould','brick','kerb','blk','lid','lidglow'),'quick' in sys.argv); spots(*L)
