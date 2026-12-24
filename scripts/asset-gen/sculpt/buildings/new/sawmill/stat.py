import numpy as np,sys,colorsys
from PIL import Image
for n in sys.argv[1:]:
    a=np.asarray(Image.open(n).convert('RGB')).reshape(-1,3).astype(float)[::5]; r,g,b=a.T; mx=a.max(1);mn=a.min(1);d=np.maximum(mx-mn,1); h=np.where(mx==r,60*(g-b)/d,999); s=d/np.maximum(mx,1)
    for nm,m in (('tile',(h>0)&(h<17)&(s>.6)&(mx>60)),('wood',(h>=19)&(h<34)&(s>.45)&(mx>40)),('honey',(h>=28)&(h<42)&(mx>170)&(s>.4)),('stone',(s<.35)&(mx>50)&(mx<230)),('dark',mx<60)):
        x=a[m]; print(n.split('/')[-1],nm,round(m.mean(),3),*[np.percentile(x,p,axis=0).round().astype(int).tolist() for p in (10,50,90)],'V',np.percentile(mx[m],[10,50,90]).round()) if len(x)>50 else 0
