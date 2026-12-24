"""pose.py: pose the skinned smith with numpy (clip, time) -> vertices, triangles, main bone per vertex"""
import json,struct,numpy as np
from scipy.spatial.transform import Rotation as Ro
F=__import__('os').environ['SMITH'] # finished smith GLB
d=open(F,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; j=json.loads(d[20:20+n]); bn=d[28+n:]
TY={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; C=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
def acc(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t=TY[a['componentType']]; c=C[a['type']]; st=v.get('byteStride') or 0; s=c*np.dtype(t).itemsize
    x=np.frombuffer(bn,t,a['count']*c,o).reshape(-1,c) if st in (0,s) else np.stack([np.frombuffer(bn,t,c,o+k*st) for k in range(a['count'])])
    return x/np.iinfo(t).max if a.get('normalized') else x
p=j['meshes'][0]['primitives'][0]; A=p['attributes']; V=acc(A['POSITION']); W=acc(A['WEIGHTS_0']); Jn=acc(A['JOINTS_0']).astype(int); I=acc(p['indices']).reshape(-1,3).astype(int)
sk=j['skins'][0]; JN=sk['joints']; IB=acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); names=[j['nodes'][k]['name'] for k in JN]; main=np.array(names)[Jn[np.arange(len(V)),W.argmax(1)]]
par={c:i for i,x in enumerate(j['nodes']) for c in x.get('children',[])}
def pose(clip,t):
    a=[x for x in j['animations'] if x['name']==clip][0]; L=[dict(translation=np.array(x.get('translation',[0,0,0]),float),rotation=np.array(x.get('rotation',[0,0,0,1]),float),scale=np.array(x.get('scale',[1,1,1]),float)) for x in j['nodes']]
    for c in a['channels']:
        s=a['samplers'][c['sampler']]; T=acc(s['input'])[:,0]; Y=acc(s['output']); k=np.clip(np.searchsorted(T,t)-1,0,len(T)-2) if len(T)>1 else 0
        if len(T)>1: f=np.clip((t-T[k])/(T[k+1]-T[k]),0,1); y=Y[k]*(1-f)+Y[k+1]*f
        else: y=Y[0]
        L[c['target']['node']][c['target']['path']]=y
    M=[None]*len(L)
    def g(i):
        if M[i] is None:
            m=np.eye(4); q=L[i]['rotation']; m[:3,:3]=Ro.from_quat(q/np.linalg.norm(q)).as_matrix()*L[i]['scale']; m[:3,3]=L[i]['translation']; M[i]=m if i not in par else g(par[i])@m
        return M[i]
    B=np.array([g(k) for k in JN])@IB; h=np.c_[V,np.ones(len(V))]; o=np.zeros((len(V),3))
    for k in range(4): o+=W[:,k:k+1]*np.einsum('ijk,ik->ij',B[Jn[:,k]],h)[:,:3]
    return o
