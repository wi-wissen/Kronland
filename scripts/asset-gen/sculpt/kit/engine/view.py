"""pictures: measuring grid, comparison with the sheet, contact sheets of the clips, close looks"""
import os,time,numpy as np
from multiprocessing import get_context
from PIL import Image,ImageDraw
from .raster import render,lin
from .figure import UNIT,GROUND,toM,PROCS
YAW=dict(front=0,side=-90,back=180,left=90,three=38,rthree=-38,backthree=142)
SHORT=dict(f='front',s='side',b='back',l='left',q='three',r='rthree',h='backthree')
AX=dict(front=(1,0),side=(0,1),back=(-1,0),left=(0,-1))                       # image right in figure x,z
def font(n):
    try: return ImageFont.load_default(n)
    except Exception: return None
from PIL import ImageFont
class Sheet:
    def __init__(s,F,path): s.F=F; s.im=Image.open(path).convert('RGB'); s.bg=np.median(np.asarray(s.im)[:40].reshape(-1,3),0)
    def crop(s,v,win,H):
        """win = (y0,y1,u0,u1) in figure units, u = to the right in the picture from the body axis"""
        V=s.F.views[v]; k=1/s.F.scale; y=lambda r:s.F.ground+(r-GROUND)*k; b=(V['x']+win[2]*k,y(win[0]),V['x']+win[3]*k,y(win[1])); return s.im.crop([int(round(q)) for q in b]).resize((int(H*(win[3]-win[2])/(win[1]-win[0])),H),Image.LANCZOS)
    def mask(s,v,win,H): a=np.asarray(s.crop(v,win,H)).astype(float); return np.abs(a-s.bg).max(2)>26
def window(F,v):
    V=F.views.get(v); k=F.scale; y0=GROUND-(F.ground-F.top)*k-12
    return (y0,GROUND+14,(V['box'][0]-V['x'])*k,(V['box'][1]-V['x'])*k) if V else (y0,GROUND+14,-430,430)
def shot(M,v,win,H,ss=2,ground=False):
    """M: dict(p,n,f, and t,uv,tex or color)"""
    yaw=YAW[v] if v in YAW else float(v); W=int(round(H*(win[3]-win[2])/(win[1]-win[0]))); y=np.radians(yaw); u=(win[2]+win[3])/2*UNIT; c=(u*np.cos(y),(GROUND-(win[0]+win[1])/2)*UNIT,-u*np.sin(y))
    return Image.fromarray(render(M['p'],M['n'],M['f'],yaw,c,(win[1]-win[0])*UNIT,(W,H),t=M.get('t') if 'tex' in M else None,uv=M.get('uv'),tex=M.get('tex'),color=M.get('color'),ss=ss,ground=ground))
def label(im,t,at=(8,6)): ImageDraw.Draw(im).text(at,t,fill=(60,30,30),font=font(max(12,im.height//45))); return im
def rowof(L,gap=0):
    o=Image.new('RGB',(sum(i.width for i in L),max(i.height for i in L)),(242,232,224)); X=0
    for i in L: o.paste(i,(X,0)); X+=i.width
    return o
def stack(R):
    o=Image.new('RGB',(max(i.width for i in R),sum(i.height for i in R)),(242,232,224)); Y=0
    for i in R: o.paste(i,(0,Y)); Y+=i.height
    return o
def wrap(L,W=2400):
    R=[[]]
    for i in L:
        if R[-1] and sum(k.width for k in R[-1])+i.width>W: R.append([])
        R[-1].append(i)
    return stack([rowof(r) for r in R])
def parse(F,a):
    """'f,s,b' or 'f:40_360_-130_130' (rows and columns in figure units), several with spaces"""
    out=[]
    for s in a:
        q=s.split(':'); 
        for v in q[0].split(','):
            v=SHORT.get(v,v); w=window(F,v); 
            if len(q)>1 and q[1]: k=[float(x) for x in q[1].split('_')]; w=tuple(k) if len(k)==4 else (k[0],k[1],-(k[1]-k[0])/2,(k[1]-k[0])/2)
            out.append((v,w))
    return out
def grid(F,sheet,out,views,H=1000,step=None):
    """the sheet with lines in figure units: rows left, columns (x or z) on top"""
    S=Sheet(F,sheet); L=[]
    for v,w in views:
        if v not in F.views: continue
        im=S.crop(v,w,H); d=ImageDraw.Draw(im); k=H/(w[1]-w[0]); st=step or next(q for q in(5,10,20,25,50,100) if q*k>42); fo=font(13)
        for r in np.arange(np.ceil(w[0]/st)*st,w[1],st): y=(r-w[0])*k; d.line((0,y,im.width,y),fill=(0,110,190) if r%(st*2) else (0,60,120)); d.text((2,y+1),'%d'%r,fill=(0,40,110),font=fo)
        for u in np.arange(np.ceil(w[2]/st)*st,w[3],st): x=(u-w[2])*k; d.line((x,0,x,H),fill=(0,150,90) if u else (220,0,0)); d.text((x+2,14 if v!='x' else 2),'%s%d'%({'front':'x','side':'z','back':'-x','left':'-z'}[v],u),fill=(0,70,30),font=fo)
        L.append(label(im,v))
    wrap(L).save(out)
def widths(F,sheet,v,rows):
    """outline of the sheet: left and right edges in figure units for the given rows (all runs)"""
    S=Sheet(F,sheet); w=window(F,v); H=int(w[1]-w[0]); m=S.mask(v,w,H); o=[]
    for r in rows:
        y=int(r-w[0]); q=np.r_[0,m[y].astype(int),0]; d=np.diff(q); a,b=np.where(d==1)[0],np.where(d==-1)[0]; o.append((r,[(int(i+w[2]),int(j+w[2])) for i,j in zip(a,b) if j-i>3]))
    return o
def compare(F,M,sheet,out,views,H=900,score=True,alt=None):
    """sheet | figure pairs (+ alt = second model)"""
    S=Sheet(F,sheet) if sheet else None; L=[]; sc={}
    for v,w in views:
        r=shot(M,v,w,H); row=[]
        if S and v in F.views:
            a=S.crop(v,w,H); row.append(label(a.copy(),'sheet '+v)); ma=S.mask(v,w,H); rb=np.asarray(r).astype(float); bg=rb[2,2]; mb=np.abs(rb-bg).max(2)>10; ma=ma[:,:mb.shape[1]];mb=mb[:,:ma.shape[1]]; both=ma&mb; sc[v]=(round(float((ma&mb).sum()/max((ma|mb).sum(),1)),3),np.round((rb[:,:ma.shape[1]][both]-np.asarray(a).astype(float)[:,:ma.shape[1]][both]).mean(0)).astype(int).tolist())
        row.append(label(r,F.name+' '+v)); 
        if alt: row.append(label(shot(alt,v,w,H),'reference '+v))
        L.append(rowof(row))
    wrap(L,max(2400,L[0].width)).save(out)
    if sc: print('outline overlap (1 = same) and mean colour difference RGB:',sc)
    return sc
_J=None
def _pv(i):
    from . import hi
    F,q=_J; p=F.parts[i]; V,f=hi.build(p,q); import trimesh; M=toM(V); m=trimesh.Trimesh(M,f,process=False); n=np.array(m.vertex_normals); c=lin(p.color(V))
    if p.mirror: M=np.vstack([M,M*[-1,1,1]]); n=np.vstack([n,n*[-1,1,1]]); f=np.vstack([f,f[:,::-1]+len(V)]); c=np.vstack([c,c])
    return M,n,f,c,np.full(len(M),i)
def coarse(F,q=3.,names=(),skip=()):
    """quick coloured model straight from the shapes (no textures)"""
    global _J; _J=(F,q); I=[i for i,p in enumerate(F.parts) if (not names or p.name in names) and p.name not in skip and (names or p.group!='prop')]
    for i in I: pass
    with get_context('fork').Pool(PROCS) as pool: R=pool.map(_pv,sorted(I,key=lambda i:-F.parts[i].tri),1)
    off=np.cumsum([0]+[len(r[0]) for r in R]); return dict(p=np.vstack([r[0] for r in R]),n=np.vstack([r[1] for r in R]),f=np.vstack([r[2]+o for r,o in zip(R,off)]),color=np.vstack([r[3] for r in R]),id=np.concatenate([r[4] for r in R]))
def mesh_of(G,clip=None,fr=0):
    from . import asm
    p,n,t=asm.pose(G,clip,fr); f=G['f']
    if clip and 'prop_ids' not in G:                                           # hidden bones collapse their part: drop those triangles
        a=np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1); f=f[a>1e-12]
    return dict(p=p,n=n,t=t,f=f,uv=G['uv'],tex=G['tex'])
def clipsheet(G,clip,out,n=8,H=300,views='f,s,b',frames=None,half=None):
    N=len(G['clips'][clip][0])-1; fr=frames or [round(N*i/n) for i in range(n)]; R=[]; P=[mesh_of(G,clip,f) for f in fr]; lo=min(m['p'][m['f'].ravel()].min() for m in P)
    top=max(m['p'][np.unique(m['f'])][:,1].max() for m in P)/UNIT+25; wd=half or max(np.abs(m['p'][np.unique(m['f'])][:,[0,2]]).max() for m in P)/UNIT+15; W=(GROUND-top,GROUND+30,-wd,wd)
    for v in views.split(','):
        L=[]
        for m,f in zip(P,fr): L.append(label(shot(m,SHORT.get(v,v),W,H,ground=True),'%d'%f,(4,3)))
        R.append(rowof(L))
    stack(R).save(out)
def closeups(G,specs,out,H=500):
    """'clip:frame:view:y0_y1[_u0_u1]' ..."""
    L=[]
    for s in specs:
        c,f,v,w=s.split(':'); k=[float(x) for x in w.split('_')]; k=k if len(k)==4 else [k[0],k[1],-(k[1]-k[0])/2,(k[1]-k[0])/2]; L.append(label(shot(mesh_of(G,c or None,int(f or 0)),SHORT.get(v,v),k,H,ground=bool(c)),s,(4,3)))
    wrap(L).save(out)
