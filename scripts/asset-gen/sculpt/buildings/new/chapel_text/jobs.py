import json,os,re
B='/@fs'+os.environ['BWORK']+'/out'; H='/public/models/buildings/'
ext={}
for n in ('chapel','chapel2','chapel3'):
    t=open(f'out/{n}.log').read(); m=re.search(r'extent \[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)',t); ext[n]=[float(x) for x in m.groups()]
def it(n,s=''): x,y,z=ext[n]; return dict(url=f'{B}/{n}{s}.glb',w=3,d=4,fill=max(x/3,z/4),ground=.1/y)
def nog(d): return {**d}
h=lambda n:dict(url=H+n+'.glb',w=3,d=3,fill=.92)
N=('chapel','chapel2','chapel3')
J=[dict(name='game_scale',az=40,el=54,ppt=110,items=[it(n) for n in N]),dict(name='small',az=40,el=54,ppt=27,items=[h('house'),it('chapel'),h('house2'),it('chapel2'),h('house3'),it('chapel3'),h('house')]),dict(name='house',az=40,el=54,ppt=75,items=[h('house'),it('chapel'),h('house2'),it('chapel2'),h('house3'),it('chapel3')]),dict(name='lods',az=40,el=54,ppt=60,items=[it(n,s) for n in N for s in ('','.lod2')])]
sp=lambda n:{**it(n),'people':json.load(open(f'out/{n}.spots.json'))}
J.append(dict(name='spots',az=40,el=54,ppt=110,items=[sp(n) for n in N]))
json.dump(J,open('jobs.json','w')); print({n:round(max(v[0]/2.76,v[2]/3.68),3) for n,v in ext.items()})
