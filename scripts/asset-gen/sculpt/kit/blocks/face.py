"""soft face for women, girls and boys: skull from smooth ellipsoids, eyes as deep ellipsoids with lids, lashes as real strips, fold of the upper lid.
Built in the measures of Nelia (eyes in row 252, crown 100, chin 360, half width 87); row/k/z move and scale it onto another sheet. Every feature has an open parameter, see Face.__init__."""
from .head import *
def _surf(f,x,y,z0,z1,n=26):
    """largest z at which the surface f=0 is met looking from the front at (x,y)"""
    x,y=np.asarray(x,float),np.asarray(y,float); z=np.linspace(z1,z0,60); hit=np.full(x.shape,z0,float); open_=np.ones(x.shape,bool)
    for q in z:
        d=f(x,y,np.full(x.shape,q)); m=open_&(d<0); hit[m]=q; open_&=~m
    a,b=hit,hit+(z1-z0)/59
    for _ in range(n): c=(a+b)/2; d=f(x,y,c); a=np.where(d<0,c,a); b=np.where(d<0,b,c)
    return a
class Face(Head):
    """width: whole head across · cheek: fullness of the cheeks (0..2) · jaw: width of the lower face · chin: size, chinlen: px longer/shorter · forehead: px higher
    eye: size · eyegap: px further apart · slant: px the outer corner lies higher · eyeopen: height of the opening · iris, lash (0 none, 1 Nelia, 1.6 strong), fold 0..1
    nose: size · nosew: width · noseup: px the tip turns up · bridge: px the bridge stands out · hump: px of a bump on it
    mouth: half width · lips: fullness · smile: px the corners rise · mouthrow: px lower
    brow: thickness · browup: px higher · browarch: px · browgap: px apart · ear: size · age: 0 young .. 1 old (folds, bags, sunken cheeks) · skin, blush, lipcol, iriscol, browcol, freckles
    row = sheet row of the eyes, k = head size against Nelia, z = shift to the front"""
    def __init__(s,row=252.,k=1.,z=0.,width=1.,cheek=1.,jaw=1.,chin=1.,chinlen=0.,forehead=0.,eye=1.,eyegap=0.,slant=0.,eyeopen=1.,iris=1.,lash=1.,fold=1.,nose=1.,nosew=1.,noseup=0.,bridge=0.,hump=0.,
                 mouth=36.,lips=1.,smile=7.,mouthrow=0.,brow=1.,browup=0.,browarch=0.,browgap=0.,ear=1.,age=0.,skin=(255,170,118),blush=.75,blushcol=(246,96,74),lipcol=(222,84,68),iriscol=(196,68,24),browcol=((116,58,32),(78,36,22),(150,86,52)),freckles=34):
        Head.__init__(s,dict(MAN,k=1.05)); s.kk,s.row,s.zz=k,row,z; s.__dict__.update(width=width,cheekf=cheek*(1-.45*age),jawf=jaw,chinf=chin,chinlen=chinlen,fore=forehead,ez=eye,eopen=eyeopen,lashf=lash,foldf=fold,nz=nose,nw=nosew,nup=noseup,brg=bridge,hump=hump,mw=mouth,lipf=lips,smile=smile,browf_=brow,age=age,skin=skin,blush=blush,blushcol=blushcol,lipcol=lipcol,iriscol=iriscol,browcol=browcol,freckles=freckles,irisk=iris)
        s.ec=np.array([39.+eyegap,252.,41.]); s.er3=np.array([34.5,35.,42.])*np.array([eye,eye,1.]); g=lambda P:[(39+eyegap+(a-39)*eye,252+(b-252)*eye*(eyeopen if b<252 else (1+eyeopen)/2)-slant*(a-46)/26) for a,b in P]
        up=[(24.6,255),(26,246),(31,239),(38,234.8),(46,233.8),(55,235.6),(64,240.2),(73.5,248.5)]; lo=[(70,255.5),(63,263),(54,268.6),(44,270.4),(34,269.4),(27.5,264.5)]
        s.up=spline(g(up),6); s.OPc=Mask(g(up+lo),n=8,res=.15,pad=60); s.fd=Mask(g([(20,250),(24,238),(32,229.5),(44,226.6),(56,228.4),(67,234.5),(77,245),(70,256),(44,262),(26,262)]),n=8,res=.15,pad=60)
        b=lambda P:[(a+browgap,y-browup-browarch*np.exp(-((a-56)/14)**2)) for a,y in P]; mid=[(23,204.5,5.),(34,203.4,5.3),(46,203.2,5.2),(57,205.2,4.6),(67,210,3.5),(75,216.6,1.9),(80,223,.3)]; m=np.array(mid); T=np.gradient(m[:,:2],axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N_=np.c_[-T[:,1],T[:,0]]; w=m[:,2:]*brow; s.BRc=Mask(b(np.r_[m[:,:2]+N_*w,(m[:,:2]-N_*w)[::-1]]),n=6,res=.2,pad=60)
        s.mr=319.+mouthrow; s.nc=np.array([0,282.-noseup*.6,106.5]); s.nr=np.array([17.5*nosew,14.4,18.5])*nose; s.chinc=np.array([0,340.+chinlen,79.])
        # what hats, hair and scarves ask for, in the measures of the figure
        ys=np.linspace(98-forehead,362+chinlen,90); W_=np.array([_surf(lambda a,y,x:s.skullc(x,y,a),[12.],[y],0,130)[0] for y in ys]); F_=_surf(s.skullc,np.zeros(90),ys,0,150); c=lambda v:(v-252)*k+row; s.Wf,s.Ff=curve(c(ys),W_*k),curve(c(ys),F_*k+z); s.crown=c(100-forehead); s.chin=c(360+chinlen); s.B=106*k-z; s.k=k
        s.ear=(101+(width-1)*87,277,-24); s.eark=(.84*ear,.86*ear); s.earang=33.; s.q=.2625
        L=s.up; Z=_surf(lambda a,y,q:ell(a,y,q,s.ec,s.er3)-2.2,L[:,0],L[:,1],20,110); Z=np.maximum(Z,_surf(s.rawc,L[:,0],L[:,1],20,110)-.2); n=len(L); t=np.linspace(0,1,n); r=(.5+2.35*np.sin(np.pi*np.clip(t*.62+.02,0,1))**1.4)*1.*lash; wing=np.array([[L[-1,0]+7.5*eye,L[-1,1]-6.2-slant*.1,Z[-1]-9,.5*max(lash,.01)]]); s.lc=np.r_[np.c_[L,Z+.3,r],wing]; W_=[(L[-1,0]+u*eye,L[-1,1]-v-slant*.1) for u,v in((2.4,2.4),(4.8,4.6),(7.2,7.2))]; wz=_surf(s.rawc,*np.array(W_).T,0,130); s.lc=np.r_[s.lc[:-1],[[*q,c+.7,r_*lash] for q,c,r_ in zip(W_,wz,(2.1,1.5,.4))]]
    # canonical measures <-> measures of the figure
    def C(s,x,y,z): return x/s.kk,(y-s.row)/s.kk+252,(z-s.zz)/s.kk
    def wrap(s,f): return lambda x,y,z:f(*s.C(x,y,z))*s.kk
    def PC(s,P): return np.stack(s.C(*P.T),1)
    # ---- shape
    def skullc(s,x,y,z):
        a=np.abs(x)/s.width; l=1+(s.jawf-1)*ss(262,322,y); up=208-s.fore*.5
        d=smin(ell(a,y,z,(0,up,0),(90,108+s.fore*.5,106)),ell(a/l,y,z,(0,274,28),(85,84+s.chinlen*.6,73)),45); d=smin(d,ell(a,y,z,s.chinc,np.array([21,17,20.])*s.chinf),32); e=s.chinlen; return smax(d,(y-(361+e-(80-z)*.32))*.95,30)
    def skull(s,x,y,z): return s.wrap(s.skullc)(x,y,z)
    def nosec(s,x,y,z):
        a=np.abs(x); k=s.nz; d=ell(x,y,z,s.nc,s.nr); d=smin(d,ell(a,y,z,(12.5*s.nw*k,287-s.nup*.3,100),(7.2*k,6.8*k,9.*k)),7); b=s.brg; d=smin(d,chain(x,y,z,[(0,228,87+b*.5,8),(0,248,89+b+s.hump,8),(0,268-s.nup*.3,97+b*.5,9.5*k)])[0],22); return smax(d,-ell(a,y,z,(8.2*s.nw*k,295-s.nup*.4,106),(3.6*k,2.8*k,6.)),4)
    def lineof(s,a): t=a/s.mw; return s.mr-s.smile*np.clip(t,0,1.15)**2.2
    def rawc(s,x,y,z):
        a=np.abs(x); d=s.skullc(x,y,z); c=s.cheekf; d=smin(d,ell(a,y,z,(47*s.width,291,54),(33+3*c,30+2*c,30+6*c)),24) if c>.05 else d
        d=smin(d,ell(x,y,z,(0,s.mr-3,79),(36,27,24.5)),26)                         # the front of the mouth
        d=smax(d,-ell(a,y,z,(s.ec[0]+7,249,122),(37*s.ez,25*s.ez,72)),14); d=smin(d,ell(a,y,z,s.ec,s.er3)-1.9,9)      # hollow, eyeball with lids
        d=smin(d,s.nosec(x,y,z),13); f=z>45; ln=s.lineof(a); w=1-ss(s.mw*.45,s.mw*.98,a); L=s.lipf
        d=d-(2.4*L*np.exp(-((y-ln+2.9*L**.5)/(3.1*L**.5))**2)*(1-.32*np.exp(-(a/4.5)**2))+3.3*L*np.exp(-((y-ln-4.6*L**.5)/(3.9*L**.5))**2)*(1-ss(s.mw*.3,s.mw*.82,a)))*w**.7*f
        d=d+1.7*np.exp(-((y-ln)/1.1)**2)*(1-ss(s.mw*.9,s.mw*1.04,a))*f+1.2*np.exp(-((a-s.mw-1.2)**2+(y-ln+.4)**2)/2.8**2)*f     # line and corners of the mouth
        if s.foldf: o=s.fd(a,y); d=d+1.4*s.foldf*np.exp(-(o/1.5)**2)*ss(248,238,y)*(z>30)
        if s.age: d=d+s.age*(2.6*np.exp(-((a-(22+.62*(y-288)))/2.6)**2)*ss(284,296,y)*ss(330,316,y)+1.5*np.exp(-((y-(273+.02*(a-44)**2*-1))/2.)**2)*ss(24,32,a)*ss(68,58,a)+1.1*(np.exp(-((y-172-.004*a*a)/1.8)**2)+np.exp(-((y-186-.004*a*a)/1.8)**2))*ss(58,40,a))*f
        return d
    def raw(s,x,y,z): return s.wrap(s.rawc)(x,y,z)
    def skinc(s,x,y,z):
        d=s.rawc(x,y,z); a=np.abs(x); near=(z>20)&(np.abs(y-252)<40)&(a<110); o=np.where(near,s.OPc(a,y),50.); return np.where(near,smax(d,-np.maximum(o,28-z),1.4),d)
    def skinf(s,x,y,z): return s.wrap(s.skinc)(x,y,z)
    def eyef(s,x,y,z): X,Y,Z=s.C(x,y,z); return ell(np.abs(X),Y,Z,s.ec,s.er3)*s.kk
    def lashf_(s,x,y,z): X,Y,Z=s.C(x,y,z); return chain(np.abs(X),Y,Z,s.lc)[0]*s.kk
    # ---- colours
    def skincol(s,c,P):
        x,y,z=s.PC(P).T; a=np.abs(x); S=A(s.skin); g=lambda cx,cy,rx,ry,p=1.:np.exp(-(((a-cx)/rx)**2+((y-cy)/ry)**2)**p); f=ss(20,50,z)
        c=T(S,len(P)); c=mix(c,np.minimum(S*[1,1.13,1.17],255),g(0,186,58,40)*f*.7); c=mix(c,np.minimum(S*[1,1.06,1.05],255),g(0,262,14,24)*f*.5); c=mix(c,S*[.95,.80,.74],ss(-10,-60,z)*.5); c=mix(c,S*[.99,.86,.80],ss(300,352,y)*f*.75)
        c=mix(c,A(s.blushcol),g(60,289,27,19,.9)*f*s.blush); c=mix(c,A(s.blushcol),g(0,s.nc[1]+3,17,10,1.2)*ss(88,104,z)*.42*s.blush/.75); c=mix(c,A(s.blushcol),g(0,s.chinc[1]+4,20,13)*f*.16*s.blush/.75)
        for r in(1,): c=mix(c,A((120,40,30)),np.exp(-((a-8.2*s.nw*s.nz)/3.4)**2-((y-295.4+s.nup*.4)/2.3)**2)*ss(90,100,z)*.75)
        o=s.OPc(a,y); fd=s.fd(a,y); up=ss(256,246,y); c=mix(c,S*[.95,.80,.74],(1-ss(-2,6,fd))*up*f*.7); c=mix(c,S*[.70,.42,.36],np.exp(-(fd/1.4)**2)*ss(247,238,y)*f*.5*s.foldf)     # lid and its fold
        c=mix(c,S*[.88,.62,.55],(1-ss(.3,2.2,o))*(1-up)*f*.6); ln=s.lineof(a); mw=s.mw; L=s.lipf**.5
        cor=1-ss(mw*.62,mw*.97,a); U=np.exp(-((y-ln+2.9*L)/(3.3*L))**4)*cor*(y<ln+.5); D=np.exp(-((y-ln-4.6*L)/(4.6*L))**4)*(1-ss(mw*.45,mw*.84,a))*(y>ln-.5); c=mix(c,A(s.lipcol)*.93,U*(z>45)*.92); c=mix(c,A(s.lipcol)*[1.05,1.18,1.2],D*(z>45)*.88)
        c=mix(c,A((140,44,34)),np.exp(-((y-ln)/.85)**2)*(1-ss(mw*.94,mw*1.03,a))*(z>45)*.95); c=mix(c,S*[.78,.5,.42],np.exp(-((a-mw-1.5)**2+(y-ln+.6)**2)/2.6**2)*(z>40)*.4)
        if s.freckles:
            R=np.random.RandomState(5)
            for i in range(s.freckles): fx,fy=34+44*R.rand(),276+20*R.rand(); q=R.choice([-1,1]); c=mix(c,A((206,96,62)),np.exp(-((x-q*fx)**2+(y-fy)**2)/(.95+.5*R.rand())**2)*(z>30)*(.25+.3*R.rand()))
        return c
    def eyecol(s,c,P):
        x,y,z=s.PC(P).T; a=np.abs(x); X,Y=s.ec[0]+5.*s.ez,253.5; ir=16.4*s.ez*s.irisk; r=np.hypot(a-X,y-Y); f=z>45; I=A(s.iriscol); c=T((255,247,238),len(P)); top=np.interp(a,s.up[:,0],s.up[:,1]); sh=1-ss(1,9*s.ez,y-top); c=mix(c,A((188,140,122)),sh*.6)
        t=np.clip((y-Y)/ir,-1,1); col=mix(T(I*[.46,.30,.36],len(P)),I,ss(-.55,.25,t)); col=mix(col,np.minimum(I*[1.22,1.75,1.9]+[8,14,8],255),ss(.15,.95,t)*.75); col=mix(col,I*[.34,.22,.28],ss(ir*.80,ir*.96,r)); c=mix(c,col,(1-ss(ir-.6,ir+.3,r))*f); c=mix(c,A((22,8,8)),(1-ss(ir*.60-.4,ir*.60+.5,r))*f); c=mix(c,A((40,14,12)),sh*(r<ir)*f*.45)
        q=x-np.sign(x)*X; h=np.hypot(q-ir*.30,y-Y+ir*.36); return mix(mix(c,A((255,255,255)),(1-ss(ir*.20,ir*.26,h))*f),A((255,190,130)),np.exp(-((np.hypot(q+ir*.2,y-Y-ir*.66))/(ir*.2))**2)*f*.45)
    def browf(s,x,y,z):
        X,Y,Z=s.C(x,y,z); a=np.abs(X); m=s.BRc(a,Y); return np.where(Z>12,smax(np.abs(s.rawc(X,Y,Z))-1.7-.5*ss(0,-4,m)+.5*(vnoise((a*.5+Y*.9)*.55,a*.05,5)-.5),m,2.2),50.)*s.kk
    def earf(s,x,y,z): return Head.earf(s,*s.C(x,y,z))*s.kk
    def earcol(s,c,P): return mix(Head.earcol(s,c,s.PC(P)),A(s.blushcol),.16)
    def parts(s,tri=3500,browtri=240):
        o=[Part('face',s.skinf,Mat(lambda P,u,v:T(s.skin,len(P)),None,(.50,.05),0,0,.35,(.80,.46,.36),.45),bind='head',tri=tri,dens=2.2,vox=.95*s.kk,color=s.skincol),
         Part('eyes',s.eyef,Mat(lambda P,u,v:T((255,250,244),len(P)),None,(.10,0),0,0,0,(.75,.62,.58),.2),bind='head',tri=460,dens=2.6,vox=.9*s.kk,color=s.eyecol),
         Part('ears',s.earf,Mat(lambda P,u,v:T(s.skin,len(P)),None,(.5,.06),0,0,.4,(.80,.46,.36),.45),bind='head',mirror=True,tri=600,dens=1.5,vox=.75*s.kk,color=s.earcol),
         Part('brows',s.browf,Mat(lambda P,u,v:tone(s.browcol,vnoise(u*.09,v*.02,5),vnoise(u*.2,v*.02,6),vnoise(u*.4,v*.02,7),1.,.3),lambda P,u,v:.5*(vnoise(u*.2,v*.02,25)-.5),(.62,.08),0,.2,.3),lambda x,y,z:((y*.9+np.abs(x)*.5)*4,np.abs(x)*4),'head',mirror=True,tri=browtri,dens=1.9,vox=.7*s.kk)]
        if s.lashf: o.append(Part('lashes',s.lashf_,Mat(lambda P,u,v:T((44,20,16),len(P)),None,(.55,.05),0,0,0),bind='head',mirror=True,tri=260,dens=1.2,vox=.5*s.kk,loose=True))
        return o
    def neckpart(s,body,r=(36,39),z=-8.,low=480,tri=500):
        """neck and the skin in the neckline of the body (Torso/Skirted)"""
        top=s.crown+.68*(s.chin-s.crown); S=A(s.skin); f=lambda x,y,q:smax(smax(smin(ell2(x,q-z-.10*(y-s.chin),*r,2.1),smax(body.s(x,y,q)+5,body.neck[2]-24-y if body.neck else s.chin+40-y,8),18),top-y,8),y-low,8)
        return Part('neck',f,Mat(lambda P,u,v:T(S,len(P)),None,(.5,.05),0,0,.35,(.80,.46,.36),.45),bind='neck',tri=tri,dens=.9,vox=1.5,color=lambda c,P:mix(T(S*[.95,.78,.72],len(P)),S,.25+.75*ss(s.chin,s.chin+50*s.kk,P[:,1])))
