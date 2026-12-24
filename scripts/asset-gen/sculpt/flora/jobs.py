import json,sys
"""jobs.py name[,name] new|old view... -> job.json"""
H=dict(tree_oak=3.4,tree_beech=3.8,tree_birch=3.,tree_spruce=4.4,tree_pine=4.8,bush=.95); F=__import__('os').environ['FLORA']+'/out/'
U=lambda n,o:('/public/models/buildings/' if o else '/@fs'+F)+n+'.glb'
ht=lambda n:H[n.split('.')[0].replace('_winter','')]
it=lambda n,o=0:dict(url=U(n,o),**(dict(tex=U(n[:-5],o)) if n.endswith('.lod2') else {}),w=1.4 if 'bush' in n else 2.4,d=2.4,fill=1,height=ht(n)); house=dict(url=U('house2',1),w=3,d=3,fill=.92,ground=0)
def grove(name,ns,o=0,**k): return dict(name=name,grove=1,items=[it(n,o) for n in ns]+[dict(url=U('house2',1),house=1)],n=25,step=1.75,mix=len(ns)>1,az=40,el=54,w=1100,h=760,dist=30,**k)
def row(name,ns,az=40,el=54,ppt=60,o=0,h=True,gap=.3): return dict(name=name,items=[it(n,o) for n in ns]+([house] if h else []),az=az,el=el,ppt=ppt,gap=gap)
if __name__=='__main__': ns=sys.argv[1].split(','); json.dump([row('close',ns,40,38,170,h=False),row('side',ns,20,8,120,h=False),row('game',ns,40,54,34)]+[grove('g_'+n,[n]) for n in ns],open('job.json','w'))
