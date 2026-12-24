"""stride.py master.glb   ground speed of walk/run at figure height 1, from the lowest boot corners only (values for "stride" in the manifest are at file scale)"""
import sys,numpy as np,glb,bones
f=glb.Figure(sys.argv[1]); D=bones.dense(f.Jt,f.W,len(f.names)); H=np.ptp(bones.posed(f.world()@f.ibm,f.P,D)[0][:,1])
print('height',round(H,3))
foot=[i for i,n in enumerate(f.names) if any(k in n.lower() for k in('foot','toe','ball'))]; m=D[:,foot].sum(1)>.6
for c in('walk','run'):
    n=48; T=f.duration(c); t=np.linspace(0,T,n,endpoint=False); X=bones.posed(f.world(c,t)@f.ibm,f.P[m],D[m]); v=[]
    for i in range(n-1):
        low=(X[i][:,1]<X[i][:,1].min()+.012*H); d=(X[i+1]-X[i])[low]; v.append(np.hypot(d[:,0],d[:,2]).mean()*n/T)
    print(c,'median',round(np.median(v),3),'quartiles',np.percentile(v,[25,75]).round(3))
