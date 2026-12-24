"""check.py: does the moving smith cut into the building at his work places? python check.py (all tiles)"""
import json,sys,numpy as np,smithy as a,smithy2 as b2; from scipy.spatial import ConvexHull,cKDTree; from pose import *
k=.81/1.52563191; own=np.isin(main,['anvil','block','workpiece','crate']); P={}
for c,T in(('hammer',np.arange(0,43)/30),('idle',np.arange(0,236,12)/30)): P[c]=[pose(c,t)*k for t in T]
for n,m in(('smithy',a),('smithy2',b2)):
    B=m.build(); H=[]
    for p in B.parts:
        v=p.arr(1)[0].reshape(-1,3)
        if len(v): v=np.unique(((v-[m.DX,0,m.DZ])*m.K).round(5),axis=0); H.append((p,v))
    for s in json.load(open('final/%s.spots.json'%n)):
        c,z=np.cos(s['yaw']),np.sin(s['yaw']); R=np.array([[c,0,z],[0,1,0],[-z,0,c]]); o=np.array([s['x'],0,s['z']]); Q=[(q@R.T+o) for q in P[s['clip']]]; res={}; A=np.concatenate(Q); f=np.repeat(np.arange(len(Q)),len(main)); mn=np.tile(main,len(Q)); ok=~np.tile(own,len(Q)); A,f,mn=A[ok],f[ok],mn[ok]
        near=np.full(3,9.); 
        for p,v in H:
            lo,hi=v.min(0)-.05,v.max(0)+.05; w=((A>lo)&(A<hi)).all(1)
            if not w.any(): continue
            try: h=ConvexHull(v,qhull_options='QJ')
            except Exception: continue
            d=(A[w]@h.equations[:,:3].T+h.equations[:,3]).max(1); fw,mw=f[w],mn[w]
            for g in ('body','hammer','tongs'):
                q=~np.isin(mw,('hammer','tongs')) if g=='body' else mw==g
                if q.any(): i=np.where(q)[0][d[q].argmin()]; key=(g,p.group); r=(round(float(d[i]),3),str(mw[i]),int(fw[i]),p.id); res[key]=min(res.get(key,(9,)),r)
        print(n,s['what'],{ '%s-%s'%x:y for x,y in sorted(res.items()) if y[0]<.035})
