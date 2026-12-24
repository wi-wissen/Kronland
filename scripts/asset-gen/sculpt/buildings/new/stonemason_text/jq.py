import json,os
B='/@fs$BWORK/out/'; H='/public/models/buildings/'
G={'stonemason':.1/2.6,'stonemason2':.1/4.1}
S=lambda n,**k:dict(url=B+n+'.glb',w=3,d=3,fill=.92,ground=G[n.split('.')[0]],plain=1,**k); h=lambda n:dict(url=H+n+'.glb',w=3,d=3,fill=.92,plain=1)
a,b='stonemason','stonemason2'; sp=lambda n:json.load(open(f'out/{n}.spots.json'))
J=lambda n,p,*i:dict(name=n,az=40,el=54,ppt=p,items=list(i))
json.dump([J('game_scale',110,S(a),S(b)),J('small',27,h('house'),S(a),h('house2'),S(b),h('house3')),J('spots',110,S(a,spots=sp(a)),S(b,spots=sp(b))),J('row_house',75,h('house'),S(a),h('house2'),S(b)),J('lods',60,S(a),S(a+'.lod1') if 0 else S(a+'.lod2'),S(b),S(b+'.lod2'))],open('q.json','w'))
