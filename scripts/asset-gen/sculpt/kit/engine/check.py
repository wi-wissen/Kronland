"""measures of the finished GLB (read back from the file, not from the build)"""
import json,os,numpy as np,trimesh
from scipy.spatial import cKDTree
from . import asm
from .figure import UNIT,fromM
from .rig import Rig
def run(F,w,glb):
    G=asm.read(glb); M=asm.assemble(F,w); id=M['id']; nm=np.array(F.names())[id]; f=G['f']; pt={p.name:p for p in F.parts}; assert len(id)==len(G['p']),'GLB is older than low.npz: run rig again'; bad=0
    def say(ok,*a):
        nonlocal bad; bad+=not ok; print('  ok ' if ok else '  !! ',*a)
    J,W=G['J'],G['W']; N=G['names']; print(F.name,len(f),'triangles',len(N),'bones',round(os.path.getsize(glb)/1e6,1),'MB'); say(len(f)<34000,'triangles',len(f)); say(np.abs(W.sum(1)-1).max()<1e-3,'weights sum to 1')
    # magenta stays magenta: hue of team coloured texels
    c=np.asarray(G['tex'][0]); uv=G['uv'][f].mean(1); s=c[(uv[:,1]*c.shape[0]).astype(int).clip(0,c.shape[0]-1),(uv[:,0]*c.shape[1]).astype(int).clip(0,c.shape[1]-1)]; mg=(s[:,0]>3*s[:,1]+.02)&(s[:,2]>1.6*s[:,1]+.02)&(s[:,2]>.35*s[:,0]); team=np.unique(nm[f[mg][:,0]]); area=np.linalg.norm(np.cross(G['p'][f[:,1]]-G['p'][f[:,0]],G['p'][f[:,2]]-G['p'][f[:,0]]),axis=1); print('   team coloured parts:',{str(t):f"{area[mg&(nm[f[:,0]]==t)].sum()/area[nm[f[:,0]]==t].sum():.2f}" for t in team})
    # holes: open edges of the mesh that nothing covers
    solid=[p.name for p in F.parts if p.group!='prop']; ri=trimesh.Trimesh(G['p'],f[np.isin(nm[f[:,0]],solid)],process=False); a=ri.ray.intersects_first; fn=ri.face_normals; hits=0;back=0
    B=G['p'][np.isin(nm,solid)]; lo,hi=B.min(0),B.max(0); 
    for yaw in range(0,360,30):
        y=np.radians(yaw); d=np.array([np.sin(y),.0,np.cos(y)]); r=np.array([np.cos(y),0,-np.sin(y)]); g=np.stack(np.meshgrid(np.arange(-.75,.75,.006),np.arange(.01,hi[1],.006)),-1).reshape(-1,2); O=g[:,:1]*r+g[:,1:]*np.array([0,1.,0])+d*3; t=a(O,np.tile(-d,(len(O),1))); k=t>=0; hits+=k.sum(); b=(fn[t[k]]@d)<-.05; bn=nm[ri.faces[t[k][b]][:,0]]; open_=~np.isin(bn,[p.name for p in F.parts if p.loose]); back+=open_.sum()
        if open_.sum()>25: u,q=np.unique(bn[open_],return_counts=True); print(f'   seen from {yaw}: inner sides visible',dict(zip(u.tolist(),q.tolist())))
    say(back/hits<.002,f'holes: {back/hits*100:.2f} % of the sight lines hit an inner side')
    rest=G['p']/UNIT; tools={i:n for i,n in enumerate(N) if n.startswith('tool_')}; hd=np.isin(nm,[p.name for p in F.parts if p.bind=='head']); sole=np.isin(nm,[p.name for p in F.parts if p.bind=='boot']); sk=[p.name for p in F.parts if p.group!='prop']
    e=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0); e=e[~np.isin(nm[e[:,0]],[p.name for p in F.parts if p.group=='prop' or str(p.bind).startswith('tool')])]; l0=np.linalg.norm(rest[e[:,0]]-rest[e[:,1]],axis=1)
    groups={'arms':[p.name for p in F.parts if p.group=='arm'],'loose':[p.name for p in F.parts if p.loose]}; cover=[p.name for p in F.parts if p.group in('body','leg') and not p.loose]
    fb=f[np.isin(nm[f[:,0]],cover)]; Na=np.array(N); fore=np.isin(Na[J[:,0]],[x for x in N if x.startswith(('forearm','hand','fing','thumb'))])
    def deep(y,Sc):
        """group -> depth in the body and number of the corners"""
        Sx,fi=trimesh.sample.sample_surface(trimesh.Trimesh(y,fb,process=False),16000,seed=1); SN=np.cross(y[fb[:,1]]-y[fb[:,0]],y[fb[:,2]]-y[fb[:,0]]); SN/=np.linalg.norm(SN,axis=1,keepdims=True)+1e-9; tr=cKDTree(Sx); o={}
        for g,L in list(groups.items())+[(t,[p.name for p in F.parts if p.bind=='tool:'+t[5:]]) for t in tools.values()]:
            m=np.isin(nm,L)&(Sc[J[:,0]]>.5)
            if g=='arms': m&=fore
            m=np.where(m)[0]
            if not len(m): continue
            dd,k=tr.query(y[m]); s_=-((y[m]-Sx[k])*SN[fi[k]]).sum(1); b_=(s_>3)&(dd<60); o[g]=(s_[b_],m[b_])
        return o
    base={}
    for g,(q,m) in deep(rest,np.ones(len(N))).items(): z=np.argsort(m); base[g]=(0,0,m[z],0); full=np.zeros(len(id)); full[m]=q; base[g]=(0,0,m,full)
    for c_ in G['clips']:
        I=json.load(open(f'{w}/clip_{c_}.json')); tm,R,P,S=G['clips'][c_]; S=S[...,0]; n=len(tm)-1; Y=[asm.pose(G,c_,i)[0]/UNIT for i in range(n+1)]; print(f' {c_}: {tm[-1]:.2f} s',I['note'])
        if I['loops']: gap=max(np.abs(Y[0]-Y[n])[S[0,J[:,0]]>.5].max(),0); say(gap<.6,f'loop closes, gap {gap:.2f} px')
        lo=min((float(y[g,1].min()),n_,i) for i,y in enumerate(Y) for n_ in sk for g in [(nm==n_)&(S[i][J[:,0]]>.5)] if g.any()); say(lo[0]>-6,f'lowest point {lo[0]:.1f} px ({lo[1]}, frame {lo[2]})')
        if I['contact']:
            sl=[]
            for s,q in(('R',-1),('L',1)):
                m=sole&(rest[:,0]*q>0)&(rest[:,1]<7); con=I['contact'][s]
                for i in range(n):
                    if con[i%len(con)] and con[(i+1)%len(con)]:
                        a_,b_=Y[i][m],Y[i+1][m]; k=(a_[:,1]<2.5)&(b_[:,1]<2.5)
                        if k.any(): d=(b_-a_)[k]; d[:,2]+=I['speed']; sl.append(np.linalg.norm(d[:,[0,2]],axis=1).mean())
            if sl: say(np.mean(sl)<1.5,f'feet slide {np.mean(sl):.2f} px per frame on average, at most {max(sl):.2f}')
        h=np.where(hd)[0][::9]; d=[np.linalg.norm(y[h]-y[h[0]],axis=1) for y in Y]; say(np.abs(np.array(d)-d[0]).max()<1.5 or any(str(p.bind).startswith('head+') for p in F.parts),f'head keeps its shape ({np.abs(np.array(d)-d[0]).max():.2f} px)'); z=R[:,N.index('head')]@np.array([0,0,1.]); nod=np.degrees(np.ptp(np.arcsin(z[:,1].clip(-1,1)))); trn=np.degrees(np.ptp(np.arctan2(z[:,0],z[:,2]))); print(f'   head nods {nod:.1f} and turns {trn:.1f} degrees'); 
        if c_=='walk': say(nod>1.5 or trn>3,'head moves in walk')
        gr=np.array([np.linalg.norm(Y[i][e[:,0]]-Y[i][e[:,1]],axis=1)-l0 for i in range(0,n,3)]); k=np.unravel_index(gr.argmax(),gr.shape); say(gr.max()<130,f'longest stretch {gr.max():.0f} px at {nm[e[k[1],0]]}, frame {k[0]*3}')
        # poke-through: arms, tools and loose cloth deeper inside the body than in the resting pose
        wo={}
        for i in range(0,n,max(1,n//10)):
            for g,(q,b_) in deep(Y[i],S[i]).items():
                e0=base.get(g); d_=q-e0[3][b_] if e0 else q
                if len(d_) and d_.max()>wo.get(g,(0,))[0]: wo[g]=(round(float(d_.max())),i,int((d_>8).sum()),str(nm[b_[d_.argmax()]]))
        for g,v in wo.items(): lim=30 if g=='arms' else 14; say(v[0]<=lim or v[2]<12,f'{g} up to {v[0]} px inside the body ({v[3]}, frame {v[1]}, {v[2]} corners deeper than 8 px)')
    print(F.name,'check:',bad,'points to look at')
