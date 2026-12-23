"""which parts stick out furthest (tiles)"""
import sys,importlib; from blib.archkit import *
m=importlib.import_module(sys.argv[1]); b=getattr(m,'build2' if sys.argv[1]=='archery2' else 'build')()
R=[(q.group,q.arr(1)[0].reshape(-1,3)/U) for q in b.parts if len(q.arr(1)[0])]
for ax in (0,2,1):
    for f,s in ((np.min,1),(np.max,-1)): print('xyz'[ax],[(g,round(float(v),2)) for v,g in sorted(((f(V[:,ax]),g) for g,V in R),key=lambda t:s*t[0])[:5]])
