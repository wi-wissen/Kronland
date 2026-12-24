"""Figure = parts + joints + tools + cloth + clips. A figure folder only fills this object."""
import os,sys,importlib.util,numpy as np
from .sdf import *
UNIT=1.55/1183                                   # metres per sheet pixel; every figure stands on row GROUND
GROUND=1250.
def toM(V): return np.stack([V[:,0]*UNIT,(GROUND-V[:,1])*UNIT,V[:,2]*UNIT],1)
def fromM(M): return np.stack([M[:,0]/UNIT,GROUND-M[:,1]/UNIT,M[:,2]/UNIT],1)
class Mat:
    """surface: col(P,u,v)->rgb 0..255, rel(P,u,v)->height px, rough=(base,spread), metal, wear (light edges), cav (dark hollows), tint of the occlusion"""
    def __init__(s,col,rel=None,rough=(.7,.1),metal=0.,wear=.1,cav=.6,tint=(.36,.30,.30),st=.62):
        s.col,s.rel,s.rough,s.metal,s.wear,s.cav,s.tint,s.st=col,rel or (lambda P,u,v:0*u),rough,metal,wear,cav,np.array(tint),st
    def but(s,**k):
        import copy; m=copy.copy(s); [setattr(m,a,b if a!='tint' else np.array(b)) for a,b in k.items()]; return m
class Deco:
    """drawn on top of a material: col(c,P)->c and/or rel(P)->height"""
    def __init__(s,col=None,rel=None): s.col,s.rel=col,rel
class Part:
    """name, f(x,y,z) distance, mat, uv(x,y,z) cloth directions, bind = rule for the bones (see rig.py), mirror = built for x<0 only,
    tri = triangles in the finished figure (one side when mirrored), dens = texture density, vox = voxel, deco = list of Deco,
    loose = moves over other parts (never hides them), under = parts that must not cut this one away, keep(P)->bool what stays, single = open sheet, prop"""
    def __init__(s,name,f,mat,uv=None,bind='head',mirror=False,tri=400,dens=1.,vox=1.1,deco=(),lo=None,hi=None,loose=False,under=(),keep=None,all=False,solid=True,color=None,relief=None):
        s.name,s.f,s.mat,s.bind,s.mirror,s.tri,s.dens,s.vox,s.lo,s.hi=name,f,mat,bind,mirror,tri,dens,vox,lo,hi
        s.uv=uv or (lambda x,y,z:(x+.7*z,y)); s.deco=list(deco); s.loose,s.under,s.keep,s.all,s.solid=loose,tuple(under),keep,all,solid
        if color: s.deco.append(Deco(col=color))
        if relief: s.deco.append(Deco(rel=relief))
    def box(s):
        if s.lo is None: s.lo,s.hi=bounds(s.f)
        return s.lo,s.hi
    def color(s,P):
        u,v=s.uv(*P.T); c=s.mat.col(P,u,v)
        for d in s.deco:
            if d.col: c=d.col(c,P)
        return np.clip(c,0,255)
    def relief(s,x,y,z):
        P=np.stack([x,y,z],1); u,v=s.uv(x,y,z); h=s.mat.rel(P,u,v)
        for d in s.deco:
            if d.rel: h=h+d.rel(P)
        return h
    @property
    def group(s):
        b=s.bind if isinstance(s.bind,str) else s.bind[0]
        if b.startswith('prop'): return 'prop'
        if b.split(':')[0] in('arm','hand','forearm','tool','upperarm'): return 'arm'
        if b.split(':')[0] in('legs','shin','boot','thigh','foot'): return 'leg'
        return 'body'
class Figure:
    """views: name -> dict(x=column of the body axis in the sheet, box=(x0,x1) crop). Sheet pixels map to figure units with scale and ground."""
    def __init__(s,name,views,ground=1250.,scale=1.,top=55.,joints=None,**opt):
        s.name,s.views,s.ground,s.scale,s.top=name,views,ground,scale,top; s.parts=[]; s.cloth=[]; s.tools={}; s.props={}; s.clips={}; s.hands={}; s.opt=opt; s.dir=''
        s.J=dict(JOINTS); s.J.update(joints or {})
    def add(s,*a):
        for p in a:
            for q in(p if isinstance(p,(list,tuple)) else [p]):
                assert q.name not in [k.name for k in s.parts],'two parts named '+q.name
                s.parts.append(q)
        return s
    def part(s,n): return next(p for p in s.parts if p.name==n)
    def names(s): return [p.name for p in s.parts]
    def union(s,*n,skip=()):
        L=[p for p in s.parts if (not n or p.name in n) and p.name not in skip]; return lambda x,y,z:np.min([p.f(x,y,z) for p in L],0)
    def tool(s,name,hand,grip,axis,face=(0,-1,0),hide=(),only=None):
        """name: parts with bind 'tool:<name>' are rigid in the hand 'R'/'L'. grip point and axis (towards the head) in the resting pose; face = which way edge/head looks"""
        s.tools[name]=dict(hand=hand,grip=np.array(grip,float),axis=N(axis),face=N(face),hide=tuple(hide)); s.tools[name].update(dict(only=tuple(only)) if only else {})
    def prop(s,name,clips,pos=(0,1250,0)): s.props[name]=dict(clips=tuple(clips),pos=np.array(pos,float))
# joints of a stocky man (the smith); his left side = +x, the right side is mirrored unless given as '<joint>_R'
JOINTS=dict(hips=(0,690,-10),spine=(0,652,-6),chest=(0,545,-6),neck=(0,385,-32),head=(0,338,-24),clavicle=(42,405,-50),shoulder=(134,424,-68),elbow=(262,581,-100),wrist=(330,706,-60),
 thigh=(88,760,-12),knee=(110,938,-22),ankle=(129,1150,-46),toe=(154.1,1230,19.35))
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _imp(path,name):
    sp=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def local(file,name):
    """import <name>.py beside the figure file (names never clash between figures)"""
    d=os.path.dirname(os.path.abspath(file)); return _imp(os.path.join(d,name+'.py'),os.path.basename(d)+'_'+name)
def load(name):
    """figures/<name>/figure.py must define build() -> Figure"""
    d=os.path.abspath(name) if os.path.isdir(name) else os.path.join(HERE,'figures',name); m=_imp(os.path.join(d,'figure.py'),'fig_'+os.path.basename(d)); F=m.build(); F.dir=d; return F
PROCS=int(os.environ.get('KIT_PROCS','2'))
