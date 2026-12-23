"""which triangles show player colour? samples the finished textures on every triangle; only the flag may answer"""
import sys,numpy as np,json,struct,io
A=sys.argv[1]; F=json.load(open(f'out/{A}.flag.json'))
from PIL import Image
for n,t in ((A,A),(A+'.lod1',A+'.lod1' if 'castle' in A else A),(A+'.lod2',A+'.lod2')):
    b=open(f'out/{t}.glb','rb').read(); l=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+l]); im=j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]; v=j['bufferViews'][im['bufferView']]; o=28+l+v.get('byteOffset',0); a=np.asarray(Image.open(io.BytesIO(b[o:o+v['byteLength']])).convert('RGB')).astype(float)
    f=np.fromfile(f'out/{n}.bin','<f4'); k=len(f)//8; P=f[:3*k].reshape(-1,3,3); U=f[6*k:].reshape(-1,3,2); g=np.array([[i,q,12-i-q] for i in range(13) for q in range(13-i)])/12; u=np.einsum('ij,tjk->tik',g,U); p=np.einsum('ij,tjk->tik',g,P); X=np.clip(u*a.shape[0]-.5,0,a.shape[0]-1.001); x=X.astype(int); t_=X-x; s=lambda i,q:a[x[...,1]+q,x[...,0]+i]; c=(s(0,0)*(1-t_[...,:1])+s(1,0)*t_[...,:1])*(1-t_[...,1:])+(s(0,1)*(1-t_[...,:1])+s(1,1)*t_[...,:1])*t_[...,1:]
    r,G,B=np.moveaxis(c,-1,0); mx=c.max(-1);d=np.maximum(mx-c.min(-1),1e-6); h=np.where(mx==r,60*(G-B)/d,np.where(mx==G,120+60*(B-r)/d,240+60*(r-G)/d))%360; w=np.where(h<295,np.clip((h-285)/10,0,1),1-np.clip((h-342)/10,0,1))*np.clip((d/np.maximum(mx,1)-.25)/.15,0,1)*(mx>=51)
    fl=((p>np.array(F[0])-.012)&(p<np.array(F[1])+.012)).all(-1); bad=(w>.08)&~fl; bl=((h>200)&(h<285)&(d/np.maximum(mx,1)>.25)&(mx>50)); print(n,'team samples on the flag',int(((w>.5)&fl).sum()),'elsewhere',int(bad.sum()),p[bad].round(2)[:6].tolist(),'blue/purple samples',int(bl.sum()))
