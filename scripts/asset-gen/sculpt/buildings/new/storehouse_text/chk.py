"""magenta only on the flag? reads the finished GLB textures"""
import numpy as np,json,sys
from PIL import Image; import io,struct
for n in ('storehouse','storehouse2','storehouse.lod2','storehouse2.lod2'):
    b=open(f'out/{n}.glb','rb').read(); l=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+l]); im=j['images'][j['textures'][j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]; v=j['bufferViews'][im['bufferView']]; o=28+l+v.get('byteOffset',0); a=np.asarray(Image.open(io.BytesIO(b[o:o+v['byteLength']])).convert('RGB')).astype(float)
    r,g,B=a.transpose(2,0,1); mx=a.max(2);mn=a.min(2);d=np.maximum(mx-mn,1e-6); h=np.where(mx==r,60*(g-B)/d,np.where(mx==g,120+60*(B-r)/d,240+60*(r-g)/d))%360; w=np.where(h<295,np.clip((h-285)/10,0,1),1-np.clip((h-342)/10,0,1))*np.clip((d/np.maximum(mx,1)-.25)/.15,0,1)*(mx>=51); yy,xx=np.where(w>.05); pure=w>.95
    print(n,a.shape,'team texels',len(yy),'box',xx.min(),yy.min(),xx.max(),yy.max(),'hue',h[pure].min().round(),h[pure].max().round(),'colour',a[pure].mean(0).round()); from scipy.ndimage import label; q,k=label(w>.05); print('  spots',[int((q==i).sum()) for i in range(1,k+1)])

    blue=(a[...,2]>a.max(2)*.999)&((d/np.maximum(mx,1))>.12)&(w<.05); print('  blue texels',int(blue.sum()))
    print('  blue sample',a[blue][:400:60].tolist(),' strays',[(a[q==i][0].tolist()) for i in range(1,k+1) if (q==i).sum()<20])
