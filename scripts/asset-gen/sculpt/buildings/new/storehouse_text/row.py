import json,subprocess,struct
# ground share per model from the raw boxes
O="/@fs$BWORK/out/"
import numpy as np
def g(n): a=np.fromfile(f'out/{n}.bin','<f4'); k=json.load(open(f'out/{n}.json'))['n']; y=a[:k*3].reshape(-1,3)[:,1]; return round(float(-y.min()/np.ptp(y)),4)
def it(n): return dict(url=O+n+'.glb',w=3,d=3,fill=.92,ground=g(n))
import re,os
os.makedirs('final',exist_ok=True)
def spots(n):
    m=__import__(n); a=np.fromfile(f'out/{n}.bin','<f4'); k=json.load(open(f'out/{n}.json'))['n']; P=a[:k*3].reshape(-1,3); lo,hi=P.min(0),P.max(0); f=min(2.76/(hi-lo)[0],2.76/(hi-lo)[2]); q=[{**s,'x':round(float((s['x']*m.S-(lo+hi)[0]/2)*f),3),'z':round(float((s['z']*m.S-(lo+hi)[2]/2)*f),3),'y':0,'yaw':round(s['yaw'],3)} for s in m.SPOTS]
    json.dump(q,open(f'final/{n}.spots.json','w'),indent=1); print(n,'tiles per unit',f.round(3),'size',((hi-lo)*f).round(2),'above ground',round((hi[1])*f,2)); return q
def itp(n): return dict(it(n),people=spots(n))
H=lambda n:dict(url=f'/public/models/buildings/{n}.glb',w=3,d=3,fill=.92)
json.dump([dict(name='spots',az=40,el=54,ppt=150,items=[itp('storehouse'),itp('storehouse2')]),dict(name='game_scale',az=40,el=54,ppt=110,items=[it('storehouse'),it('storehouse2')]),dict(name='small',az=40,el=54,ppt=27,items=[H('house'),it('storehouse'),H('house2'),it('storehouse2'),H('house3')]),dict(name='lods',az=40,el=54,ppt=75,items=[it('storehouse'),it('storehouse.lod1'),it('storehouse.lod2'),it('storehouse2'),it('storehouse2.lod1'),it('storehouse2.lod2')])],open('jobs.json','w'))
