"""head-wear. Every hat has its own tilted system: X right, f forward, h up from (row,z)"""
from .mats import *
from engine.figure import Part
class HatAxes:
    def __init__(s,row,z,tilt,x=0.): s.r,s.z,s.x=row,z,x; s.c,s.s=np.cos(np.radians(tilt)),np.sin(np.radians(tilt))
    def loc(s,x,y,z): dz=z-s.z; du=s.r-y; return x-s.x,dz*s.c+du*s.s,-dz*s.s+du*s.c
def knit(p,h,k,f): c=np.abs(p-np.round(p))*2; return k*(np.cos(c*np.pi)*.6+.4*np.sin(h*f+c*3.0))
def beanie(row=193.5,z=8.25,tilt=27.4,w=102.5,d=117,k=1.,height=(46,77),ribs=22,slouch=((0,101,-10,27.5),(0,106,-47.5,27.5),(0,118.75,-77.5,28),(0,140,-100,27)),color=MAG):
    """knitted cap with a turned-up band; row,z = centre of the band, w,d = half width and depth"""
    H=HatAxes(row,z,tilt); BP=spline(slouch,6) if slouch else None; rb=lambda x,f:np.arctan2(x/w,f/d*1.03)/(2*np.pi)*ribs
    def gr(p,c): f=p-np.floor(p); return np.exp(-((f-.5)/c)**2)
    def cuff(x,y,z_):
        x,f,h=H.loc(x,y,z_); r=ell2(x,f,w,d,2.03)+4.5*((h-25*k)/27.5/k)**2; top=ss(-110,110,f)*7.5*k+53*k; q=smax(smax(r,-(h-6.5*k*ss(37.5,115,f)),15.5*k),h-top,15*k); return q+.9*gr(rb(x,f)+.5,.10)*ss(-10,0,r+7.5)
    def dome(X,Y,Z):
        x,f,h=H.loc(X,Y,Z); q=ell(x,h,f,(0,height[0]*k,-2),(w*.917,height[1]*k,d*.893)); q=smax(q,30*k-h,5)
        if BP is not None: b,_=chain(X*.53,Y,Z,BP); q=smin(q,b,2.25+11*ss(130,109,Y)); q=q+1.1*(1-folds(np.arctan2(x,f)*200,h*4,.02,.006,81))*ss(0,-50,f)*ss(50,65,h)
        return q
    def c1(c,P): x,f,h=H.loc(*P.T); t=rb(x,f); c=mix(c,A(color)*.75,gr(t+.5,.06)*.55); return c*(1-.05*(.5+.5*np.sin(t*2*np.pi*7)))[:,None]
    def c2(c,P): x,f,h=H.loc(*P.T); return c*(1-.05*(.5+.5*np.sin(np.arctan2(x,f)*150)))[:,None]
    m=Mat(lambda P,u,v:T(color,len(P)),None,(.88,.05),0,0,.35,(.6,0,.6) if tuple(color)==tuple(MAG) else (.36,.3,.3),.35)
    return [Part('hatband',cuff,m,bind='head',tri=1650,dens=1.15,vox=1.,color=c1,relief=lambda P:(lambda x,f,h:.33*knit(rb(x,f)*8,h*4,1.3,.42))(*H.loc(*P.T))),
            Part('hat',dome,m,bind='head',tri=1200,dens=.85,vox=1.2,color=c2,relief=lambda P:(lambda x,f,h:.3*knit(np.arctan2(x,f)/(2*np.pi)*140,h*4,1.2,.42)*ss(5,30,np.hypot(x,f)))(*H.loc(*P.T)))]
def brimhat(row=172,z=4,tilt=8,crown=(108,126,94),brim=(190,178),curl=16,taper=.12,dent=14,band=(120,60,34),color=(128,88,56),kind='felt',t=5,name='hat',point=None,ripple=4.):
    """hat with a brim. crown = half width, half depth, height; brim = half width and depth; curl = how much the edge lifts at the sides (negative: hangs), dent = hollow on top,
    kind 'felt', 'straw' or 'team', point = (height, back) for a witch or wizard hat"""
    H=HatAxes(row,z,tilt); w,d,h=crown; bw,bd=brim; mat=team() if kind=='team' else cloth(color,.16) if kind=='felt' else Mat(lambda P,u,v:mix(T(color,len(P)),A(color)*.72,.5+.5*np.sin(H.loc(*P.T)[2]*.9+np.hypot(*H.loc(*P.T)[:2])*.9)),lambda P,u,v:.5*np.sin(H.loc(*P.T)[2]*.9+np.hypot(*H.loc(*P.T)[:2])*.9),(.8,.1),0,.4,.8)
    def lift(x,f): r=np.sqrt((x/bw)**2+(f/bd)**2); return curl*np.clip(r,0,1.2)**3*(x*x-.35*f*f*(bw/bd)**2)/(x*x+f*f+1)+ripple*np.sin(np.arctan2(x,f)*3+1)*np.clip(r-.6,0,1)
    def f_(X,Y,Z):
        x,f,u=H.loc(X,Y,Z); k=1-taper*np.clip(u/h,0,1.3); 
        if point: ph,pb=point; q=np.clip(u/ph,0,1); f2=f+pb*q*q; c=ell2(x,f2,w*(1-q)**.85+3,d*(1-q)**.85+3,2.); c=smax(c,u-ph,6)
        else: c=smax(ell2(x,f,w*k,d*k,2.1),u-h+dent*np.exp(-(x/(w*.34))**2)*ss(-d,d*.3,f)-0,16)
        c=smax(c,-smax(ell2(x,f,w*k-8,d*k-8,2.1),u-h+dent+14,8),4); c=smax(c,-u-6,3); b=smax(np.abs(u-lift(x,f))-t,ell2(x,f,bw,bd,2.),t); b=smax(b,-ell2(x,f,w-6,d-6,2.1),3); return smin(c,b,7)
    o=[Part(name,f_,mat,lambda X,Y,Z:H.loc(X,Y,Z)[:2],'head',tri=1500,dens=.9,vox=1.4,loose=True)]
    if band: o.append(Part(name+'ribbon',lambda X,Y,Z:(lambda x,f,u:smax(np.abs(ell2(x,f,w*(1-taper*.12)+1,d*(1-taper*.12)+1,2.1)-1)-3.5,np.abs(u-15-lift(x,f)*.2)-10,3))(*H.loc(X,Y,Z)),leather(band),bind='head',tri=260,vox=1.2,loose=True))
    return o
def helmet(row=185,z=-4,tilt=6,w=104,d=122,h=104,rimh=17,nose=(70,11),ridge=5.,cheek=None,neck=None,mat=None,trim=None,rivets=14,name='helmet',peak=0.):
    """round helmet with a rim; nose = (length, half width) or None, cheek = (length, half angle of the opening) plates at the sides, neck = length of the guard behind, peak = pointed top"""
    H=HatAxes(row,z,tilt); mat=mat or metal((150,152,158),(112,112,120),(.32,.14),.5)
    def dome(X,Y,Z):
        x,f,u=H.loc(X,Y,Z); q=np.where(u>0,ell(x,u,f,(0,0,0),(w,h+peak*np.exp(-(x*x+f*f)/700),d)),ell2(x,f,w,d,2.)); q=q-ridge*np.exp(-(x/7)**2)*(u>0); lim=-u-rimh; g=np.abs(np.arctan2(x,f))
        if cheek: lim=np.minimum(lim,np.maximum(np.maximum(-u-cheek[0]-20*ss(1.2,2.2,g)*0,(cheek[1]-g)*90),(g-2.2)*90))
        if neck: lim=np.minimum(lim,np.maximum(-u-neck,(2.05-g)*90)); q=q-.25*np.clip(-u-rimh,0,60)*ss(1.9,2.6,g)
        d_=smax(np.abs(q)-4.5,lim,3)
        if nose: n=smax(np.maximum(np.abs(x)-nose[1]*(1+.35*np.clip(-u/nose[0],0,1)),np.maximum(-u-nose[0],u-20)),np.abs(ell2(x,f,w,d+4,2.))-4,3); d_=np.where(f>0,smin(d_,n,3),d_)
        return d_
    def rim_(X,Y,Z):
        x,f,u=H.loc(X,Y,Z); q=smax(np.abs(ell2(x,f,w+5,d+5,2.))-4,np.abs(u+3)-rimh*.75,3); a=np.arctan2(x,f)*rivets/(2*np.pi); a=(a-np.round(a))/rivets*2*np.pi*np.hypot(x,f); return smin(q,np.sqrt(a*a+(u+3)**2+(ell2(x,f,w+9,d+9,2.))**2)-4.6,1.)
    return [Part(name,dome,mat,bind='head',tri=1100,dens=1.,vox=1.2,loose=True),Part(name+'rim',rim_,trim or brass(),bind='head',tri=620,dens=1.,vox=1.1,loose=True)]
def hoodup(c=(0,235,-22),r=(122,156,154),open_=(78,104),row=238,t=6,tip=40,color=MAG,mat=None,name='hoodup',low=372):
    """hood worn over the head: opening half width/height around `row` in front, tip = point at the back"""
    def f(x,y,z):
        s=ell(x,y,z,c,r); s=smin(s,ell(x,y,z,(0,c[1]-r[1]*.35,c[2]-r[2]*.55),(r[0]*.55,r[1]*.6,r[2]*.55+tip)),40); s=smin(s,ell2(x,z-c[2],r[0]*.92,r[2]*.8,2.2)*.95+np.clip(c[1]-y,0,300),30); g=np.arctan2(x,z)*110; s=s-3*(folds(g,y,.03,.008,37)-.5); o=np.where(z>c[2],-ell2(x,(y-row),open_[0],open_[1],2.2),-60.+0*x); o=np.where(z>c[2],o-0*z,o); return smax(smax(np.abs(s)-t,o,7),y-low,6)
    return Part(name,f,mat or team(color=color),lambda x,y,z:(np.arctan2(x,z)*110,y),bind='head',tri=1900,dens=.9,vox=1.6,loose=True)
def headscarf(head,t=9,front=168,color=MAG,mat=None,name='headscarf',knot=(0,300,-118),low=300,grow=0.):
    """cloth tied over the hair, knot at the nape. front = row of the edge above the forehead"""
    def f(x,y,z):
        s=np.where(z>0,head.skull(x,y,z),ell2(x,z,head.Wf(np.minimum(y,240))+4,head.B+8,2.05)); s=smax(s,ell(x,y,z,(0,215,-14),(head.Wf(215.)*1.16,224-head.crown,head.Ff(215.)*1.36)),26)-t-grow; g=np.arctan2(x,-z)*110; s=s-3.5*(folds(g+.6*y,y,.03,.008,31)-.5); lim=y-(front+(1-ss(-60,90,z))*(low-front)); d=smax(np.abs(s)-5,lim,5); k=knot; n=ell(x,y,z,k,(17,14,14)); q,_=chain(np.abs(x),y,z,spline([(6,k[1]+4,k[2],7),(20,k[1]+28,k[2]-8,13),(26,k[1]+58,k[2]-10,14),(30,k[1]+84,k[2]-4,3)],5)); return smin(d,smin(n,q,3),5)
    return Part(name,f,mat or team(color=color),lambda x,y,z:(np.arctan2(x,-z)*110,y),bind='head',tri=1500,dens=.9,vox=1.3,loose=True)
