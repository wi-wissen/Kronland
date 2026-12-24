import json; B='/@fs$BWORK/out/'; m={n:json.load(open(f'out/{n}.meta.json')) for n in('bank1','bank2')}
it=lambda n,l='':dict(url=B+n+l+'.glb',w=3,d=3,**m[n]); h=lambda n:dict(url=f'/public/models/buildings/{n}.glb',w=3,d=3,fill=.92)
J=[dict(name='game_scale',ppt=110,items=[it('bank1'),it('bank2')]),dict(name='small',ppt=27,items=[h('house'),it('bank1'),h('house2'),it('bank2'),h('house3')]),dict(name='row_house',ppt=75,items=[h('house'),it('bank1'),h('house2'),it('bank2')]),dict(name='lods',ppt=60,items=[it('bank1'),it('bank1','.lod1'),it('bank1','.lod2'),it('bank2'),it('bank2','.lod1'),it('bank2','.lod2')]),dict(name='spots',ppt=110,items=[dict(it(n),extra=B+n+'.men.glb') for n in m])]
json.dump([dict(az=40,el=54,**j) for j in J],open('jobs.json','w'))
