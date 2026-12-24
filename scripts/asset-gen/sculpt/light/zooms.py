import sys,json; import sheet as s
R=[dict(t='fist',clip='hammer',u=.35,az=-20,el=10,at=[-.27,1.5,0],span=.6),dict(t='armpit',clip='cheer',u=.1,az=20,el=10,at=[0,1.25,0],span=.9),dict(t='knees',clip='run',u=.45,az=60,el=10,at=[0,.45,0],span=1.),dict(t='crate',clip='carry',u=.3,az=25,el=30,at=[0,.85,.15],span=.8),
 dict(t='neck',clip='hammer',u=.7,az=160,el=20,at=[0,1.25,0],span=.7),dict(t='left hand',clip='walk',u=.3,az=80,el=10,at=[0,.75,0],span=.7),dict(t='lying',clip='die',u=1,az=60,el=35,at=[0,.2,-.2],span=1.7)]
k=sys.argv[2].split(',') if len(sys.argv)>2 else None
s.grid(sys.argv[1],[r for r in R if not k or r['t'] in k],['master','near','far'],460,430)
