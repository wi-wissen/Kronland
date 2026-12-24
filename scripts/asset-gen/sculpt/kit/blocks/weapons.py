"""weapons and tools on a straight axis. All are built from the grip point g and direction d (to the tip/head), e = where the edge looks; bind them to 'tool:<name>'"""
from .mats import *
from engine.figure import Part
class Axis:
    def __init__(s,g,d,e=(0,0,1)): s.g=np.array(g,float); s.d=N(d); e=np.array(e,float); s.e=N(e-s.d*(e@s.d)); s.w=np.cross(s.d,s.e)
    def loc(s,x,y,z): p=np.stack([x-s.g[0],y-s.g[1],z-s.g[2]],-1); return p@s.d,p@s.e,p@s.w                      # along, edge, side
    def rod(s,r,a,b,k=2.):
        return lambda x,y,z:(lambda t,u,w:smax(np.sqrt(u*u+w*w)-r,np.maximum(a-t,t-b),k))(*s.loc(x,y,z))
def sword(g,d,e=(0,0,1),length=430,width=21,thick=5.5,hilt=88,guard=70,r=9.5,bind='tool:sword',name='sword',grip=(74,44,30)):
    """straight sword: length of the blade from the guard, hilt = length of the handle; g = middle of the hand"""
    q=Axis(g,d,e); h=hilt*.52
    def blade(x,y,z): t,u,w=q.loc(x,y,z); a=np.clip((t-h)/length,0,1); b=width*(1-.22*a)*np.sqrt(np.clip(1-np.clip((a-.86)/.14,0,1)**1.6,0,1))+.2; d_=(np.abs(u)/b+np.abs(w)/thick-1)*thick*.92; return smax(smax(d_,h-2-t,1.5),t-h-length,1.5)+1.1*np.exp(-(u/3.2)**2)*ss(.72,.6,a)
    def fit(x,y,z):
        t,u,w=q.loc(x,y,z); c=t-h+3.2*(u/guard)**2*4*0-6*(u/guard)**2; m=smax(np.sqrt((c/7.5)**2+(w/9.5)**2)*7.5-7.5,np.abs(u)-guard,5); e_=ell(u,t-h,w,(guard,0+4,0),(10,10,10)); m=np.minimum(m,ell(np.abs(u),t-h-6,w,(guard,0,0),(10.5,10.5,10.5))); return np.minimum(m,np.sqrt(((t+hilt-h+13)/1.)**2+u*u+w*w)-15)
    def hand(x,y,z): t,u,w=q.loc(x,y,z); return smax(np.sqrt((u*.86)**2+w*w)-r-.8*np.sin((t+u*.6)*.75),np.maximum(-(hilt-h)-4-t,t-h),2)
    return [Part(name,blade,steel(),bind=bind,tri=160,dens=.9,vox=1.),Part(name+'guard',fit,brass(),bind=bind,tri=300,dens=.9,vox=1.),Part(name+'grip',hand,leather(grip),bind=bind,tri=100,dens=.9,vox=1.)]
def scabbard(top,d,e=(0,0,1),length=430,width=26,bind='hips',name='scabbard',mat=None):
    q=Axis(top,d,e)
    def f(x,y,z): t,u,w=q.loc(x,y,z); b=width*(1-.2*np.clip(t/length,0,1)); d_=ell2(u,w,b,10,2.2); return smax(d_,np.maximum(-t,t-length+.02*u*u),5)
    def m(x,y,z): t,u,w=q.loc(x,y,z); b=width*(1-.2*np.clip(t/length,0,1)); return smax(np.abs(ell2(u,w,b,10,2.2)-1.5)-3.5,np.minimum(np.abs(t-13)-15,np.maximum(length-55-t,t-length-3)),2.5)
    return [Part(name,f,mat or leather(),bind=bind,tri=220,solid=False,loose=True),Part(name+'fit',m,brass(),bind=bind,tri=260,solid=False,loose=True)]
def spear(g,d,e=(0,0,1),up=620,down=560,r=9.5,head=120,w=24,bind='tool:spear',name='spear'):
    q=Axis(g,d,e)
    def tip(x,y,z): t,u,s=q.loc(x,y,z); a=np.clip((t-up)/head,0,1); b=w*np.where(a<.3,ss(-.15,.3,a),((1-a)/.7)**.8)+.3; d_=(np.abs(u)/b+np.abs(s)/7-1)*6.; d_=smax(d_,np.maximum(up-t,t-up-head),2); return np.minimum(d_,smax(np.sqrt(u*u+s*s)-r*1.4+(t-up)*.03,np.maximum(up-46-t,t-up-20),3))
    return [Part(name,q.rod(r,-down,up),wood(axis=q.d),bind=bind,tri=150,vox=1.4),Part(name+'tip',tip,steel(),bind=bind,tri=220,vox=1.)]
def staff(g,d,up=500,down=560,r=11,bind='tool:staff',name='staff',knob=20):
    q=Axis(g,d); f=q.rod(r,-down,up); h=lambda x,y,z:(lambda t,u,w:smin(f(x,y,z)+1.4*(vnoise(t*.03+5,np.arctan2(u,w)+4,3)-.5),np.sqrt((t-up)**2+u*u+w*w)-knob,14))(*q.loc(x,y,z)); return [Part(name,h,wood(axis=q.d),bind=bind,tri=320,vox=1.4)]
def axe(g,d,e=(0,0,1),up=300,down=90,r=10,size=1.,double=False,bind='tool:axe',name='axe'):
    q=Axis(g,d,e); M=Mask([(-14,-22),(20,-20),(52,-52),(82,-64),(90,-20),(90,20),(80,58),(50,34),(20,20),(-14,22)],n=6,pad=60,res=.5,blur=1)
    def head(x,y,z): t,u,w=q.loc(x,y,z); u=np.abs(u) if double else u; a,b=u/size,(up-28-t)/size; return smax(M(a,b)*size,np.abs(w)-size*np.interp(a,[-14,20,90],[14,11,1.2]),2.5)
    return [Part(name,q.rod(r,-down,up),wood(axis=q.d),bind=bind,tri=150,vox=1.3),Part(name+'head',head,metal((120,116,118),(86,84,88),(.34,.14),.5),bind=bind,tri=300,vox=1.)]
def shield(c,n,r=150,dome=26,t=8,bind='forearm_L',name='shield',color=MAG,rimw=15,boss=34,outline=None,up=(0,-1,0)):
    """round shield (or outline = mask points in its plane, y down) with metal rim and boss; c = centre, n = outward direction"""
    q=Axis(c,n,up); M=Mask(outline,n=8,pad=60,res=.5) if outline else None; m=lambda u,w:M(w,-u) if M else np.hypot(u,w)-r
    lay=lambda t_,u,w:t_+dome*((u*u+w*w)/r/r)
    f=lambda x,y,z:(lambda t_,u,w:smax(np.abs(lay(t_,u,w))-t,m(u,w),3))(*q.loc(x,y,z))
    def g(x,y,z): t_,u,w=q.loc(x,y,z); h=lay(t_,u,w); k=m(u,w); return np.minimum(smax(np.abs(h)-t-4,np.maximum(k-3,-k-rimw),4),smax(np.sqrt(u*u+w*w+(t_*1.2-6)**2)-boss,-h,3))
    return [Part(name,f,team('cloth',color) if tuple(color)==tuple(MAG) else wood(color,axis=q.e),bind=bind,tri=300,vox=1.5,solid=False),Part(name+'rim',g,metal(),bind=bind,tri=520,vox=1.4,solid=False)]
def bow(g,d=(0,-1,0),f=(0,0,1),half=300,bend=95,r=9,bind='tool:bow',name='bow'):
    """bow: g grip, d up, f the way the arrow flies; string included"""
    q=Axis(g,d,f); a=np.linspace(-1,1,25); P=np.array([(*(q.g+q.d*half*t+q.e*(-bend*np.abs(t)**1.7+18*np.clip(np.abs(t)-.85,0,1)/.15)),r*(1.15-.55*abs(t))) for t in a]); A_,B_=P[0,:3],P[-1,:3]
    return [Part(name,lambda x,y,z:chain(x,y,z,P)[0],wood(axis=q.d),bind=bind,tri=420,vox=1.1),Part(name+'string',lambda x,y,z:chain(x,y,z,[(*A_,1.8),(*B_,1.8)])[0],cloth((210,196,170)),bind=bind,tri=40,vox=.9)]
