"""trousers, trouser cuffs, boots"""
from .mats import *
from engine.figure import Part
class Trousers:
    """waist: rows -> half width / front / back depth of the seat; leg: rows -> x of the axis, half width, z of the axis, half depth.
    The leg ends at `end`, the seat (crotch) at `crotch`."""
    def __init__(s,W=([655,700,750,800,850,880],[143,146,155,164,170,172]),F=118.,B=([655,740,800,880],[122,131,126,112]),
        LC=([780,860,920,945,965,1000,1026,1050],[86,101,110,113,112,119,118,117]),LW=([780,860,920,945,965,1000,1014,1030,1050],[86,73,74,77,71,80,74,60,55]),
        LZ=([780,860,920,1000,1050],[-8,-18,-26,-30,-30]),LD=([780,860,920,945,965,1000,1014,1030,1050],[112,96,86,87,79,87,81,66,60]),top=655,crotch=835,end=1045,seat=((70,782,-88),(66,66,46)),fold=1.,fly=(2.3,2.2)):
        c=lambda q:curve(*q) if isinstance(q,tuple) else (lambda y:q+0*y); s.W,s.F,s.B,s.LC,s.LW,s.LZ,s.LD=map(c,(W,F,B,LC,LW,LZ,LD)); s.top,s.crotch,s.end,s.seat,s.fold,s.fly=top,crotch,end,seat,fold,fly
    def leg(s,x,y,z): return ell2(np.abs(x)-s.LC(y),z-s.LZ(y),s.LW(y),s.LD(y),s.fly[1])*.9
    def ang(s,x,y,z): return np.arctan2(np.abs(x)-s.LC(y),z-s.LZ(y))
    def f(s,x,y,z):
        a=np.abs(x); h=loft(x,z,s.W(y),s.F(y),s.B(y),s.fly[0]); h=smax(h,y-s.crotch+.25*np.abs(z),30); h=h+5*np.exp(-(x/9)**2)*ss(s.top+45,s.top+105,y)*(z<0)
        if s.seat: h=smin(h,ell(a,y,z,*s.seat),26)
        l=s.leg(x,y,z); e=s.end; l=smax(l,s.crotch-45-y,30); l=smax(l,y-e,6); u,v=a-s.LC(y),z-s.LZ(y)
        l=l-s.fold*7.5*(wr(lambda g:folds(y+.22*g,g,.040,.010,61),u,v,78)-.5)*ss(e-145,e-100,y)*ss(e-23,e-40,y)-s.fold*6*(wr(lambda g:folds(y-.5*g,g,.022,.009,63),u,v,78)-.5)*ss(s.crotch-45,s.crotch+15,y)*ss(e-115,e-145,y)
        return smax(smin(h,l,16),s.top-y,4)
    def uv(s,x,y,z): return np.where(y>s.crotch+15,s.ang(x,y,z)*78,np.arctan2(x,z+1e-6)*130),y
    def part(s,mat=None,name='trousers',seams=True,pockets=((76,721),(37,4)),color=(66,59,54),**k):
        d=[]
        if seams:
            d=[seam(lambda x,y,z:x,1.6,color,.8,1.,lambda x,y,z:(z<0)*(y<s.crotch+15)),seam(lambda x,y,z:z-s.LZ(y)+14-.02*(y-850),1.4,color,.6,.5,lambda x,y,z:(np.abs(x)>s.LC(y))*(y>s.crotch-60))]
            if pockets: (px,py),(pw,ph)=pockets; d.append(seam(lambda x,y,z:np.maximum(np.abs(np.abs(x)-px)-pw,np.abs(y-py)-ph),1.35,color,.75,1.,lambda x,y,z:z<-40))
        return Part(name,s.f,mat or twill(),s.uv,'legs',tri=k.pop('tri',1880),dens=.85,vox=1.5,deco=d+k.pop('deco',[]),**k)
class TurnUp:
    """turned-up end of the trouser leg around (x,z) at row; half height h; notch=(angle,width) cuts a slit in front"""
    def __init__(s,x=122,z=-30,row=1052,r=(77,86),h=35,slope=(.13,.15),flare=4.,inner=(66,74),notch=None): s.x,s.z,s.row,s.r,s.h,s.sl,s.fl,s.i,s.n=x,z,row,r,h,slope,flare,inner,notch
    def loc(s,x,y,z): u,w=np.abs(x)-s.x,z-s.z; return u,w,y-s.row+s.sl[0]*u-s.sl[1]*w
    def f(s,x,y,z):
        u,w,t=s.loc(x,y,z); h=s.h; r=ell2(u,w,s.r[0],s.r[1],2.3)-s.fl*ss(0,h,t)-2.5*ss(-10,-h+3,t)-4*(wr(lambda g:folds(g,y,.02,.02,67),u,w,80)-.5); d=smax(r,np.abs(t)-h,min(14,h*.4)); d=smax(d,-smax(ell2(u,w,s.i[0],s.i[1],2.2),h-11-np.abs(t),4),6)
        if s.n: a,b=s.n; g=np.arctan2(u,w); d=smax(d,-np.where((w>0)&(t>-h*.5),np.abs(g-np.radians(a))*s.r[0]-(t+h*.5)*b,40.),3)
        return d
    def part(s,mat=None,name='turnup',**k): return Part(name,s.f,mat or suede(),bind='shin',mirror=True,tri=400,vox=1.2,**k)
class Boots:
    """work boot with toe cap, straps and sole. x,z = ankle axis; out = degrees the toes point outwards; k = size; shaft = row of the upper end; lx = width factor"""
    def __init__(s,x=129,z=-46,out=21,k=1.,shaft=1070,wide=1.,straps=True): s.x,s.z,s.a,s.k,s.sh,s.w,s.straps=x,z,np.radians(out),k,1250-(1250-shaft)/k,wide,straps
    def loc(s,x,y,z): a=np.abs(x)-s.x; b=z-s.z; q=1/s.k; return (a*np.sin(s.a)+b*np.cos(s.a))*q, 1250-(1250-y)*q, (a*np.cos(s.a)-b*np.sin(s.a))*q/s.w
    def joints(s):
        """ankle and ball of the left foot for the skeleton"""
        p=lambda f,r:(s.x+s.k*f*np.sin(s.a),1250-(1250-r)*s.k,s.z+s.k*f*np.cos(s.a)); return dict(ankle=p(0,1150),toe=p(70,1230))
    def upper(s,f,y,l):
        d=ell2(f+6,l,60+2*np.sin(y*.21),57+1.5*np.sin(y*.21),2.1); d=smax(d,np.maximum(s.sh-y,y-1200),20 if s.sh>1050 else 8); d=smin(d,ell(f,y,l,(-14,1194,0),(58,52,52)),24); i,_=chain(f,y,l,[(8,1134,0,50),(72,1194,2,50)]); d=smin(d,i,38)
        d=smin(d,ell(f,y,l,(100,1210,3),(66,48,62)),24); return smin(d,ell(f,y,l,(42,1212,1),(72,46,53)),20)
    def toe(s,f,y,l): return f-(88-.45*(y-1180)-.007*l*l)
    def f(s,x,y,z):
        f,y,l=s.loc(x,y,z); d=s.upper(f,y,l); d=d-5*(wr(lambda g:folds(y+.2*g,g,.055,.010,71),l,f+6,55)-.5)*ss(s.sh+22,s.sh+38,y)*ss(1168,1150,y)-2.5*(folds(y+.6*f,l,.03,.02,73)-.5)*ss(1150,1170,y)*ss(40,70,f)*ss(95,80,f)
        q=s.toe(f,y,l); d=d-2.6*ss(-1.2,1.2,q)*(y>1150)+np.exp(-((q-6)/1.2)**2)*(y>1150); h=1-np.sqrt(((f+24)/38)**2+((y-1222)/70)**2); d=d-2.6*ss(-.03,.03,h)*(f<14); return smax(d,y-1226,4)*s.k
    def strap(s,x,y,z):
        f,y,l=s.loc(x,y,z); d=s.upper(f,y,l); q=(f*.72+(y-1160)*.69); a=np.abs(l); m=smax(np.abs(q-44+.004*l*l)-14-3*ss(24,40,a),a-45,7); e=smax(np.abs(d-3-1.6*np.exp(-((m+4)/2.6)**2))-4.2,m,3)
        m2=smax(np.abs(y-1116+.2*f)-19,a-36,8); e2=smax(np.abs(d-1-2.2*np.exp(-((m2+4)/2.6)**2)+4*(folds(y,l,.08,.01,77)-.5))-3.8,m2,3); e=smin(e,e2,2); return np.where(f>10,smin(e,np.sqrt((a-37)**2+(q-43)**2+(d-6)**2)-5.5,1),20.)*s.k
    SO=Mask([(-74,0),(-68,34),(-40,52),(0,54),(50,56),(95,65),(135,62),(162,38),(172,2),(162,-34),(135,-56),(95,-58),(50,-52),(0,-50),(-40,-49),(-68,-32)],n=8,pad=60,res=.5,blur=2)
    def sole(s,x,y,z): f,y,l=s.loc(x,y,z); m=s.SO(f,l); arch=ss(-26,-20,f)*ss(62,14,f); b=1250-13*arch-7*ss(115,172,f); tp=1219-9*np.exp(-((f-8)/34)**2)-4*ss(110,170,f); return smax(m-1.5+2.2*np.exp(-((y-tp-8)/1.5)**2),np.maximum(tp-y,y-b),5)*s.k
    def parts(s,mat=None,base=(142,77,49),dark=(92,48,33),sole=(108,59,37)):
        b=np.array(base,float); capc=np.minimum(b*1.13+6,255); m=mat or bootleather(base,dark)
        def cap(c,P): f,y,l=s.loc(*P.T); return mix(c,capc,ss(.55,.8,fbm(f,y,.03,97))*.45*(s.toe(f,y,l)>0))
        def st(P): f,y,l=s.loc(*P.T); d=s.toe(f,y,l); return .6*(-.9*gauss(d-11,1.5)+1.5*gauss(d-11,1.)*ss(-.25,.2,np.sin((l*1.2+y)*.8)))*(y>1165)
        so=np.array(sole,float); sm=Mat(lambda P,u,v:mix(T(so,len(P)),so*.76,ss(1244,1250,P[:,1])*.6),lambda P,u,v:.6*grain(P[:,0]+P[:,2],P[:,1]*2,.25,7),(.62,.12),0,.6,.8)
        o=[Part('boots',s.f,m,bind='boot',mirror=True,tri=900,dens=1.15,vox=1.2,color=cap,relief=st),Part('sole',s.sole,sm,bind='boot',mirror=True,tri=240,dens=.95,vox=1.2)]
        if s.straps: o.append(Part('bootstraps',s.strap,bootleather(b*1.06,(96,50,34),.9,(.42,.16)).but(wear=.7,cav=.9),bind='boot',mirror=True,tri=300,dens=1.2,vox=1.1))
        return o
