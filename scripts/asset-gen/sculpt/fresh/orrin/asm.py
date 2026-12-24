"""assemble low.npz (incl. mirrored parts) and write one-mesh one-material GLB, optionally skinned and animated"""
import json,struct,io,numpy as np
import parts as A, variant as VR
from PIL import Image
NAMES=[p[0] for p in A.P]
def assemble(skip=()):
    D=np.load(VR.LOW); o=dict(p=[],n=[],uv=[],t=[],f=[],id=[]); b=0
    for i,n in enumerate(NAMES):
        if n in skip or n+'_p' not in D: continue
        for m in ((0,1) if n in A.MIRROR else (0,)):
            p,nn,uv,t,f=(D[n+'_'+k] for k in('p','n','uv','t','f'))
            if m: s=np.array([-1,1,1.]); p,nn=p*s,nn*s; t=np.c_[t[:,:3]*s,-t[:,3]]; f=f[:,::-1]
            o['p'].append(p);o['n'].append(nn);o['uv'].append(uv);o['t'].append(t);o['f'].append(f+b);o['id'].append(np.full(len(p),i)); b+=len(p)
    return {k:np.concatenate(v) for k,v in o.items()}
def write(path,M,skin=None,clips=None,q=92,maps=3):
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
    if skin: skin=dict(skin,names=['Head' if n_=='head' else n_ for n_ in skin['names']])
    J=dict(asset=dict(version='2.0',generator='orrin new'),scene=0,nodes=[],samplers=[dict(magFilter=9729,minFilter=9987)])
    if skin:
        at['JOINTS_0']=acc(skin['J'].astype('u1'),'VEC4',34962); at['WEIGHTS_0']=acc(f4(skin['W']),'VEC4',34962); nb=len(skin['names'])
        for i,n in enumerate(skin['names']):
            p=skin['parent'][i]; d=dict(name=n,translation=[float(v) for v in skin['pos'][i]-(skin['pos'][p] if p>=0 else 0)]); c=[j for j in range(nb) if skin['parent'][j]==i]
            if c: d['children']=c
            if n=='Lids': d['scale']=[.001]*3                    # hidden until somebody blinks
            J['nodes'].append(d)
        ib=np.tile(np.eye(4,dtype='f4'),(nb,1,1)); ib[:,3,:3]=-skin['pos']; J['skins']=[dict(joints=list(range(nb)),skeleton=0,inverseBindMatrices=acc(ib.reshape(nb,16),'MAT4'))]
        J['nodes'].append(dict(name='orrin',mesh=0,skin=0)); J['scenes']=[dict(nodes=[0,nb])]
    else: J['nodes'].append(dict(name='orrin',mesh=0)); J['scenes']=[dict(nodes=[0])]
    f=np.asarray(M['f']); f=f.astype('u2' if len(M['p'])<65535 else 'u4'); J['meshes']=[dict(name='orrin',primitives=[dict(attributes=at,indices=acc(f.ravel(),'SCALAR',34963),material=0)])]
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
    for fn in[VR.TEXN+k+'.png' for k in('color','normal','orm')[:maps]]:
        b=io.BytesIO(); Image.open(fn).convert('RGB').save(b,'JPEG',quality=q,subsampling=0); im.append(dict(bufferView=add(b.getvalue()),mimeType='image/jpeg'))
    J.update(images=im,textures=[dict(source=i,sampler=0) for i in range(maps)],materials=[dict(name='orrin',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2),metallicFactor=1,roughnessFactor=1) if maps==3 else dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.85),normalTexture=dict(index=1))],accessors=ac,bufferViews=bv)
    while len(buf)%4: buf.append(0)
    J['buffers']=[dict(byteLength=len(buf))]; j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    open(path,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+bytes(buf))
    print('glb',path,len(M['f']),'tris',len(M['p']),'verts',round((28+len(j)+len(buf))/1e6,2),'MB')
if __name__=='__main__':
    write('static%s.glb'%VR.X,assemble())
