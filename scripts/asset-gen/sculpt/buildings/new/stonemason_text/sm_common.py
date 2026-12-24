import sys,json,numpy as np
from blib.mason import *
from blib import far,bake as K
SPOT={}
def finish(b,name,proxies,keep,spots):
    """export in tiles, footprint centred on the plot; writes the work places too"""
    G=-.1*U; S=K.soup(b.parts,0); v=S['P'].reshape(-1,3)/U; lo,hi=v.min(0),v.max(0); c=(lo+hi)/2; c[1]=0; print('TILES size',(hi-lo).round(3),'centre',c.round(3),'top',hi[1].round(3)); W=K.write
    def write(out,n,S,uv,TX,**m): W(out,n,dict(S,P=S['P']/U-c),uv,TX,**m)
    K.write=write; json.dump([dict(x=round(float(x-c[0]),3),z=round(float(z-c[2]),3),y=0,yaw=round(float(a),3),clip=k,what=w) for x,z,a,k,w in spots],open(f'out/{name}.spots.json','w'),indent=1)
    far.export(b,G,name,name,proxies,keep,quick='quick' in sys.argv,low=.0)
