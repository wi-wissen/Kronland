import json,numpy as np,sys
from PIL import Image,ImageDraw
wd='/tmp/claude-0/s/332094435698/scratchpad/w/';m=sys.argv[1]
d=json.load(open(wd+m+'.near.json'));M=np.array(d['toWorld']).reshape(4,4).T;v=np.array(d['POSITION']).reshape(-1,3)@M[:3,:3].T+M[:3,3];f=np.array(d['idx']).reshape(-1,3);uv=np.array(d['TEXCOORD_0']).reshape(-1,2);t=np.asarray(Image.open(wd+m+'.color.png').convert('RGB'));S=len(t)
rs=np.random.RandomState(0);a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);k=rs.choice(len(f),500000,p=a/a.sum());b=rs.dirichlet([1,1,1],len(k));p=(v[f[k]]*b[...,None]).sum(1);u=(uv[f[k]]*b[...,None]).sum(1);c=t[(u[:,1]*S).astype(int)%S,(u[:,0]*S).astype(int)%S]
Z=640;print(v.min(0).round(3),v.max(0).round(3),len(f));sk=json.load(open(wd+m+'.skel.json'))['pos']
def view(ax,ay,az,sg,x0,x1,y0,y1):
    W,H=int((x1-x0)*Z),int((y1-y0)*Z);im=np.full((H,W,3),255,np.uint8);o=np.argsort(p[:,az]*sg);X=((p[o,ax]-x0)*Z).astype(int);Y=((y1-p[o,ay])*Z).astype(int);q=(X>=0)&(X<W-1)&(Y>=0)&(Y<H-1)
    for dx in(0,1):
        for dy in(0,1):im[Y[q]+dy,X[q]+dx]=c[o][q]
    im=Image.fromarray(im);g=ImageDraw.Draw(im)
    for x in np.arange(np.ceil(x0*10),x1*10)/10:g.line([((x-x0)*Z,0),((x-x0)*Z,H)],fill=(0,160,220));g.text(((x-x0)*Z+2,0),'%.1f'%x,fill=(0,0,0))
    for y in np.arange(np.ceil(y0*10),y1*10)/10:g.line([(0,(y1-y)*Z),(W,(y1-y)*Z)],fill=(0,160,220));g.text((2,(y1-y)*Z),'%.1f'%y,fill=(0,0,0))
    for n,s in sk.items():
        if any(w in n for w in('Arm','Hand','Leg','Foot','Spine','Head','neck','Hips')):x,y=(s[ax]-x0)*Z,(y1-s[ay])*Z;g.ellipse([x-4,y-4,x+4,y+4],fill=(0,255,0),outline=(0,0,0))
    return im
I=[view(0,1,2,1,-.6,.62,0,1.62),view(2,1,0,1,-.4,.5,0,1.62),view(2,1,0,-1,-.4,.5,0,1.62)]
o=Image.new('RGB',(sum(i.width for i in I),I[0].height));x=0
for i in I:o.paste(i,(x,0));x+=i.width
o.save('/tmp/claude-0/s/332094435698/scratchpad/x.png')
