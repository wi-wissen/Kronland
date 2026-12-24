import json
H='/public/models/buildings/'; B='/@fs$BWORK/out/'
c=lambda t=.967,**k:{**dict(az=40,el=54,ppt=110,x=0,y=.9,z=0,t=t),**k}; T=[.2,.6,.9,.967]
import numpy as np; sp=[json.load(open('final/%s.spots.json'%n)) for n in('smithy','smithy2')]
P=lambda s:dict(x=s['x']+.05,z=s['z']+.05,y=.42)
J=[dict(building='out/smithy.glb',spots='final/smithy.spots.json',W=900,H=760,cols=2,cams=[c(ppt=240,z=.2),c(ppt=230,az=0,el=20),c(ppt=230,az=220,el=35),c(ppt=230,az=300,el=30)],out='view/c1.png'),
 dict(building='out/smithy2.glb',spots='final/smithy2.spots.json',W=900,H=860,cols=2,cams=[c(ppt=220,y=1.1,z=.2),c(ppt=200,y=1.8,az=0,el=20),c(ppt=230,az=220,el=35,y=1.3),c(ppt=230,az=290,el=30,y=1.3)],out='view/c2.png'),
 dict(building='out/smithy2.glb',spots='final/smithy2.spots.json',only=0,W=800,H=640,cols=2,cams=[c(t,az=40,el=35,ppt=520,**P(sp[1][0])) for t in T],out='final/smith_at_work.png'),
 dict(building='out/smithy2.glb',spots='final/smithy2.spots.json',clip='hammer',off=.55,W=440,H=560,cols=1,cams=[c(.85,y=1.3)],out='view/g2.png'),
 dict(building='out/smithy.glb',spots='final/smithy.spots.json',clip='hammer',W=440,H=560,cols=1,cams=[c(.6,y=.8)],out='view/g1.png'),
 dict(building='out/smithy.glb',spots='final/smithy.spots.json',grey=1,W=700,H=780,cams=[c(ppt=180,y=.9)],out='view/p1.png'),
 dict(building='out/smithy2.glb',spots='final/smithy2.spots.json',grey=1,W=700,H=780,cams=[c(ppt=180,y=1.35)],out='view/p2.png'),
 *[dict(building='out/%s.glb'%n,spots=[],W=900,H=780,cols=2,cams=[c(ppt=q,y=y),c(ppt=q,y=y+.1,az=0,el=18),c(ppt=430,x=.35,z=.8,y=.45,el=38),c(ppt=q,az=90,el=25,y=y),c(ppt=q,az=180,el=22,y=y),c(ppt=q,az=220,el=40,y=y)],out='view/close%d.png'%i) for i,n,q,y in((1,'smithy',235,.8),(2,'smithy2',185,1.6))],
 dict(building='out/smithy2.glb',spots='final/smithy2.spots.json',off=.5,W=720,H=640,out='final/video',video=dict(sec=4.2,fps=30,cam=c(ppt=215,y=.55,x=.15,z=.45)))]
json.dump(J,open('sj.json','w'))
i=lambda u,**k:dict(url=u,w=3,d=3,fill=.92,**k); a,b=i(B+'smithy.glb',ground=.041),i(B+'smithy2.glb',ground=.024)
json.dump([dict(name='game_scale',az=40,el=54,ppt=110,items=[a,b]),dict(name='small',az=40,el=54,ppt=27,items=[i(H+'house.glb'),a,i(H+'house2.glb'),b,i(H+'house3.glb')]),dict(name='row75',az=40,el=54,ppt=90,items=[i(H+'house.glb'),a,i(H+'house2.glb'),b]),
 dict(name='lods',az=40,el=54,ppt=90,items=[i(B+n+l+'.glb',ground=g) for n,g in(('smithy',.041),('smithy2',.024)) for l in('.lod1','.lod2')])],open('jobs.json','w'))
