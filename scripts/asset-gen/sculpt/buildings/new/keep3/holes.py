"""rays from the camera hemisphere: share of first hits that strike the back of a face (holes, missing sides)"""
import sys,numpy as np; from blib import bake as K
for n in (sys.argv[1],sys.argv[1]+'.lod1',sys.argv[1]+'.lod2'):
    f=np.fromfile(f'out/{n}.bin','<f4'); k=len(f)//8; P=f[:3*k].reshape(-1,3,3).astype(float); V=f[3*k:6*k].reshape(-1,3,3).mean(1); nn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); print(n,'winding against normals',int(((nn*V).sum(1)<-1e-12).sum()),end=' ')
    sc=K.Scene(P); tot=bad=0; W=[]
    for az in range(0,360,30):
        for el in (12,30,54,75):
            a,e=np.radians(az),np.radians(el); d=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]); u=K.N(np.cross([0,1,0],d)); v=np.cross(d,u); g=np.linspace(-1.2,1.2,220); X,Y=np.meshgrid(g,g); O=X.reshape(-1,1)*u+Y.reshape(-1,1)*v+d*4; i,_,_,t=sc.first(O,np.repeat(-d[None],len(O),0)); h=i>=0; b=(K.N(nn[i[h]])@d)<-.02; tot+=h.sum(); bad+=b.sum(); W+=[*(O[h][b]-d*t[h][b][:,None])]
    W=np.array(W); print('back hits',bad,'of',tot, W[np.random.default_rng(1).permutation(len(W))[:12]].round(2).tolist() if len(W) else '')
