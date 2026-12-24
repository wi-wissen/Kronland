"""upper body and what lies on it: Torso (shirt, vest, coat, dress all start from it), belt, buckle, apron, straps, scarf, pouch, buttons, skirts"""
from .mats import *
from engine.figure import Part
class Torso:
    """horizontal sections: rows -> half width, front depth, back depth. Reads straight off front and side view of the sheet."""
    def __init__(s,W=([325,340,350,365,385,420,470,520,580,622,645,665],[74,104,134,164,178,175,166,158,155,161,154,144]),F=([325,345,400,450,500,550,600,630,660],[42,48,72,99,118,128,134,134,126]),B=([325,345,385,450,540,600,660],[80,100,128,137,130,126,122]),n=2.25,top=332,bottom=668,neck=(79,66,394),bust=None):
        s.W,s.F,s.B=(curve(*q) for q in(W,F,B)); s.n,s.top,s.bottom,s.neck,s.bust=n,top,bottom,neck,bust
    def s(s,x,y,z,grow=0.):
        """smooth body surface without folds; everything worn over it is laid on this field"""
        d=loft(x,z,s.W(y),s.F(y),s.B(y),s.n)*.9
        if s.bust: (bx,by,bz),(rx,ry,rz),k=s.bust; d=smin(d,ell(np.abs(x),y,z,(bx,by,bz),(rx,ry,rz)),k)
        return d-grow
    def angle(s,x,z): return np.arctan2(x,z+1e-6)
    def shirt(s,x,y,z,blouse=5.5,drag=.8):
        d=smax(s.s(x,y,z),(s.top-y)*.9,14); d=smax(d,y-s.bottom,6); a=np.abs(x); u=s.angle(x,z)*140; b=s.bottom-23
        d=d-blouse*(folds(u,y+.25*a,.034,.012,3)-.5)*ss(b-85,b,y)-drag*(folds(u+.8*y,y-.5*u,.012,.03,5)-.5)*ss(s.top+68,s.top+138,y)*ss(b-5,b-85,y)
        if s.neck: d=smax(d,-smax(ell2(x,z+12,s.neck[0],s.neck[1],2.1),y-s.neck[2],6),4)
        return d
    def uv(s,x,y,z): return s.angle(x,z)*140,y
    def part(s,mat=None,name='shirt',yoke=427,neckskin=None,f=None,**k):
        """neckskin(P)->distance: skin seen in the open collar (positive inside)"""
        d=k.pop('deco',[]); 
        if yoke: d=d+[seam(lambda x,y,z:y-yoke-(x/150)**4*12,1.5,(160,130,100),.6,.8,lambda x,y,z:z<-40),seam(lambda x,y,z:x,1.5,(160,130,100),.6,.8,lambda x,y,z:(z<-40)*(y>yoke))]
        return Part(name,f or s.shirt,mat or linen(),s.uv,'trunk',tri=k.pop('tri',1250),dens=k.pop('dens',.95),vox=1.3,deco=d,**k)
# ------------------------------------------------ belts
def belt_f(row,w,f,b,h=20,t=6,tilt=.085,n=2.3):
    def g(x,y,z): c=row+z*tilt; m=np.abs(y-c)-h-.8*vnoise(x*.05+z*.05+40,y*0+z*.03+9,47); d=smax(np.abs(loft(x,z,w,f,b,n))-t-1.6*np.exp(-((m+4)/3)**2),m,4); return d+1.2*np.exp(-((m+9)/1.6)**2)
    return g
def belt(row=674,w=154,f=146,b=133,h=20,tilt=.085,name='belt',mat=None,**k):
    """half width w, front f, back b, half height h; tilt: front lower than the back"""
    e=lambda x,y,z:np.abs(y-row-z*tilt); return Part(name,belt_f(row,w,f,b,h,tilt=tilt),mat or leather(s=13,k=1.3,rough=(.48,.18)),bind='hips',tri=k.pop('tri',360),vox=1.1,deco=[Deco(lambda c,P:mix(c*.95,A(LO),gauss(e(*P.T)-h+1,2)*.45))]+k.pop('deco',[]),**k)
def buckle(f,row,x=0.,w=34,h=30,t=6,name='buckle',mat=None,r=10,bar=8):
    """frame with a tongue lying on the surface field f (its outside), centred at column x"""
    def g(X,Y,Z):
        s=f(X,Y,Z); a,b=X-x,Y-row; m=smax(np.abs(a)-w,np.abs(b)-h,r); i=smax(np.abs(a)-w+bar,np.abs(b)-h+bar,r*.6); d=smax(np.abs(s-3)-t,smax(m,-i,2),4); q,_=chain(a,b,s-7,[(-w+4,0,0,4.5),(w-bar,0,2,4)]); return np.where(Z>0,smin(d,q,2),20.)
    return Part(name,g,mat or brass(),bind='hips',tri=260,dens=1.2,vox=.9)
def studs(points,f,r=8.,h=5.,name='studs',mat=None,bind='trunk',mirror=False,ring=0.):
    """round buttons or rivets on the surface f; points = (x,row) seen from the front, (x,row,'b') from behind or full (x,y,z) with direction ((x,y,z),(dx,dy,dz))"""
    L=[]
    for p in points:
        if isinstance(p[0],(tuple,list,np.ndarray)): q,n=surf(f,*p)
        else: q,n=surf(f,(p[0],p[1],0),(0,0,-1 if len(p)>2 else 1))
        if mirror: q,n=q*[-1,1,1],n*[-1,1,1]
        L.append((q,n))
    def g(x,y,z):
        d=np.full(np.shape(x),30.)
        for p,n in L:
            q=np.stack([x-p[0],y-p[1],z-p[2]],-1); t=q@n; l=np.sqrt(np.maximum((q*q).sum(-1)-t*t,0)); e=smax(np.sqrt(l**2+(np.maximum(t,-2)*r/h*.95)**2)-r,-t-3,1.5)*.75
            if ring: e=e+ring*np.exp(-((l-r*.55)/(r*.14))**2)
            d=np.minimum(d,e)
        return d
    return Part(name,g,mat or metal((128,118,112),(100,92,88),(.35,.1),.5),bind=bind,tri=60*len(L),dens=1.3,vox=.8,mirror=mirror)
# ------------------------------------------------ apron
class Apron:
    """bib + skirt of one hide. outline in front view, below the belt it follows a flat cone (W,F) so that the cloth can move"""
    def __init__(s,torso,outline=((-82,452),(82,452),(112,455),(121,464),(122,500),(131,560),(141,612),(147,650),(144,690),(143,705),(150,760),(164,850),(176,945),(174,962),(150,970),(100,979),(0,986),(-80,981),(-97,966),(-103,977),(-150,970),(-174,962),(-176,945),(-164,850),(-150,760),(-143,705),(-144,690),(-147,650),(-141,612),(-131,560),(-122,500),(-121,464),(-112,455)),W=([660,700,760,850,960],[153,154,162,177,192]),F=([660,700,760,850,960],[137,138,141,140,138]),waist=674,off=5,n=2.35):
        s.t=torso; s.m=Mask(outline,smooth=False,pad=80,res=.5,blur=1.5); s.W,s.F=curve(*W),curve(*F); s.w,s.off,s.n=waist,off,n; s.o=np.array(outline,float); s.hem=s.o[:,1].max()
        s.HW=curve(*np.array(sorted({float(y):max(abs(q[0]) for q in outline if abs(q[1]-y)<6) for _,y in outline if y>waist+20}.items())).T)
    def s(s,x,y,z):
        w=s.w; b=s.t.s(x,np.clip(y,365,999),z)-s.off; k=loft(x,z,s.W(y),s.F(y),s.F(y),s.n); t=ss(w-19,w+16,y); d=b*(1-t)+k*t
        d=d-4*(folds(x+.15*y,y,.026,.006,41)-.5)*ss(w+26,w+56,y)*ss(w+206,w+86,y)-5*(folds(x,y,.016,.004,43)-.5)*ss(w+186,w+306,y)-3*(folds(y+.3*x,x,.03,.01,45)-.5)*ss(w-114,w-64,y)*ss(w-14,w-34,y)
        return d+2.5*np.sin(y*.11+.0008*x*x)*np.exp(-((y-w+34)/22)**2)-2.0*np.exp(-((y-w-56-.001*x*x)/10)**2)
    def edge(s,x,y,z): return s.m(x,y)
    def f(s,x,y,z): return np.where(z>0,smax(np.abs(s.s(x,y,z))-4.5,s.m(x,y),6),20.)
    def rest(s,u,v):
        """sheet for the cloth: u -1..1, v 0..1 from the belt to the hem"""
        y=s.w+26+(s.hem-3-s.w-26)*v; x=u*s.HW(y); r=np.clip(np.abs(x)/s.W(y),0,.985); return np.stack([x,y,s.F(y)*(1-r**s.n)**(1/s.n)],-1)
    def part(s,mat=None,pockets=(),name='apron',**k):
        s.PM=pm=[Mask(p,smooth=False,pad=60,res=.5,blur=1.2) for p in pockets]; w=s.w
        def keep(P):                                     # below the belt one single layer, nothing under a pocket: they would cut through each other in motion
            q=s.s(*P.T); lo=P[:,1]>w+26; bad=lo&(q<1.5)&(s.m(P[:,0],P[:,1])<-3)
            for m in pm: bad|=lo&(m(P[:,0],P[:,1])<-13)
            return ~bad
        o=[Part(name,s.f,mat or leather(),bind='trunk+'+name,tri=1000,dens=1.05,vox=1.1,deco=[rim(s.edge)]+k.pop('deco',[]),keep=keep,loose=True,**k)]
        return o
    def pocket(s,mat=None,rivets=(),name='pockets',top=None,**k):
        pm=lambda x,y:np.min([m(x,y) for m in s.PM],0)
        def f(x,y,z):
            q=s.s(x,y,z); d=smax(np.abs(q-5)-5.5,pm(x,y),5)
            for a,b in rivets: d=smin(d,np.sqrt((x-a)**2+(y-b)**2+(q-10)**2)-5.5,1.5)
            return np.where(z>0,d,20.)
        dc=[rim(lambda x,y,z:pm(x,y))]+([seam(lambda x,y,z:y-top[0],1.3,(62,34,25),.8,.9,lambda x,y,z:np.abs(x)<top[1])] if top else [])+k.pop('deco',[])+[dots(rivets,5,(170,100,66))]
        return Part(name,f,mat or leather(s=7,rough=(.54,.2)),bind='trunk+apron',tri=760,dens=1.2,vox=1.,deco=dc,loose=True,**k)
def straps(torso,outline=((-114,492),(-74,488),(-80,450),(-85,400),(-86,376),(-104,338),(-122,334),(-128,360),(-128,400),(-124,440)),lift=(9.5,438,462),back=-70,name='straps',mat=None,t=4.5):
    """leather strap over the shoulder, outline of his right one in the front view"""
    m=Mask(outline,smooth=False,pad=80,res=.5,blur=1.5)
    def f(x,y,z): q=smax(torso.s(x,y,z),(torso.top-y)*.9,14); d=smax(np.abs(q-3.5-lift[0]*ss(lift[1],lift[2],y))-t,m(-np.abs(x),y),5); return np.where(z>back,d,20.)
    return Part(name,f,mat or leather(s=17,k=1.,rough=(.52,.18)),bind='trunk',mirror=True,tri=190,vox=1.1,deco=[rim(lambda x,y,z:m(-np.abs(x),y),2.5,7,False,along=lambda x,y,z:y)],loose=True)
# ------------------------------------------------ scarf tied in front
R1=((0,309,-98,19),(50,310,-88,19),(82,318,-52,18),(86,334,-4,18),(60,360,40,16),(28,383,66,14),(0,392,76,13)); R2=((0,338,-118,16),(62,336,-108,17),(107,342,-70,18),(111,350,-20,20),(84,374,40,19),(40,394,74,16),(0,400,86,12))
def scarf(torso,inner=R1,outer=R2,knot=(394,84),back=((-122,326),(122,326),(118,350),(60,384),(8,412),(0,415),(-8,412),(-60,384),(-118,350)),front=((-126,338),(-126,350),(-90,378),(-42,405),(-14,410),(14,410),(42,405),(90,378),(126,350),(126,338),(96,300),(82,318),(76,335),(56,358),(26,380),(0,386),(-26,380),(-56,358),(-76,335),(-82,318),(-96,300)),mat=None,name='scarf',color=MAG):
    """two rolled rings around the neck, a triangle on the back, knot and two ends in front (all rows are figure units)"""
    ring=lambda P,x,y,z:chain(np.abs(x),y*.85,z,spline([(p[0],p[1]*.85,p[2],p[3]) for p in P],8),0)[0]; TR,FD=(Mask(p,smooth=False,pad=80,res=.5,blur=2) for p in(back,front)); kr,kz=knot; dy=kr-394; dz=kz-84
    kn=lambda x,y,z:ell(x,y,z,(0,kr,kz),(24,25,19))
    def f(x,y,z):
        a=np.abs(x); d=smin(ring(inner,x,y,z),ring(outer,x,y,z),5); g=np.arctan2(x,z)*90; d=d-2.4*(folds(y+.22*np.abs(g),g,.07,.012,53)-.5); s=smax(torso.s(x,y,z),(torso.top-y)*.9,14)
        w=3*(folds(np.hypot(x*.8,(y-292)*1.3),x*.6,.045,.01,51)-.5); t=smax(np.abs(s-6+w)-7,TR(x,y),6); d=np.where(z<-20,smin(d,t,10),d); t=smax(np.abs(s-7+.6*w)-7,FD(x,y),7); d=np.where(z>-70,smin(d,t,9),d)
        k=kn(x,y,z)+1.5*np.exp(-((a-9)/3)**2)*ss(kr+1,kr-14,y); q,_=chain(a,y-dy,(z-dz-88-(y-dy-400)*.48)/.55,spline([(9,404,0,8),(26,426,0,16),(41,448,0,16),(53,469,0,3)],6)); q=q*.7+1.8*np.exp(-((a-9-(y-dy-404)*.62)/3.2)**2); return smin(d,smin(k,q,2),2)
    def dark(c,P):
        x,y,z=P.T; d=np.abs(ring(inner,x,y,z)-ring(outer,x,y,z)); k=kn(x,y,z); g=np.exp(-(d/2.5)**2)*.6*(np.abs(x)>26); g=np.maximum(g,np.exp(-((k-2)/2.0)**2)*(z>60)*(np.abs(x)<27)*(y<kr+30)*.75); g=np.maximum(g,np.exp(-((np.abs(x)-8-.15*(y-kr))/1.3)**2)*(k<4)*(z>80)*.4); return mix(c,c*.68,g)
    return Part(name,f,mat or team(color=color),lambda x,y,z:(np.arctan2(x,z)*100,y),'chest',tri=1520,dens=.95,vox=1.1,color=dark)
