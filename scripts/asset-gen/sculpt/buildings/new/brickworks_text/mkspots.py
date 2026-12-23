import json,os
B=os.environ['B'] if 'B' in os.environ else '/@fs'+os.environ['BWORK']+'/out'
it=[dict(url=f'{B}/{n}.glb',w=3,d=3,fill=.92,ground=g,mark=False,men=json.load(open(f'out/{n}.spots.json'))) for n,g in (('brickworks',.038),('brickworks2',.018))]
json.dump([dict(name='spots',az=40,el=54,ppt=150,items=it),dict(name='spots_low',az=75,el=35,ppt=130,items=it)],open('spots.json','w'))
