"""export of one level: everything is built in model units, files are written in tiles round the plot centre"""
import sys,json; from bankgeo import *; from blib import far
DROP=('stone','pier','core','frame','nail','iron','arch','door','win','blk','hoop','lcol','counter','canopy','scales','table','band')
def finish(name,b,px):
    S=BK.soup(b.parts,0); V=S['P'].reshape(-1,3)/KU; lo,hi=V.min(0),V.max(0); o=(lo+hi)/2*[1,0,1]; BK.UNIT.update(k=KU,off=o*KU); print(name,'size',(hi-lo).round(3),'fill',round(max((hi-lo)[[0,2]])/3,4),'ground',round(-lo[1]/(hi-lo)[1],5),'top',round(hi[1],2))
    for s in b.spots: s['x']-=o[0]; s['z']-=o[2]
    json.dump([{k:(round(float(v),3) if not isinstance(v,str) else v) for k,v in s.items()} for s in b.spots],open(f'out/{name}.spots.json','w'),indent=1)
    json.dump(dict(fill=max((hi-lo)[[0,2]])/3,ground=-lo[1]/(hi-lo)[1]),open(f'out/{name}.meta.json','w')); far.export(b,G*KU,name,name,px.parts,lambda q:q.group not in DROP,quick='quick' in sys.argv,low=.0)
def solid(p,c,y0,y1,h0,h1): sq=lambda h:[T(c[0]+a*h,c[1]+d*h) for a,d in ((-1,-1),(1,-1),(1,1),(-1,1))]; p.blk(sq(h0),sq(h1),y0*KU,y1*KU,'stone',cc=0.)
