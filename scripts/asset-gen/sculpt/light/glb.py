"""glb.py: read a skinned, animated figure (one mesh, one skin) and write it again. Matrices are column vectors, row-major numpy."""
import json,struct,io,numpy as np
from PIL import Image
CT={5120:'i1',5121:'u1',5122:'i2',5123:'u2',5125:'u4',5126:'f4'}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def quat_mat(q):
    x,y,z,w=np.moveaxis(q/np.linalg.norm(q,axis=-1,keepdims=True),-1,0); return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def trs(T,R,S): M=np.zeros(np.broadcast_shapes(T.shape[:-1],R.shape[:-1])+(4,4)); M[...,:3,:3]=quat_mat(R)*S[...,None,:]; M[...,:3,3]=T; M[...,3,3]=1; return M
def slerp(a,b,u):
    d=(a*b).sum(-1,keepdims=True); b=np.where(d<0,-b,b); d=np.clip(np.abs(d),0,1); t=np.arccos(d); s=np.sin(t); k=s<1e-5; s=np.where(k,1,s); return np.where(k,a+(b-a)*u,np.sin((1-u)*t)/s*a+np.sin(u*t)/s*b)
class Figure:
    def __init__(s,path):
        b=open(path,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; J=s.J=json.loads(b[20:20+n]); s.B=b[28+n:]; nd=J['nodes']; mi=next(i for i,x in enumerate(nd) if 'mesh' in x and 'skin' in x); pr=J['meshes'][nd[mi]['mesh']]['primitives'][0]; at=pr['attributes']
        A=lambda k:s.acc(at[k]) if k in at else None; s.P,s.N,s.T,s.UV=[None if a is None else a.astype('f8') for a in(A('POSITION'),A('NORMAL'),A('TANGENT'),A('TEXCOORD_0'))]; s.Jt=A('JOINTS_0').astype(int); w=A('WEIGHTS_0').astype('f8'); s.W=w/w.sum(1,keepdims=True); s.F=s.acc(pr['indices']).reshape(-1,3).astype(int)
        sk=J['skins'][nd[mi]['skin']]; s.joints=sk['joints']; s.names=[nd[j]['name'] for j in s.joints]; s.ibm=s.acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype('f8'); par=[-1]*len(nd)
        for i,x in enumerate(nd):
            for c in x.get('children',[]): par[c]=i
        s.npar=par; s.order=[]
        def go(i): s.order.append(i); [go(c) for c in nd[i].get('children',[])]
        [go(i) for i in range(len(nd)) if par[i]<0]; ix={j:i for i,j in enumerate(s.joints)}; s.parent=[]
        for j in s.joints:
            p=par[j]
            while p>=0 and p not in ix: p=par[p]
            s.parent.append(ix.get(p,-1))
        s.clips={a['name']:a for a in J.get('animations',[])}; s.material=J['materials'][pr.get('material',0)]
    def acc(s,i):
        a=s.J['accessors'][i]; v=s.J['bufferViews'][a['bufferView']]; n=NC[a['type']]; dt=np.dtype(CT[a['componentType']]); o=v.get('byteOffset',0)+a.get('byteOffset',0); st=v.get('byteStride') or n*dt.itemsize
        r=np.ndarray((a['count'],n),dt,s.B,o,(st,dt.itemsize)); 
        if a.get('normalized'): r=np.maximum(r/np.iinfo(dt).max,-1)
        return r if n>1 else np.array(r[:,0])
    def image(s,k):
        t=dict(color=s.material['pbrMetallicRoughness'].get('baseColorTexture'),normal=s.material.get('normalTexture'))[k]; im=s.J['images'][s.J['textures'][t['index']]['source']]; v=s.J['bufferViews'][im['bufferView']]; return Image.open(io.BytesIO(s.B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB')
    def duration(s,c): return max(s.J['accessors'][q['input']]['max'][0] for q in s.clips[c]['samplers'])
    def world(s,clip=None,times=(0.,)):
        """world matrices of the joints [t,b,4,4]"""
        nd=s.J['nodes']; t=np.asarray(times,float); n=len(t); L={}
        for i,x in enumerate(nd): L[i]=dict(translation=np.tile(np.array(x.get('translation',[0,0,0]),float),(n,1)),rotation=np.tile(np.array(x.get('rotation',[0,0,0,1]),float),(n,1)),scale=np.tile(np.array(x.get('scale',[1,1,1]),float),(n,1)))
        if clip:
            a=s.clips[clip]
            for c in a['channels']:
                q=a['samplers'][c['sampler']]; k=s.acc(q['input']).astype(float); v=s.acc(q['output']).astype(float); assert q.get('interpolation','LINEAR')!='CUBICSPLINE'
                j=np.clip(np.searchsorted(k,t,'right')-1,0,max(len(k)-2,0)); j1=np.minimum(j+1,len(k)-1); u=np.clip((t-k[j])/np.maximum(k[j1]-k[j],1e-9),0,1)[:,None]
                if q.get('interpolation')=='STEP': u=np.floor(u)
                p=c['target']['path']; L[c['target']['node']][p]=slerp(v[j],v[j1],u) if p=='rotation' else v[j]+(v[j1]-v[j])*u
        G={}
        for i in s.order: m=np.tile(np.array(nd[i]['matrix'],float).reshape(4,4).T,(n,1,1)) if 'matrix' in nd[i] else trs(L[i]['translation'],L[i]['rotation'],L[i]['scale']); G[i]=m if s.npar[i]<0 else G[s.npar[i]]@m
        return np.stack([G[j] for j in s.joints],1)
def decompose(M):
    """[...,4,4] -> T, quaternion, scale (scale 0 allowed: rotation identity)"""
    from scipy.spatial.transform import Rotation as Rt
    S=np.linalg.norm(M[...,:3,:3],axis=-2); R=M[...,:3,:3]/np.maximum(S,1e-9)[...,None,:]; bad=(S<1e-3).any(-1); R=np.where(bad[...,None,None],np.eye(3),R); q=Rt.from_matrix(R.reshape(-1,3,3)).as_quat().reshape(R.shape[:-2]+(4,)); return M[...,:3,3],q,np.where(S<1e-3,0,S)
def write(path,m,names,parent,rest,ibm,clips,images,name,quality=(80,80),sub=(2,2)):
    """m: P N T UV J W F; rest [b,4,4] world; clips name -> (times, world [t,b,4,4]); images color, normal (arrays)"""
    buf=bytearray(); bv=[];ac=[]; IC={np.dtype(v):k for k,v in CT.items()}
    def add(x,tg=None):
        while len(buf)%4: buf.append(0)
        bv.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(x),**(dict(target=tg) if tg else {}))); buf.extend(x); return len(bv)-1
    def acc(a,ty,tg=None,mm=False,dt='f4'):
        a=np.ascontiguousarray(a,dt); d=dict(bufferView=add(a.tobytes(),tg),componentType=IC[a.dtype],count=a.size//NC[ty],type=ty)
        if mm: r=a.reshape(d['count'],-1); d['min']=r.min(0).tolist(); d['max']=r.max(0).tolist()
        ac.append(d); return len(ac)-1
    nb=len(names); at=dict(POSITION=acc(m['P'],'VEC3',34962,True),NORMAL=acc(m['N'],'VEC3',34962),TANGENT=acc(m['T'],'VEC4',34962),TEXCOORD_0=acc(m['UV'],'VEC2',34962),JOINTS_0=acc(m['J'],'VEC4',34962,dt='u1'),WEIGHTS_0=acc(m['W'],'VEC4',34962)); roots=[i for i in range(nb) if parent[i]<0]
    loc=lambda G:np.stack([G[...,b,:,:] if parent[b]<0 else np.linalg.inv(G[...,parent[b],:,:])@G[...,b,:,:] for b in range(nb)],-3); T0,Q0,S0=decompose(loc(rest)); nodes=[]
    for b in range(nb):
        d=dict(name=names[b],translation=T0[b].tolist(),rotation=Q0[b].tolist(),scale=S0[b].tolist()); c=[i for i in range(nb) if parent[i]==b]
        if c: d['children']=c
        nodes.append(d)
    nodes.append(dict(name='char1',mesh=0,skin=0)); nodes.append(dict(name='Armature',children=[nb]+roots)); J=dict(asset=dict(version='2.0',generator='kronland light'),scene=0,scenes=[dict(nodes=[nb+1])],nodes=nodes,meshes=[dict(name='Mesh_0',primitives=[dict(attributes=at,indices=acc(m['F'].ravel(),'SCALAR',34963,dt='u2'),material=0)])],skins=[dict(joints=list(range(nb)),inverseBindMatrices=acc(ibm.transpose(0,2,1).reshape(nb,16),'MAT4'))],animations=[])
    for n in sorted(clips):
        tt,G=clips[n]; T,Q,S=decompose(loc(G)); ti=acc(tt,'SCALAR',None,True); ch=[];sa=[]
        for t in range(1,len(Q)): f=(Q[t]*Q[t-1]).sum(-1)<0; Q[t][f]*=-1
        for b in range(nb):
            for p,a,r,ty in(('rotation',Q[:,b],Q0[b],'VEC4'),('translation',T[:,b],T0[b],'VEC3'),('scale',S[:,b],S0[b],'VEC3')):
                if np.abs(a-r).max()<2e-5: continue
                sa.append(dict(input=ti,output=acc(a,ty),interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=b,path=p)))
        J['animations'].append(dict(name=n,channels=ch,samplers=sa))
    if not J['animations']: del J['animations']
    im=[]
    for a,q,n in zip(images,quality,('Image_0','normal')): f=io.BytesIO(); Image.fromarray(a).save(f,'JPEG',quality=q,subsampling=sub[len(im)],optimize=True,progressive=True); im.append(dict(name=n,bufferView=add(f.getvalue()),mimeType='image/jpeg'))
    J.update(images=im,samplers=[dict(magFilter=9729,minFilter=9987)],textures=[dict(source=i,sampler=0) for i in(0,1)],materials=[dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(roughnessFactor=.85,metallicFactor=0,baseColorTexture=dict(index=0)),normalTexture=dict(index=1))],accessors=ac,bufferViews=bv)
    while len(buf)%4: buf.append(0)
    J['buffers']=[dict(byteLength=len(buf))]; j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
