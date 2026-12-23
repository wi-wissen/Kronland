"""clips of a figure: the shared ones by name, own ones as functions f(p,t). See STANDARD and ANLEITUNG.md."""
import time,json,os,pickle,numpy as np
from multiprocessing import get_context
from .rig import *
from . import motion as MO, asm
from .cloth import Strand
from .collide import Body
from .figure import PROCS
# clip -> settings for motion.play; a figure overrides single values with F.clips['walk']=dict(...)
STANDARD=dict(idle=dict(lib='idle',loop=1.,amount=.4,grip=(.45,.45),press=22.),walk=dict(lib='walk',speed='walk',thr=.03,loop=0,grip=(.45,.45),press=22.),run=dict(lib='run',speed='run',hip_dy=-8.,grip=(1.,1.)),cheer=dict(lib='cheer',grip=(1.,1.)),
 attack=dict(lib='attack',grip=(1.,.8),hang='blade',loop=.25,thr=.02),die=dict(lib='die',grip=(.3,.3),lie=True,loops=False,loop=0,plantfeet=False),carry=dict(lib='walk',speed='walk',thr=.03,loop=0,amount=.8,grip=(.6,.6)))
def make(rig,body,name,spec):
    if callable(spec): ps,info=spec(rig,body); return ps,info
    s=dict(STANDARD.get(name,{})); s.update(spec or {}); own=s.pop('own',None); fin=s.pop('after',None)
    if own: ps,info=MO.own(rig,own,s.pop('frames'),s.pop('loops',True),name,s.pop('grip',(1.,1.)))
    else:
        lib=s.pop('lib',name); sp=s.pop('speed',0.); r=MO.load(lib)[0]; k=MO.feet(rig,r,*MO.load(lib)[1:3],0)[1]; sp=dict(walk=MO.WALK_SPEED,run=MO.RUN_SPEED).get(sp,0)*k if isinstance(sp,str) else sp; ps,info=MO.play(rig,body,lib,speed=sp,clip=name,**s)
    if fin: fin(rig,ps)
    return ps,info
def tracks(rig,ps):
    n=len(ps); R=np.array([p.R for p in ps]); P=np.array([p.P for p in ps]); S=np.array([p.S for p in ps]); Q=np.zeros((n,rig.NB,4)); T_=np.zeros((n,rig.NB,3))
    for b in range(rig.NB):
        a=rig.BA[b]; Ra=R[:,a] if a>=0 else np.tile(np.eye(3),(n,1,1)); Pa=P[:,a] if a>=0 else 0.; Q[:,b]=Rot.from_matrix(np.einsum('tji,tjk->tik',Ra,R[:,b])).as_quat(); T_[:,b]=np.einsum('tji,tj->ti',Ra,P[:,b]-Pa)*K
        for t in range(1,n):
            if Q[t,b]@Q[t-1,b]<0: Q[t,b]*=-1
    return np.arange(n)/30.,Q,T_,np.repeat(S[:,:,None],3,2)
_G=None
def job(name):
    F,w,rig,body=_G; t=time.time(); ps,info=make(rig,body,name,F.clips.get(name)); t1=time.time(); note=dict(info['note']); note['reach_miss_px']=round(max(p.miss for p in ps),1); note['speed_px_per_frame']=round(float(ps[0].speed),2)
    for c in F.cloth: note['cloth_'+c.name]=c.drape(rig,body,ps,ground=c.margin+4. if isinstance(c,Strand) else 4.); note['pushed_'+c.name]=c.clear(rig,body,ps)
    c={s:[bool(v) for v in info['info'][s][0]] for s in 'RL'} if info.get('info') else None
    pickle.dump(tracks(rig,ps),open(f'{w}/clip_{name}.pkl','wb')); json.dump(dict(note=note,contact=c,speed=float(ps[0].speed),loops=bool(ps[0].loops),frames=len(ps)-1),open(f'{w}/clip_{name}.json','w'),default=str); return name,note,f'motion {t1-t:.0f} s, cloth {time.time()-t1:.0f} s'
def run(F,w,names=()):
    global _G; import numba; t=time.time(); M=asm.assemble(F,w); rig=Rig(F,M); numba.set_num_threads(1); cf=w+'/collider.npz'
    if os.path.exists(cf) and os.path.getmtime(cf)<max(os.path.getmtime(w+'/low.npz'),os.path.getmtime(os.path.join(F.dir,'figure.py'))): os.remove(cf)
    body=Body(rig,cf); print('skeleton',rig.NB,'bones, collision body',round(time.time()-t,1),'s',flush=True); bad=[n for n in names if n not in F.clips]; assert not bad,f'unknown clips {bad}'; todo=list(names) or list(F.clips); _G=(F,w,rig,body); order={n:-dict(idle=235,cheer=207,walk=125,die=90,attack=45).get(n,40) for n in todo}
    with get_context('fork').Pool(PROCS) as p:
        for r in p.imap_unordered(job,sorted(todo,key=order.get),1): print(' ',*r,flush=True)
    C={n:pickle.load(open(f'{w}/clip_{n}.pkl','rb')) for n in F.clips if os.path.exists(f'{w}/clip_{n}.pkl')}; old=[n for n,c in C.items() if c[1].shape[1]!=rig.NB]; [C.pop(n) for n in old]; print('left out, made for another skeleton, run rig again:',old) if old else None; asm.write(f'{w}/{F.name}.glb',M,w,dict(names=rig.BN,parent=list(rig.BA),pos=rig.BP*K,J=rig.J,W=rig.w),C,name=F.name); print('rig done',round(time.time()-t,1),'s')
