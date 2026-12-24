"""worn over the shirt or instead of it: vest, coat, skirts and tunics, cape with hood, collar, lacing, pouch. All lie on Torso.s"""
from .trunk import *
class Skirted(Torso):
    """a torso whose sections go on below the belt: tunic, dress, coat, vest with skirts. Same rows -> W,F,B, but down to the hem; its Panel for the cloth: panel()"""
    def __init__(s,W,F,B,waist,hem,**k): super().__init__(W,F,B,bottom=hem,**k); s.waist,s.hem=waist,hem
    def rest(s,grow=0.):
        def r(u,v): a=2*np.pi*u; y=s.waist+10+(s.hem-s.waist-12)*v; q=.5*s.n; c,d=np.sin(a),np.cos(a); w=s.W(y)+grow; b=np.where(d>0,s.F(y),s.B(y))+grow; k=(np.abs(c)**s.n+np.abs(d)**s.n)**(-1/s.n); return np.stack([w*c*k,y,b*d*k],-1)
        return r
    def panel(s,name='skirt',cols=8,rows=2,grow=0.,**k):
        """cloth all around below the belt"""
        from engine.cloth import Panel
        k.setdefault('margin',10.); k.setdefault('stiff',.7); k.setdefault('fine',(4,4)); k.setdefault('hits',('hips','thigh_R','thigh_L','shin_R','shin_L')); return Panel(name,s.rest(grow),pin='hips',cols=cols,rows=rows,closed=True,**k)
def garment(t,grow=8.,thick=4.,gap=None,top=None,hem=None,arm=None,vneck=None,mat=None,name='vest',cloth_='',edge=True,wave=2.,tri=1300,folds_=2.5,inner=True,slit=None,**k):
    """cloth or leather laid on the torso t (Skirted reaches below the belt).
    gap = rows -> half width of the front opening ([rows],[half widths]), arm = arm hole ((|x|,row,z),(rx,ry,rz)), vneck = (row, half width at the shoulder), hem = lowest row, slit = (row, half width at the hem) open at the back"""
    hem=hem or t.bottom; top=top or t.top; G=curve(*gap) if gap else None
    def edge_(x,y,z):
        """distance to the border, negative on the cloth"""
        a=np.abs(x); d=y-hem+wave*np.sin(np.arctan2(x,z+1e-6)*5); 
        if G is not None: d=np.where(z>0,np.maximum(d,(G(y)-a)),d)
        if arm: d=np.maximum(d,-ell(a,y,z,*arm))
        if vneck: r,w=vneck; d=np.maximum(d,np.where(z>-20,(w*(1-(y-top)/(r-top))-a)*.8,-50.))
        if slit: r,w=slit; d=np.maximum(d,np.where(z<0,w*np.clip((y-r)/(hem-r),-.5,1)-a,-50.))
        return d
    def f(x,y,z):
        s=smax(t.s(x,y,z),(top-y)*.9,14)-grow; g=t.angle(x,z)*120; s=s-folds_*(folds(g,y,.030,.008,83)-.5)*ss(top+60,top+140,y); d=np.abs(s)-thick if inner else s-thick; return smax(d,edge_(x,y,z),min(5,thick*1.2))
    dc=[rim(edge_,along=lambda x,y,z:y+t.angle(x,z)*100)] if edge else []
    p=Part(name,f,mat or leather((96,62,44),(62,40,32),(134,88,58),k=.8),t.uv,'trunk'+('+'+cloth_ if cloth_ else ''),tri=tri,dens=1.05,vox=1.25,deco=dc+k.pop('deco',[]),**k); p.edge=edge_; p.top=f; return p
def lacing(f,rows,half=26,r=3.6,color=(150,84,44),name='lacing',ends=True,**k):
    """crossed cord over a front opening. f = surface it lies on, rows = eyelets from top to bottom"""
    S=lambda x,y:surf(f,(x,y,0),(0,0,1))[0]+[0,0,r*.6]; L=[]
    for a,b in zip(rows[:-1],rows[1:]):
        for q in(-1,1): L.append([(*(S(q*half*(1-2*t),a+(b-a)*t)+[0,0,(1.8 if q>0 else 0)*np.sin(np.pi*t)]),r) for t in np.linspace(0,1,6)])
    if ends:
        for q in(-1,1): L.append([(*S(q*half*(.0+t*.7),rows[0]-1+t*t*30),r*(1-.2*t)) for t in np.linspace(0,1,6)])
    B=[S(q*half,a) for a in rows for q in(-1,1)]
    def g(x,y,z):
        d=np.full(np.shape(x),30.)
        for l in L: d=np.minimum(d,chain(x,y,z,l)[0])
        for b in B: d=np.minimum(d,ell(x,y,z,b,(r*1.7,r*1.7,r*1.1)))
        return d
    return Part(name,g,leather(color,(100,52,28),(190,120,70)),bind='trunk',tri=k.pop('tri',60*len(L)),vox=.8,dens=1.2,**k)
def pouch(c,h=(46,56,24),turn=0.,flap=.52,name='pouch',mat=None,bind='hips',knob=True,lean=0.,tri=420,**k):
    """belt pouch: c centre, h half sizes (width, height, depth), turn = degrees around the upright axis (0 = looks forward), flap = share covered by the lid"""
    R=Frame(c,1.,(lean,turn,0)); w,ht,d=h
    def f(x,y,z):
        x,y,z=R.loc(x,y,z); b=1+.10*ss(-ht,ht,y); bag=box(x/b,y,z,(0,0,0),(w,ht,d*.86),min(14,d*.7)); fl=-ht+2*ht*flap-10*(np.abs(x)/w)**2; lid=smax(box(x,y,z,(0,-ht*.02-2,2),(w+3.5,ht,d),min(14,d*.7)),y-fl,4); lid=smax(lid,-(z+d*.7),3)
        o=smin(bag,lid,1.2)
        if knob: q=box(x,y,z,(0,fl0+6,d+2),(8,19,3.),3); o=np.minimum(o,q); o=np.minimum(o,np.sqrt(x*x+(y-fl0-12)**2+(z-d-5)**2)-5)
        return o
    fl0=-ht+2*ht*flap; E_=lambda x,y,z:(lambda a,b,q:np.where(q>-d*.7,b-fl0+10*(np.abs(a)/w)**2,30.))(*R.loc(x,y,z))
    return Part(name,f,mat or leather((150,78,38),(98,46,24),(190,110,58),s=5),bind=bind,tri=tri,dens=1.2,vox=1.,solid=False,deco=[rim(lambda x,y,z:-np.abs(E_(x,y,z))+0,2.2,6)],**k)
def collar(t,row=352,h=26,half=74,open_=22,flare=.35,mat=None,name='collar',thick=4.,z0=-12,depth=62,tilt=.35,**k):
    """standing or folded collar around the neck, open in front"""
    def f(x,y,z): c=row+tilt*z; v=(c-y)/h; q=ell2(x,z-z0,half,depth,2.1)-flare*(y-c+h)*0-flare*h*np.clip(v,0,1); d=smax(np.abs(q)-thick,np.abs(y-c+h*.5)-h*.5,4); return np.where(z>0,smax(d,open_*np.clip(v+.3,0,1.3)-np.abs(x),4),d)
    return Part(name,f,mat or linen(),lambda x,y,z:(np.arctan2(x,z)*80,y),bind='chest',tri=k.pop('tri',420),vox=1.2,loose=True,**k)
# ------------------------------------------------ cape
class Cape:
    """cape over the shoulders. W,F,B: rows -> half width, front depth, back depth down to the hem; shoulder = front edge as mask line rows -> |x| up to which the front stays open;
    zf: rows -> z of the front edge below the shoulders; free = row from which it swings"""
    def __init__(s,W=([372,392,430,512,652,850,1080],[62,112,160,200,216,245,283]),F=([372,400,450,520,600],[50,80,104,92,80]),B=([372,400,440,512,652,850,1080],[92,112,122,128,150,196,250]),shoulder=([437,512],[38,200]),zf=([500,540,580,700,1080],[40,-20,-80,-92,-125]),free=500,hem=1080,n=2.15,t=4.5,fold=9.,top=374,drop=28.):
        s.drop=drop
        s.W,s.F,s.B,s.zf=curve(*W),curve(*F),curve(*B),curve(*zf); s.sh=shoulder; s.free,s.hem,s.n,s.t,s.fo,s.top=free,hem,n,t,fold,top
    def fold(s,a,y,sm=1.): k=ss(s.free-60,s.hem,y); return s.fo*k*(np.cos(a*11+.6*np.sin(a*3+1))*.62+np.cos(a*5.3+1)*.38)+2.2*(folds(a*120,y,.022,.005,91)-.5)*sm
    def base(s,x,y,z): y=np.clip(y,s.top,None); return loft(x,z,s.W(y),s.F(y),s.B(y),s.n)*.95
    def s(s,x,y,z): a=np.arctan2(x,-z+1e-6); return s.base(x,y,z)-s.fold(a,y)
    def edge(s,x,y,z):
        """border: hem, front opening above, free front edge below"""
        a=np.abs(x); (r0,r1),(x0,x1)=s.sh; up=np.maximum((y-(r0+(a-x0)*(r1-r0)/(x1-x0)))*.9,(x0-4+np.clip(r0-y,0,99)*.45-a)); return np.maximum(smin(up,(z-s.zf(y))*.9,36),y-s.low(x,z))
    def covers(s,P,deep=42):
        """what lies well under the cape around the shoulders: sleeves and vest leave it out (keep=), so that nothing pokes through"""
        x,y,z=P.T; return (s.s(x,y,z)<-s.t)&(s.edge(x,y,z)<-deep)&(y<s.free+90)
    def low(s,x,z): return s.hem+s.drop*ss(.72,1.15,np.abs(np.arctan2(x,-z+1e-6)))                    # the front corners hang lower
    def f(s,x,y,z): d=np.abs(s.s(x,y,z))-s.t; d=smax(d,s.edge(x,y,z),4); return smax(d,s.top-y,4)
    def rest(s,u,v):
        y=s.free+(s.hem-s.free-3)*v; w,b=s.W(y),s.B(y); zf=np.minimum(s.zf(y),40.); c0=np.where(zf<0,np.arccos(np.clip((-zf/b),-1,1)),np.pi/2+np.arcsin(np.clip(zf/s.F(y.clip(None,600)),0,1)*.9)); a=u*(c0-.02); X,Z=np.sin(a),-np.cos(a); k=(np.abs(X)**s.n+np.abs(Z)**s.n)**(-1/s.n); a2=np.arctan2(X*w*k,b*k*np.cos(a)); g=s.fold(a2,y,0)*.8; return np.stack([(w+g)*X*k,y,np.where(Z<0,b+g,s.F(np.clip(y,None,600))+g)*Z*k],-1)
    def panel(s,name='cape',cols=7,rows=5,**k):
        from engine.cloth import Panel
        k.setdefault('margin',11.); k.setdefault('hits',('chest','spine','hips','thigh_R','thigh_L','shin_R','shin_L','foot_R','foot_L','upperarm_R','upperarm_L','forearm_R','forearm_L')); k.setdefault('damp',.3); k.setdefault('stiff',.35); k.setdefault('narrow',.68); return Panel(name,s.rest,pin='drape',cols=cols,rows=rows,fine=(4,4),side='back',blend=26.,**k)
    def part(s,name='cape',color=MAG,mat=None,tri=2600,**k): 
        def dark(c,P): x,y,z=P.T; g=s.fold(np.arctan2(x,-z+1e-6),y,0)/max(s.fo,1); return c*(.80+.2*ss(-.7,.7,g/np.maximum(ss(s.free-60,s.hem,y),.05)*ss(s.free-60,s.free+200,y)))[:,None]
        return Part(name,s.f,mat or team(color=color),lambda x,y,z:(np.arctan2(x,-z)*150,y),bind='drape+'+name,color=dark,tri=tri,dens=.8,vox=1.9,loose=True,**k)
def hoodrolls(pts=((0,366,-112,20),(62,362,-88,24),(108,372,-40,26),(112,388,8,24),(82,408,50,20),(44,430,84,13)),bag=((0,424,-104),(116,84,54)),hole=((0,352,-70),(82,62,64)),color=MAG,name='hood',mat=None,tri=1500,k=1.,bind='chest'):
    """hood lying back on the shoulders: thick roll around the neck and the bag behind it"""
    P=spline(np.array(pts,float),8); w_=ss(.95,.6,np.linspace(0,1,len(P)))
    def f(x,y,z):
        a=np.abs(x); d=chain(a,y+1.5*np.sin(z*.05+x*.02),z,P)[0]+3
        for ox,oy,oz,q in((-.10,-15,.0,.62),(.13,9,-.04,.70),(.20,25,.02,.50)): d=smin(d,chain(a,y+2.5*np.sin(z*.043+x*.026+oy),z,np.c_[P[:,0]*(1+ox),P[:,1]+oy*w_,P[:,2]*(1+ox*.6)+oz*100,P[:,3]*(q*w_+.25*(1-w_))])[0],5)      # overlapping soft folds
        g=np.arctan2(x,-z)*110; b=ell(x,y,z,*bag); b=b-4*(folds(g*.6,y+.004*g*g,.012,.034,57)-.5)-2.5*np.exp(-((np.hypot(x,(y-bag[0][1]+90)*.9)-120)/7)**2); d=smin(d,b,22); d=smax(d,-ell(x,y,z,*hole),10); return d-2.4*(folds(y+.3*np.abs(g),g,.05,.010,59)-.5)
    return Part(name,f,mat or team(color=color),lambda x,y,z:(np.arctan2(x,-z)*110,y),bind,tri=tri,dens=.95,vox=1.4,loose=True)
def clasp(f,row=437,x=38,r=14,bar=True,name='clasp',bind='chest',mat=None):
    """two round fibulas with a bar between them on the surface f"""
    A_=surf(f,(x,row,0),(0,0,1)); B_=surf(f,(-x,row,0),(0,0,1)); P=[(q+n*3,n) for q,n in(A_,B_)]
    def g(X,Y,Z):
        d=np.full(np.shape(X),40.)
        for p,n in P: q=np.stack([X-p[0],Y-p[1],Z-p[2]],-1); t=q@n; l=np.sqrt(np.maximum((q*q).sum(-1)-t*t,0)); e=smax(l-r,np.abs(t)-5,3)-1.5*np.exp(-((l-r*.8)/2)**2)-2*np.exp(-(l/(r*.4))**2)*(t>0); d=np.minimum(d,e)
        if bar: q,_=chain(X,Y,Z,[(*P[1][0],4.6),(0,row,(P[0][0][2]+P[1][0][2])/2+5,4.6),(*P[0][0],4.6)]); d=smin(d,q,2)
        return d
    return Part(name,g,mat or brass(),bind=bind,tri=360,dens=1.4,vox=.8,loose=True)
