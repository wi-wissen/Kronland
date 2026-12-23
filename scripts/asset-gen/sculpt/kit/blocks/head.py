"""head: skull, face, eyes, ears, brows, neck, short hair, beard, moustache, locks of hair, braid. All measures in figure units, read off the sheet."""
from .mats import *
from engine.figure import Part
q4=lambda L:[tuple(v/4+(50 if i==1 else 0) for i,v in enumerate(p)) for p in L]
r4=lambda v:v/4+50
MAN=dict(k=1.,                                                       # k: size of the smoothing (1 = head of the smith)
 W=([112.5,125,170,200,225,250,267.5,275,300,325,340],[71.25,75,80,80.5,80,76.5,71,67,61.25,50,37.5]),                       # rows -> half width
 F=([112.5,125,137.5,150,170,197.5,225,250,276.25,290,315,340],[87.5,93.75,100.5,106.5,110,96.25,94.5,99,108.5,108,106.25,92.5]),   # rows -> depth to the front
 B=96.25,n=2.0,chin=332.5,crown=125,jaw=(265,.8,25),                 # back depth, squareness, lowest row, highest row, jaw line (row at z=-25, slope)
 eye=(28.75,199.25,53.5),er=30.,open=q4([(92,612),(93,577),(111,551),(143,540),(178,545),(209,567),(231,604),(214,628),(178,646),(140,648),(108,636)]),
 iris=(35.5,199,12.2,7.8),iriscol=(176,92,58),gaze=0.,lid=(38,18,16),lash=0.,socket=((37.5,200,113),(32.5,18,29.5),20),lidfat=2.5,lidk=50.,opencut=.55,
 nose=[((0,232,115.5),(28,23.75,25))],bridge=[(0,167.5,98,11.5),(0,190,96.5,11.5),(0,210,102,14.5)],wing=((23.5,236.5,104),(12.5,12.25,15.5)),nostril=((16.5,250.5,108),(7,5,8.5)),bblend=(18.5,7,216,232),
 mouth=(273,-7.5,45,1.25),lip=((0,280.5,6),(28.75,6),3.25),lipcol=(200,88,64),lipk=.55,liptop=None,smile=0.,
 cheek=((56,234),(21,19),.72,(234,100,70)),cheekbone=None,chinball=None,nosered=(.9,(238,92,60)),freckles=0,stubble=0,brows=q4([(46,428),(52,416),(90,412),(160,407),(205,414),(247,443),(277,490),(287,524),(280,533),(262,521),(225,502),(180,494),(120,495),(64,496),(47,486)]),browt=(6.75,1.75),skin=SKIN,mouthline=(110,42,34),
 ear=(98,233.25,-32),eark=(1.,1.),earang=29.,neck=((75,61.5),-12,None))
# young woman (Nelia): round forehead, big eyes, small nose, narrow chin
WOMAN=dict(MAN,k=1.05,
 W=([100,112,130,160,200,250,285,319,335,352,362],[44,60,74,84,88.5,88,84,73,61,41,28]),F=([100,115,135,170,209,250,290,322,345,362],[52,72,86,95,103,98,99,103,97,82]),B=92.,n=2.2,chin=361.,crown=101.,jaw=(309,.66,24),
 eye=(44,252,41.),er=39.,open=[(72,246.5),(66,240),(57,235),(47,233),(36,235.5),(28.5,242),(24.5,252),(24,262),(28.5,268.5),(42,270.5),(55,268.5),(64,262),(69.5,254)],
 iris=(43,252,16.6,11.4),iriscol=(186,70,30),lid=(38,16,14),lash=1.1,socket=((46,247,128),(40,22,34),20),lidfat=.8,lidk=95.,opencut=.0,
 nose=[((0,280,106),(15,13.5,16.5))],bridge=[(0,232,84,7),(0,250,87,7),(0,268,95,9)],wing=((11,285,100),(7.5,6.5,9)),nostril=((7.5,293.5,105),(3.2,2.2,4.5)),bblend=(17,8,262,280),
 mouth=(320,-6,33,.9),lip=((0,325.5,5),(20,5),3.4),lipcol=(212,80,68),lipk=.85,liptop=((0,314.5,3.8),18,2.4),smile=1.5,
 cheek=((57,284),(27,18),.5,(244,104,78)),cheekbone=((46,292,54),(32,30,30),26),chinball=((0,345,80),(22,15,18),16),nosered=(.6,(240,104,72)),freckles=34,mouthline=(150,56,44),
 brows=[(21,196),(46,196),(63,201),(76,211),(82,223),(68,215),(46,210),(22,210)],browt=(5.,2.5),ear=(103,277,-26),eark=(.86,.9),earang=33.,neck=((36,38),-6,None))
class Head:
    def __init__(s,base=MAN,**k):
        s.__dict__.update(base); s.__dict__.update(k); s.q=.25*s.k; s.Wf,s.Ff=curve(*s.W),curve(*s.F); s.OP=Mask(s.open,n=12,res=.15,pad=60); s.BR=Mask(s.brows,n=8,res=.25,pad=70) if s.brows else None
    def skull(s,x,y,z):
        q=s.q; d=ell2(x,z,s.Wf(y),np.where(z>0,s.Ff(y),s.B),s.n); d=smax(d,(s.crown-y)*.8,40*q); d=smax(d,(y-s.chin)*.8,120*q); r,m,z0=s.jaw; return smax(d,(y-(r+(z+z0)*m))*.75,80*q)
    def nosef(s,x,y,z):
        a=np.abs(x); q=s.q; d=None
        for c,r in s.nose: e=ell(x,y,z,c,r); d=e if d is None else smin(d,e,40*q)
        b,_=chain(x,y,z,s.bridge); d=smin(d,b,70*q); d=smin(d,ell(a,y,z,*s.wing),26*q); return smax(d,-ell(a,y,z,*s.nostril),24*q) if s.nostril else d
    def raw(s,x,y,z):
        a=np.abs(x); q=s.q; e=s.eye; d=s.skull(x,y,z)
        if s.cheekbone: d=smin(d,ell(a,y,z,*s.cheekbone[:2]),s.cheekbone[2])
        if s.chinball: d=smin(d,ell(x,y,z,*s.chinball[:2]),s.chinball[2])
        c,r,k=s.socket; d=smax(d,-ell(a,y,z,c,r),k); d=smin(d,np.sqrt((a-e[0])**2+((y-e[1])*1.02)**2+(z-e[2])**2)-s.er-s.lidfat,s.lidk*q)
        b0,b1,r0,r1=s.bblend; d=smin(d,s.nosef(x,y,z),b0-(b0-b1)*ss(r0,r1,y)); (_,ly,lh),(lw,lz),lk=s.lip; d=d-lk*np.exp(-((y-ly)/lh)**2-(a/lw)**2)*(z>37)
        if s.liptop: (_,ly,lh),lw,lk=s.liptop; d=d-lk*np.exp(-((y-ly)/lh)**2-(a/lw)**2)*(z>37)*(1-.45*np.exp(-(a/(lw*.16))**2))
        g=np.sqrt((y-s.lipline(a))**2+(z-s.Ff(y)*np.sqrt(np.clip(1-(a/s.Wf(y))**2,0,1)))**2)-s.mouth[3]; return np.where(a<s.mouth[2]*1.03,smax(d,-g,14*q),d)
    def lipline(s,a): r,b,w,_=s.mouth; return r+b*(a/w)**2-s.smile*ss(.6,1.,a/w)
    def skinf(s,x,y,z):
        d=s.raw(x,y,z); a=np.abs(x); e=s.eye; q=s.q; r=s.er; near=(z>e[2]*.6)&(np.abs(y-e[1])<r)&(a<e[0]+r*1.55)&(a>e[0]-r*.75); o=np.where(near,s.OP(a,y),50.); t=np.sqrt((a-e[0])**2+(y-e[1])**2+(z-e[2])**2)-r+6*q; o=o-s.opencut*np.clip(t-18*q,0,15); return np.where(near,smax(d,-np.maximum(o-4*q,-(z-e[2]*.84)),8*q),d)
    def eyef(s,x,y,z): e=s.eye; return np.sqrt((np.abs(x)-e[0])**2+(y-e[1])**2+(z-e[2])**2)-s.er
    def skincol(s,c,P):
        x,y,z=P.T; a=np.abs(x); q=s.q; e=s.eye; r=s.er; S=A(s.skin); fr=s.Ff(np.full(1,e[1]))[0]
        c=T(S,len(P)); top=s.crown; c=mix(c,np.minimum(S*[1,1.146,1.187],255),(1-ss(top+20*s.k,e[1]-19*s.k,y))*ss(fr*.55,fr*1.05,z)*.6); (cx,cy),(rx,ry),k,cc=s.cheek; ch=np.exp(-(((a-cx)/rx)**2+((y-cy)/ry)**2)**.9)*(z>0); c=mix(c,A(cc),ch*k)
        (nc,nr)=s.nose[0]; nk,ncol=s.nosered; n=np.exp(-((a/(nr[0]*1.34))**2+((y-nc[1]-4*s.k)/(nr[1]*.93))**2)**1.3)*ss(nc[2]-33*s.k,nc[2]-5*s.k,z); c=mix(c,A(ncol),n*nk)
        if s.nostril: h=s.nostril[0]; c=mix(c,A((120,40,30)),np.exp(-((a-h[0])/(s.nostril[1][0]*.93))**2-((y-h[1]+.5)/(s.nostril[1][1]*.7))**2)*ss(h[2]-13*s.k,h[2]-5*s.k,z)*.7)
        c=mix(c,S*[.886,.772,.748],np.exp(-(((a-e[0]-8.75*s.k)/(r*.96))**2+((y-e[1]+9*s.k)/(r*.625))**2)**2)*(z>37)*.45)
        o=s.OP(a,y); f=z>e[2]*.8; up=ss(5*q,-12*q,y-(e[1]+(a-e[0]-8*s.k)*.05)); rr=np.sqrt((a-e[0])**2+(y-e[1])**2+(z-e[2])**2)-r; w=1+s.lash; c=mix(c,A(s.lid),(1-ss(9*q*w,14*q*w,o))*f*up*(1-ss((16+14*s.lash)*q*w,(26+18*s.lash)*q*w,rr)))
        if s.lash:                                                              # winged line at the outer corner
            ox=max(p[0] for p in s.open); oy=[p[1] for p in s.open if p[0]==ox][0]; t=np.clip((a-ox+4*s.k)/(9*s.k),0,1); c=mix(c,A(s.lid),(np.abs(y-(oy-1.5*s.k-t*5*s.k))<(1-t)*2.6*s.k*s.lash)*(a>ox-4*s.k)*(a<ox+5*s.k)*(z>0))
        c=mix(c,S*[.84,.655,.70],(1-ss(4*q,14*q,o))*f*(1-up)*.7*(1-s.lash/1.1*ss(8*q,20*q,rr))); ml=s.lipline(a); mw=s.mouth[2]
        lw=s.lip[1][0]*1.1; body=np.exp(-((y-ml-s.lip[0][2]*.45)/(s.lip[0][2]*.65))**2)*(1-ss(lw*.8,lw*1.3,a)); 
        if s.liptop: body=np.maximum(body,np.exp(-((y-ml+s.liptop[0][2]*.45)/(s.liptop[0][2]*.65))**2)*(1-ss(lw*.8,lw*1.3,a)))
        c=mix(c,A(s.lipcol),body*(z>50*s.k)*s.lipk); c=mix(c,A(s.mouthline),np.exp(-((y-ml)/(5.5*q))**2)*(1-ss(mw*.83,mw*1.03,a))*(z>50*s.k)*.9)
        if s.freckles:
            R=np.random.RandomState(5)
            for i in range(s.freckles): fx,fy=cx*(.45+.75*R.rand()),cy-ry*.55+ry*1.05*R.rand(); sg=R.choice([-1,1]); c=mix(c,A((214,112,74)),np.exp(-((x-sg*fx)**2+(y-fy)**2)/(.75*s.k)**2)*(z>30)*(.45+.35*R.rand()))
        if s.stubble: c=mix(c,A((190,140,112)),ss(ml-24*s.k,ml+2,y+.1*z)*ss(-20,0,z)*(.45+.3*(vnoise(x*.9+z*.5,y*.9,3)-.5))*s.stubble)
        return mix(c,S*[.91,.76,.72],ss(s.chin-30*s.k,s.chin,y)*.3)
    def eyecol(s,c,P):
        x,y,z=P.T; ix,iy,ir,pu=s.iris; X=np.where(x<0,-ix+s.gaze,ix+s.gaze); r=np.hypot(x-X,y-iy); f=z>s.eye[2]*1.15; k=ir/12.2; top=min(p[1] for p in s.open); c=T((255,250,244),len(P)); c=mix(c,A((205,160,145)),(1-ss(top+2*k,top+9*k,y))*.35); I=A(s.iriscol)
        col=mix(T(I,len(P)),I*[.64,.54,.55],ss(-5*k,-11*k,y-iy)*.7); col=mix(col,np.minimum(I*1.35+12,255),np.exp(-((r-ir*.72)/(ir*.16))**2)*ss(0,6*k,y-iy)*.5); col=mix(col,I*[.52,.41,.45],ss(9.7*k,11.5*k,r)); c=mix(c,col,1-ss(ir-.7*k,ir+.1,r) if 0 else (1-ss(ir-.7*k,ir+.1,r))*f)
        c=mix(c,A((18,10,10)),(1-ss(pu-.4*k,pu+.4*k,r))*f); return mix(c,A((255,255,255)),(1-ss(3.2*k,4*k,np.hypot(x-X-3.5*k,y-iy+3.6*k)))*f)
    # ---- ear
    EO=Mask([(-10,-152),(40,-145),(82,-110),(100,-50),(98,10),(92,60),(100,110),(88,140),(55,146),(15,128),(-30,90),(-75,35),(-108,-30),(-112,-85),(-80,-130)],n=10,pad=80,res=.5,blur=2)
    EB=Mask([(-5,-104),(45,-94),(66,-55),(60,-12),(48,18),(58,45),(50,70),(22,66),(-12,38),(-48,0),(-72,-45),(-58,-88)],n=10,pad=80,res=.5,blur=5)
    EC=Mask([(20,-40),(50,-28),(50,10),(45,45),(20,45),(-8,18),(-22,-12),(-8,-34)],n=10,pad=80,res=.5,blur=9)
    def earloc(s,x,y,z): c=s.ear; kh,kw=s.eark; A_=np.radians(s.earang); X,Y,Z=(np.abs(x)-c[0])*4/1.06/kw,(y-c[1])*4/1.04/kh,(z-c[2])*4/1.12/kw; return Z*np.cos(A_)-X*np.sin(A_),Y,Z*np.sin(A_)+X*np.cos(A_)
    def earf(s,x,y,z):
        b,v,n=s.earloc(x,y,z); o,e,c=s.EO(b,v),s.EB(b,v),s.EC(b,v); top=26+5*np.exp(-((o+20)/14)**2)-26*(1-ss(-24,8,e))-17*(1-ss(-26,8,c)); top=top+20*np.exp(-(((b-62)/20)**2+((v-12)/26)**2)); top=top+17*np.exp(-((np.hypot((b-18),(v+22)*.8)-50)/10)**2)*ss(30,-5,b)*ss(60,25,v); return smax(smax(n-top,-46-n,40),o,42)*.85/4*min(s.eark)
    def earcol(s,c,P): b,v,n=s.earloc(*P.T); S=A(s.skin); c=T(S*[.94,.784,.764],len(P)); f=ss(-20,-5,n); c=mix(c,S*[.878,.632,.618],(1-ss(-20,8,s.EB(b,v)))*f*.8); return mix(c,S*[.69,.41,.407],(1-ss(-22,6,s.EC(b,v)))*f*.7)
    # ---- brows and neck
    def browf(s,x,y,z):
        a=np.abs(x); m=s.BR(a,y); st=vnoise((a*.8+y*.35)*.28,y*.04,5); x1=s.BR.o[0]+70; t0,t1=s.browt; k=s.k
        d=smax(np.abs(s.raw(x,y,z))-(t0-t1*ss(37*k,71*k,a)),m,20*s.q)+4*s.q*(st-.5)+1.5*s.q*(vnoise((a*.8+y*.35)*.8,y*.04,6)-.5); return np.where(z>12,d,50.)
    def neckf(s,torso,low=1.):
        (rx,rz),z0,_=s.neck; q=s.q; c=s.chin
        def f(x,y,z):
            d=ell2(x,z-z0,rx,rz,2.1); t=torso.s(x,y,z)-3.5; t=smax(t,-(z-10),5); t=smax(t,np.abs(x)-torso.neck[0]-28 if torso.neck else np.abs(x)-100,2.5); t=smax(t,torso.top-y,2.5); d=smin(d,t,17.5); return smax(smax(d,c-90*s.k-y,15),y-(torso.neck[2] if torso.neck else 400)-11*low,2.5)
        return f
    def parts(s,torso=None,brow=None,tri=3500,necktri=420,neckvox=2.):
        """skin, eyes, ears, brows (and neck when a Torso is given)"""
        sk=skinmat(s.skin,k=1.).but(cav=.5); o=[Part('face',s.skinf,sk.but(rough=(.50,.08)),bind='head',tri=tri,dens=2.2,vox=.9*max(s.k,.75) if s.k!=1 else .95,color=s.skincol),
         Part('eyes',s.eyef,Mat(lambda P,u,v:T((255,250,244),len(P)),None,(.10,0),0,0,0,(.75,.62,.58),.25),bind='head',tri=420,dens=2.6,vox=.8,color=s.eyecol),
         Part('ears',s.earf,skinmat(s.skin,k=0).but(rough=(.5,.06)),bind='head',mirror=True,tri=600,dens=1.5,vox=.75,color=s.earcol)]
        if s.BR: o.append(Part('brows',s.browf,hairmat(brow or HAIR,uv='brow',dim=.86),lambda x,y,z:((np.abs(x)*.8+y*.35)*4,y*4),'head',mirror=True,tri=300,dens=1.9,vox=.8))
        if torso is not None: S=A(s.skin); o.append(Part('neck',s.neckf(torso),skinmat(s.skin,k=1.),bind='neck',tri=necktri,dens=.8,vox=neckvox,color=lambda c,P:mix(T(S*[.93,.79,.74],len(P)),S,.35+.65*ss(s.chin-5,s.chin+40,P[:,1]))))
        return o
# ================================================= hair
HAIR=((72,58,53),(30,24,23),(118,105,99))                                        # middle, dark, light
BLOND=((222,142,54),(138,68,20),(255,204,112)); RED=((168,72,30),(92,34,16),(226,126,58)); GREY=((168,160,152),(104,96,92),(224,218,210)); BROWN=((104,64,38),(52,30,20),(160,108,66)); WHITE=((222,216,208),(160,150,144),(250,246,240))
def tone(c3,b,f,x,dim=1.,hi=.24,lo=.4):
    m,d,l=map(A,c3); c=T(m,len(b)); c=mix(c,d,(1-ss(.15,.45,b))*lo); c=mix(c,l,ss(.5,.95,f)*hi); return mix(c,d,ss(.55,.95,x)*.18)*dim
def hairmat(c3=HAIR,uv='flow',dim=1.,k=1.,hi=.24,gloss=.5):
    """u across the strands, v along them, both in quarter px"""
    def col(P,u,v): return tone(c3,vnoise(u*.07,v*.01,5),vnoise(u*.16,v*.01,6),vnoise(u*.35,v*.01,7),dim,hi)
    return Mat(col,lambda P,u,v:k*(4*(vnoise(u*.16,v*.012,25)-.5)+2.5*(vnoise(u*.36,v*.014,26)-.5))/4,(gloss,.1),0,.4,.5)
class Beard:
    """full beard + moustache of the smith. W,F: rows -> half width, depth; cheek = upper edge as (arc along the skull, row); mouth = opening; mus = chain of the moustache (|x|,row,z,r)"""
    def __init__(s,head,W=([200,240,262.5,287.5,300,312.5,325,337.5,346.25,350],[83.75,86,87.5,87.5,84.5,77,63,44,23.75,7.5]),F=([200,262.5,283.75,290,300,320,335,346.25,350],[100,106.25,110.25,113,116.5,119,115.5,106.25,97.5]),
        cheek=None,mouth=q4([(0,884),(100,878),(160,866),(187,866),(188,905),(180,955),(158,985),(118,1003),(95,985),(68,968),(55,938),(0,936),(-55,938),(-68,968),(-95,985),(-118,1003),(-158,985),(-180,955),(-188,905),(-187,866),(-160,866),(-100,878)]),
        mus=q4([(16,840,430,43),(70,834,426,53),(126,823,396,56),(176,818,344,46),(214,842,292,37),(236,885,240,32),(243,930,190,28)]),creases=((-.09,302.5,347.5),(.085,312.5,337.5)),color=HAIR,k=1.,tip=349,jawline=((296.25,-7.5),(250,185))):
        s.h=head; s.k=k; s.W,s.F=curve(*W),curve(*F); s.R0=82.5*head.k; s.tip=tip; s.j=jawline; th=lambda a:np.radians(a)*s.R0; e=head.eye[1]-199.25
        s.C=Mask(cheek or [(-15,125+e),(-15,258.75+e),(th(8),253.75+e),(th(20),245.5+e),(th(30),246.5+e),(th(40),255.5+e),(th(46),268+e),(th(50),273+e),(th(56),265.5+e),(th(64),253+e),(th(72),241.25+e),(th(76),225+e),(th(77),210+e),(th(76),190+e),(th(73),175+e),(th(70),160+e),(th(68),125+e)],n=8,res=.25,pad=80); s.M=Mask(mouth,n=6,res=.25,pad=80); s.mus=spline([(p[0],p[1],p[2],p[3]/4*1) if 0 else p for p in mus],6); s.mus[:,3]=s.mus[:,3]+0; s.cr=creases; s.c3=color
    @staticmethod
    def _fix(m): return m
    def strands(s,x,y,z):
        v=(y-50)*4; t=np.arctan2(x,np.maximum(z,-1e4)); q=t+np.sign(x)*.00035*(v-900)*ss(.3,1.,np.abs(t)); q=q+.05*np.sin(v*.012+3*q); p=q*4.6+1.1*(vnoise(q*2.2+50,v*.005+3,1)-.5)+.5*(vnoise(q*9+50,v*.012+3,4)-.5); c=p-np.floor(p); big=(4*c*(1-c))**.55; k=vnoise(p+77,0*v+5,8); big=1-(1-big)*(.35+.65*k)*ss(820+110*k,960+110*k,v+160*np.abs(np.sin(t))); return q,big,vnoise(q*30+90,v*.006,2),vnoise(q*85+90,v*.008,3)
    def crease(s,q,y):
        g=np.zeros(q.shape)
        for s0,a,b in s.cr: w=ss(a,a+20,y)*ss(b,b-15,y); g=np.maximum(g,np.exp(-((q-s0-.00088*(y-a)*np.sign(s0))*42.5)**2)*w)
        return g
    def full(s,x,y,z):
        q=.25*s.k; h=s.h; d=ell2(x,z,s.W(y),s.F(y),2.25)*.92; d=smax(d,(y-s.tip)*.8,30*q); d=smax(d,-(z+15),40*q); (jy,jz),(ja,jb)=s.j; d=smax(d,((y-jy)*ja-(z-jz)*jb)/np.hypot(ja,jb),60*q); sk=h.skull(x,y,z); t=np.arctan2(np.abs(x),z)*s.R0; e=h.eye[1]-199.25; Y=y-e
        d=smax(d,sk-ss(222.5,282.5,Y)*50-(2+8*ss(210,247.5,Y))*ss(50,5,z)*ss(300,250,Y)-3.5,40*q); c=s.C(t,y); m=np.where(z>30,s.M(x,y),75.); lim=2.5+.55*np.minimum(np.clip(c,0,100),np.clip(m,0,100)*1.1); d=smax(d,sk-np.where(z>-10,lim,75),40*q); c=np.where(z>-37.5,c,75)
        tt=t*.208+.8*vnoise(t*.08+5,y*0+2,7); th=tt-np.floor(tt); rag=(4*np.minimum(th/.7,(1-th)/.3)-2)*ss(237,247.5,Y)*(.5+vnoise(np.floor(tt)+9,y*0+4,6)); d=smax(d,-(c+rag-.5),30*q); tb=np.abs(x)*.28+.7*vnoise(np.abs(x)*.12+5,y*0+8,9); tb=tb-np.floor(tb); rm=(1.5*np.minimum(tb/.6,(1-tb)/.4)-.75)*ss(282.5,291.25,Y); d=smax(d,-(m-2.25+rm),22*q)
        a,b,fi,_=s.strands(x,y,z); d=d+1.25*s.crease(a,y)*ss(0,7.5,np.maximum(m,0)); return d+3.25*(1-b)*ss(1.25,15,np.maximum(c,0))*ss(0,10,np.maximum(m,0))+(fi-.5)
    def _mus(s,x,y,z,t=None):
        a=np.abs(x); M=s.mus
        if t is None: _,t=chain(a,y,z,M)
        i=np.arange(len(M)); g=lambda k,o=0:np.interp(t+o,i,M[:,k]); tx=g(0,.8)-g(0,-.8); ty=g(1,.8)-g(1,-.8); l=np.sqrt(tx*tx+ty*ty)+1e-6; return np.arctan2((-(a-g(0))*ty+(y-g(1))*tx)/l,z-g(2)),t
    def moust(s,x,y,z):
        a=np.abs(x); d,t=chain(a,y,z,s.mus); p,_=s._mus(x,y,z,t); n=len(s.mus)-1; st=vnoise(p*1.9+20,t*.10,11); d=d+(2.25*(1-ss(.2,.6,st))+1.1*(vnoise(p*4.5+7,t*.12,15)-.5))*ss(n*.53,n*.28,t); r=s.mus[0,1]; return d+2.25*np.exp(-(a/3.5)**2)*ss(r,r+11,y)
    def f(s,x,y,z): return smin(s.full(x,y,z),s.moust(x,y,z),6*s.k)
    def mcol(s,x,y,z): p,t=s._mus(x,y,z); n=len(s.mus)-1; w=ss(n*.53,n*.28,t); f=lambda a:a*w+.5*(1-w); return tone(s.c3,f(vnoise(p*1.9+20,t*.1,11)),f(vnoise(p*6+20,t*.1,12)),f(vnoise(p*15+20,t*.12,13)))
    def col(s,P,u,v):
        x,y,z=P.T; q,b,f,xf=s.strands(x,y,z); c=tone(s.c3,b,f,xf); c=mix(c,A(s.c3[1])*.7,s.crease(q,y)*.6); c=mix(c,A(s.c3[2]),np.exp(-(x/42)**2-((y-300)/19)**2)*(z>0)*.28); return mix(c,s.mcol(x,y,z),ss(3,-3,s.moust(x,y,z)-s.full(x,y,z)))
    def rel(s,P,u,v):
        x,y,z=P.T; q,b,f,xf=s.strands(x,y,z); w4=(y-50)*4; bd=3.4*(vnoise(q*55+90,w4*.006,21)-.5)+2.2*(vnoise(q*120+90,w4*.009,22)-.5); p,t=s._mus(x,y,z); n=len(s.mus)-1; mo=(2.8*(vnoise(p*9+20,t*.12,23)-.5)+2.5*(vnoise(p*20+20,t*.14,24)-.5))*ss(n*.53,n*.33,t); w=ss(3,-3,s.moust(x,y,z)-s.full(x,y,z)); return (bd*(1-w)+mo*w)/4
    def part(s,only=None,name='beard',**k): return Part(name,dict(m=s.moust,f=s.full).get(only,s.f),Mat(s.col,s.rel,(.50,.12),0,.5,.6),bind='head',tri=k.pop('tri',3010),dens=1.75,vox=1.0,**k)
def shorthair(head,cheek=None,color=HAIR,name='hair',top=None,low=(273.75,28.75),side=(275,27.5),thick=5.5,**k):
    """close hair on the back and the temples (under a hat); cheek = Mask of the bare face (Beard.C). low = lowest row at the back, side = in front of the ear"""
    R0=82.5*head.k; e=head.eye[1]-199.25; q=.25*head.k
    def f(x,y,z):
        Y=y-e; sk=np.where(z>0,head.skull(x,y,z),ell2(x,z,head.Wf(np.minimum(y,250+e))-ss(0,-75,z)*5*head.k,head.B-10*head.k*ss(212.5,262.5,Y)-18.75*head.k*ss(252.5,285,Y),2.0)); t=np.arctan2(np.abs(x),z)*R0
        d=np.abs(sk)-thick-5.5*ss(-65,-40,z)*ss(42.5,5,z)*ss(240,210,Y)+3*ss(210,240,Y)*ss(-30,-10,z)
        if cheek is not None: d=smax(d,-cheek(np.minimum(t,R0*2),y)+1,24*q)
        lo=low[0]+10-ss(-82.5,-42.5,z)*low[1]; lo=np.where(z>-30,side[0]-side[1]*ss(-5,-17.5,z),lo); d=smax(d,(Y-lo)*.8,80*q); d=smax(d,(head.crown if top is None else top)-y,20*q); v=(Y-50)*4; Z=z*4; s_=vnoise(np.arctan2(x,-z)*14+30,v*.004,9); s2=vnoise(v*.03+Z*.012,Z*.004,4); k_=ss(-150,-50,Z); return d+2*((1-k_)*(1-ss(.2,.5,s_))+k_*(1-ss(.2,.5,s2)))
    def uv(P): x,y,z=P.T; v=(y-e-50)*4; Z=z*4; return np.arctan2(x,-Z),v,Z,ss(-150,-50,Z)
    def col(P,u,w): t,v,Z,k_=uv(P); m=lambda a,b,s:vnoise(t*a+30,v*.004,s)*(1-k_)+vnoise((v*.03+Z*.012)*b,Z*.004,s)*k_; return tone(color,m(14,1,4),m(50,3,5),m(110,7,6),.9)
    def rel(P,u,w): t,v,Z,k_=uv(P); return 1.25*((vnoise(t*50+30,v*.005,27)-.5)*(1-k_)+(vnoise((v*.03+Z*.012)*7,Z*.006,28)-.5)*k_)
    return Part(name,f,Mat(col,rel,(.48,.1),0,.4,.6),bind='head',tri=k.pop('tri',500),dens=1.1,vox=1.2,**k)
