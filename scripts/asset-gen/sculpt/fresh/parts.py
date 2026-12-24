"""Part list of the smith modelled from his concept sheet (head in 4 units per sheet pixel, body in sheet pixels)."""
import numpy as np, head as H, headcol as C, body as B, bodycol as BC
from sdf import mesh
U=1.55/1183/4
# head parts: 4 units per px ; body parts: px. (name, sdf, colour, lo, hi, voxel, rough, spec, sss, scale)
# name, shape, colour, lo, hi, voxel, roughness, specular, scattering
PARTS=[('skin',H.skin,C.skin,(-420,260,-420),(420,1180,620),1,.52,.35,.15),
('neck',H.neck,C.skin,(-340,680,-400),(340,1430,320),2,.5,.4,.15),
('eye',H.eyeball,C.eye,(-260,480,110),(260,710,340),.8,.15,.22,0),
('ear',H.ear,C.ear,(-560,540,-330),(560,920,60),.8,.45,.4,.15),
('beard',H.beard,C.beard,(-400,560,-180),(400,1230,520),.9,.52,.35,0),
('brow',H.brow,C.brow,(-320,390,60),(320,560,520),.8,.52,.35,0),
('hair',H.hair,C.hair,(-400,280,-450),(400,960,300),1.2,.52,.35,0),
('cuff',H.cuff,C.cuff,(-460,120,-540),(460,860,560),1,.85,.04,0),
('dome',H.dome,C.dome,(-440,20,-560),(440,640,460),1.2,.85,.04,0)]
P=[(n,f,c,lo,hi,q*3.5,r,sp,s,'h') for n,f,c,lo,hi,q,r,sp,s in PARTS]
b=lambda n,f,c,lo,hi,q=1.1,r=.7,sp=.25,s=0:P.append((n,f,c,lo,hi,q,r,sp,s,'b'))
b('shirt',B.shirt,BC.shirt,(-350,310,-210),(350,680,160),1.4,.85,.1)
b('forearm',B.forearm,BC.forearm,(-370,430,-180),(370,745,0),1.4,.5,.35,.15)
b('gloves',B.gloves,BC.gloves,(-420,560,-190),(420,880,80),1.2,.55,.2)
b('handle',B.handle,BC.handle,(-500,740,-150),(-200,805,130),1.1,.55,.3)
b('hammer',B.hammer,BC.hammer,(-500,680,-30),(-350,865,130),1.1,.45,.3)
b('apron',B.apron,BC.apron,(-200,440,-10),(200,995,165),1.1,.6,.18)
b('pockets',B.pockets,BC.pockets,(-130,505,60),(130,900,175),1.0,.6,.18)
b('belt',B.beltf,BC.belt,(-170,635,-150),(170,715,165),1.1,.55,.3)
b('straps',B.straps,BC.straps,(-150,320,-80),(150,500,150),1.1,.6,.18)
b('buttons',B.buttons,BC.buttons,(-110,455,40),(110,486,150),.8,.35,.6)
b('scarf',B.scarf,BC.scarf,(-150,270,-165),(150,480,170),1.1,.85,.04)
b('pants',B.pants,BC.pants,(-210,645,-150),(210,1055,130),1.5,.9,.08)
b('tcuff',B.tcuff,BC.tcuff,(-225,995,-135),(225,1115,75),1.2,.8,.1)
b('boots',B.boots,BC.boots,(-265,1060,-135),(265,1232,130),1.2,.5,.25)
b('bstrap',B.bstrap,BC.bstrap,(-265,1085,-60),(265,1225,130),1.1,.5,.25)
b('sole',B.sole,BC.sole,(-270,1205,-140),(270,1256,135),1.2,.6,.18)
def toM(V,s):
    if s=='h': return np.stack([V[:,0]*U,(4800-V[:,1])*U,V[:,2]*U],1)
    return np.stack([V[:,0]*4*U,(1250-V[:,1])*4*U,V[:,2]*4*U],1)
def fromM(M,s):
    if s=='h': return np.stack([M[:,0]/U,4800-M[:,1]/U,M[:,2]/U],1)
    return np.stack([M[:,0]/U/4,1250-M[:,1]/U/4,M[:,2]/U/4],1)
