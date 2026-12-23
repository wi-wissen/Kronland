"""put the low parts together (incl. mirrored ones), write and read one-mesh one-material GLBs, skinned and animated"""
import json,struct,io,numpy as np
from PIL import Image
def assemble(F,w,skip=()):
    NAMES=F.names(); D=np.load(w+'/low.npz'); o=dict(p=[],n=[],uv=[],t=[],f=[],id=[]); b=0
    for i,n in enumerate(NAMES):
        if n in skip: continue
        for m in ((0,1) if F.parts[i].mirror else (0,)):
            p,nn,uv,t,f=(D[n+'_'+k] for k in('p','n','uv','t','f'))
            if m: s=np.array([-1,1,1.]); p,nn=p*s,nn*s; t=np.c_[t[:,:3]*s,-t[:,3]]; f=f[:,::-1]
            o['p'].append(p);o['n'].append(nn);o['uv'].append(uv);o['t'].append(t);o['f'].append(f+b);o['id'].append(np.full(len(p),i)); b+=len(p)
    return {k:np.concatenate(v) for k,v in o.items()}
def write(path,M,w,skin=None,clips=None,q=92,name='figure'):
    """skin: dict(names,parent,pos(world),J,W); clips: name -> (times, rot[T,B,4 xyzw local], trans[T,B,3 local], scale[T,B,3])"""
    buf=bytearray(); bv=[];ac=[]
    def add(x,tgt=None):
        while len(buf)%4: buf.append(0)
        v=dict(buffer=0,byteOffset=len(buf),byteLength=len(x)); 
        if tgt: v['target']=tgt
        bv.append(v); buf.extend(x); return len(bv)-1
    CT={np.dtype('f4'):5126,np.dtype('u4'):5125,np.dtype('u2'):5123,np.dtype('u1'):5121}
    def acc(a,ty,tgt=None,mm=False,norm=False):
        a=np.ascontiguousarray(a); d=dict(bufferView=add(a.tobytes(),tgt),componentType=CT[a.dtype],count=len(a) if ty!='SCALAR' else a.size,type=ty)
        if mm: r=a.reshape(len(a),-1); d['min']=[float(v) for v in r.min(0)];d['max']=[float(v) for v in r.max(0)]
        if norm: d['normalized']=True
        ac.append(d); return len(ac)-1
    f4=lambda a:np.asarray(a,'f4')
    at=dict(POSITION=acc(f4(M['p']),'VEC3',34962,True),NORMAL=acc(f4(M['n']),'VEC3',34962),TANGENT=acc(f4(M['t']),'VEC4',34962),TEXCOORD_0=acc(f4(M['uv']),'VEC2',34962))
    J=dict(asset=dict(version='2.0',generator='kronland figure kit'),scene=0,nodes=[],samplers=[dict(magFilter=9729,minFilter=9987)])
    if skin:
        at['JOINTS_0']=acc(skin['J'].astype('u1'),'VEC4',34962); at['WEIGHTS_0']=acc(f4(skin['W']),'VEC4',34962); nb=len(skin['names'])
        for i,n in enumerate(skin['names']):
            p=skin['parent'][i]; d=dict(name=n,translation=[float(v) for v in skin['pos'][i]-(skin['pos'][p] if p>=0 else 0)]); c=[j for j in range(nb) if skin['parent'][j]==i]
            if c: d['children']=c
            J['nodes'].append(d)
        ib=np.tile(np.eye(4,dtype='f4'),(nb,1,1)); ib[:,3,:3]=-skin['pos']; J['skins']=[dict(joints=list(range(nb)),skeleton=0,inverseBindMatrices=acc(ib.reshape(nb,16),'MAT4'))]
        J['nodes'].append(dict(name=name,mesh=0,skin=0)); J['scenes']=[dict(nodes=[0,nb])]
    else: J['nodes'].append(dict(name=name,mesh=0)); J['scenes']=[dict(nodes=[0])]
    f=np.asarray(M['f']); f=f.astype('u2' if len(M['p'])<65535 else 'u4'); J['meshes']=[dict(name=name,primitives=[dict(attributes=at,indices=acc(f.ravel(),'SCALAR',34963),material=0)])]
    if clips:
        J['animations']=[]
        for n,(t,R,T,S) in clips.items():
            ch=[];sa=[]; ti=acc(f4(t),'SCALAR',None,False); ac[ti].update(min=[float(t[0])],max=[float(t[-1])]); ends=None
            for b in range(R.shape[1]):
                rest=skin['pos'][b]-(skin['pos'][skin['parent'][b]] if skin['parent'][b]>=0 else 0)
                for path_,a,ty,ref in(('rotation',R[:,b],'VEC4',[0,0,0,1]),('translation',T[:,b],'VEC3',rest),('scale',S[:,b],'VEC3',[1,1,1])):
                    if np.abs(a-ref).max()<1e-5: continue
                    if np.abs(a-a[:1]).max()<1e-6:
                        if ends is None: ends=acc(f4([t[0],t[-1]]),'SCALAR'); ac[ends].update(min=[float(t[0])],max=[float(t[-1])])
                        x,y=ends,acc(f4(a[[0,-1]]),ty)
                    else: x,y=ti,acc(f4(a),ty)
                    sa.append(dict(input=x,output=y,interpolation='LINEAR')); ch.append(dict(sampler=len(sa)-1,target=dict(node=b,path=path_)))
            J['animations'].append(dict(name=n,channels=ch,samplers=sa))
    im=[]
    for fn in('tex_color.png','tex_normal.png','tex_orm.png'):
        b=io.BytesIO(); Image.open(w+'/'+fn).convert('RGB').save(b,'JPEG',quality=q,subsampling=0); im.append(dict(bufferView=add(b.getvalue()),mimeType='image/jpeg'))
    J.update(images=im,textures=[dict(source=i,sampler=0) for i in range(3)],materials=[dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2),metallicFactor=1,roughnessFactor=1),normalTexture=dict(index=1))],accessors=ac,bufferViews=bv)
    while len(buf)%4: buf.append(0)
    J['buffers']=[dict(byteLength=len(buf))]; j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
    print('glb',path,len(M['f']),'tris',len(M['p']),'verts',round((28+len(j)+len(buf))/1e6,2),'MB')
def read(path):
    """GLB of this kit -> dict(p,n,t,uv,f,J,W,tex,nodes,parent,rest,ib,clips{name:(times,R[T,B,3,3],P[T,B,3],S[T,B])} as global poses)"""
    from scipy.spatial.transform import Rotation as Rot, Slerp
    b=open(path,'rb').read(); jl=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+jl]); bn=b[28+jl:]; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16); DT={5126:'f4',5125:'u4',5123:'u2',5121:'u1'}
    def acc(i): a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; x=np.frombuffer(bn,DT[a['componentType']],a['count']*NC[a['type']],v.get('byteOffset',0)+a.get('byteOffset',0)); return x.reshape(a['count'],-1) if NC[a['type']]>1 else x
    pr=j['meshes'][0]['primitives'][0]; A=pr['attributes']; g=lambda k:acc(A[k]) if k in A else None; o=dict(p=g('POSITION'),n=g('NORMAL'),t=g('TANGENT'),uv=g('TEXCOORD_0'),J=g('JOINTS_0'),W=g('WEIGHTS_0'),f=acc(pr['indices']).reshape(-1,3).astype(np.int32),json=j)
    im=[]
    for i in j['images']: v=j['bufferViews'][i['bufferView']]; im.append(np.asarray(Image.open(io.BytesIO(bn[v['byteOffset']:v['byteOffset']+v['byteLength']])).convert('RGB')))
    from .raster import lin
    m=j['materials'][0]; o['tex']=(lin(im[m['pbrMetallicRoughness']['baseColorTexture']['index']]),im[m['normalTexture']['index']].astype(np.float32)/255,im[m['pbrMetallicRoughness']['metallicRoughnessTexture']['index']].astype(np.float32)/255); o['clips']={}
    if 'skins' not in j: return o
    js=j['skins'][0]['joints']; nd=j['nodes']; par=np.full(len(nd),-1)
    for i,n in enumerate(nd):
        for c in n.get('children',[]): par[c]=i
    o['names']=[nd[i]['name'] for i in js]; o['parent']=[js.index(par[i]) if par[i] in js else -1 for i in js]; o['ib']=acc(j['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); o['rest']=np.array([-m[:3,3] for m in o['ib']])
    for a in j.get('animations',[]):
        tr={(js.index(c['target']['node']),c['target']['path']):a['samplers'][c['sampler']] for c in a['channels']}; tm=max((acc(s['input']) for s in tr.values()),key=len); nT=len(tm); R=np.zeros((nT,len(js),3,3));P=np.zeros((nT,len(js),3));S=np.ones((nT,len(js),3))
        for b_ in range(len(js)):
            def get(pth,d):
                if (b_,pth) not in tr: return np.tile(np.array(nd[js[b_]].get(pth,d),float),(nT,1))
                s=tr[b_,pth]; x=acc(s['input']); y=acc(s['output']).astype(float); return y if len(x)==nT else np.repeat(y[:1],nT,0)
            r=Rot.from_quat(get('rotation',[0,0,0,1])).as_matrix(); t=get('translation',[0,0,0]); S[:,b_]=get('scale',[1,1,1]); q=o['parent'][b_]
            if q<0: R[:,b_],P[:,b_]=r,t
            else: R[:,b_]=R[:,q]@r; P[:,b_]=P[:,q]+np.einsum('tij,tj->ti',R[:,q],t)
        o['clips'][a['name']]=(tm,R,P,S)
    return o
def pose(G,clip=None,fr=0):
    """vertices and normals of frame fr (glTF skinning), tangents too"""
    if clip is None: return G['p'],G['n'],G['t']
    _,R,P,S=G['clips'][clip]; R,P,S=R[fr],P[fr],S[fr]; o=np.zeros_like(G['p'],float);n=np.zeros_like(o);t=np.zeros_like(o); J,W=G['J'],G['W']
    for k in range(4): j=J[:,k]; w=W[:,k:k+1]; M=R[j]; o+=w*(np.einsum('ijk,ik->ij',M,(G['p']-G['rest'][j])*S[j])+P[j]); n+=w*np.einsum('ijk,ik->ij',M,G['n']); t+=w*np.einsum('ijk,ik->ij',M,G['t'][:,:3])
    u=lambda v:v/(np.linalg.norm(v,axis=1,keepdims=True)+1e-9); return o,u(n),np.c_[u(t),G['t'][:,3]]
