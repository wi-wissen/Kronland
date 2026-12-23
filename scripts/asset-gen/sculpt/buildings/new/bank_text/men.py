"""grey stand-in people on the work places, only for the check picture"""
import json; from bankgeo import *
for n in ('bank1','bank2'):
    b=B(1); m=b.m['stone']
    for s in json.load(open(f'out/{n}.spots.json')):
        c=A(s['x'],s['y'],s['z']); f=A(np.sin(s['yaw']),0,np.cos(s['yaw'])); u=np.cross(Y,f); F=frame(Y,f)
        for y0,y1,w,d in ((0,.28,.24,.16),(.28,.56,.34,.20)): b.add(loft(m,c,np.array([Y,f,u]),[(y0,rect(d,w)),(y1,rect(d,w))],.02))
        b.add(loft(m,c,F,[(.57,ngon(8,.08)),(.62,ngon(8,.12)),(.74,ngon(8,.12)),(.81,ngon(8,.06))],round=True))
        for sd in (-1,1): b.beam(c+Y*.48+u*sd*.14,c+Y*.40+u*sd*.10+f*.30,.07,.07,mid=False)
    S=BK.soup(b.parts,0); v=np.concatenate([S['P'].reshape(-1,3).astype('<f4').ravel(),S['N'].reshape(-1,3).astype('<f4').ravel(),S['U'].reshape(-1,2).astype('<f4').ravel()]); open(f'out/{n}.men.bin','wb').write(v.tobytes()); json.dump(dict(n=len(S['P'])*3,material='x',node='x'),open(f'out/{n}.men.json','w'))
