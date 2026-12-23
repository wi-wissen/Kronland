"""writes final/<name>.spots.json from the constants of the building scripts (tiles from the plot centre)"""
import json,numpy as np,smithy as a,smithy2 as b
def w(m,n,L): json.dump([dict(x=round((x-m.DX)*m.K,3),z=round((z-m.DZ)*m.K,3),y=0,yaw=round((y+np.pi)%(2*np.pi)-np.pi,3),clip=c,what=t) for (x,z,y),c,t in L],open('final/%s.spots.json'%n,'w'),indent=1)
w(a,'smithy',[(a.SM,'hammer','anvil: hammers glowing iron'),(a.EM,'idle','bowl of embers: tends the fire')])
w(b,'smithy2',[(b.SA,'hammer','first anvil: hammers glowing iron'),(b.SB_,'hammer','second anvil: hammers glowing iron'),(b.SP,'idle','great bellows: works the handle')])
