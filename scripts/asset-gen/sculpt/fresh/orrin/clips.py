"""clips.py: the clips of the figure -> cache/clip_<name>.pkl -> orrin_new.glb   (CLIPS="run walk" for some only)"""
from rig import *
import library3 as L3, cloth, os, pickle
def two(a0,b0,a1,b1): return frame(a1,b1)@frame(a0,b0).T
RUNV=98.; WALKV=12.3
CL=dict(idle=235,walk=125,run=21,cheer=207,attack=45,die=89,talk=96); STR=dict(walk=WALKV*125,run=RUNV*21); INFO={}
F0L=n_(BP[ix['hand_L']]-BP[ix['forearm_L']]); REACH=GRIP-SDV*(-(B.SB))                # tip of the stick at rest
TIPL=-B.SB-SLIDE
def on_stick(p,tip,top,arm_pole=V3(.55,-.55,-.65)):
    """left hand holds the stick that runs from tip (ground) through top (fist)"""
    dr=n_(top-tip); G=tip+dr*TIPL; F=n_(G-p.pos('upperarm_L')+V3(0,-60,0))
    for _ in range(4):
        side=n_(F-dr*(F@dr)); Rh=two(SDV,F0L,dr,side); arm_ik(p,'L',Rh,GRIP,G,arm_pole,.8); F=n_(p.P[ix['hand_L']]-p.P[ix['forearm_L']])
def hands_idle(c):
    ps=[]; S=np.array([c['base'](i).pos('upperarm_L') for i in range(c['N'])]); m=S.mean(0); tip=V3(292,2,122)
    for i in range(c['N']):
        p=c['base'](i); U,F=c['dirs']['R'][i]; arm_dirs(p,'R',U,F,c['hand']('R','Right',i)); h=V3(334,600,192)+(S[i]-m)*[.45,0,.45]; on_stick(p,tip,h); ps.append(finish(p,None,.10))
    ps.append(ps[0]); return ps
def stick_walk(c):
    """tip and fist per frame: the stick is set down with the right foot, stands still on the ground, then swings forward"""
    N=c['N']; con=c['info']['R'][0]; runs=[]
    for a in [i for i in range(N) if con[i] and not con[i-1]]:
        l=[a]
        while con[(l[-1]+1)%N]: l.append(l[-1]+1)
        if len(l)>7: runs.append((a+1,l[-1]-3))
    z0=138.; T=np.zeros((N,3)); st=np.zeros(N,bool); ph=np.zeros(N)
    for j,(a,b) in enumerate(runs):
        a2,b2=runs[(j+1)%len(runs)]; a2+=N if j==len(runs)-1 else 0; b2+=N if j==len(runs)-1 else 0; h=WALKV*(b-a)/2; h2=WALKV*(b2-a2)/2
        for f in range(a,b+1): T[f%N]=[0,2,z0+h-WALKV*(f-a)]; st[f%N]=True; ph[f%N]=.5*(f-a)/(b-a)
        n=a2-b
        for f in range(b+1,a2): u=(f-b)/n; q=(2*u**3-3*u*u+1)*(z0-h)+(u**3-2*u*u+u)*(-WALKV*n*.5)+(-2*u**3+3*u*u)*(z0+h2)+(u**3-u*u)*(-WALKV*n*.5); T[f%N]=[0,2+46*np.sin(np.pi*u)**1.2,q]; ph[f%N]=.5+.5*u
    return T,st,ph,runs
def hands_walk(c):
    T,st,ph,runs=stick_walk(c); N=c['N']; S=np.array([c['base'](i).pos('upperarm_L') for i in range(N)]); sx=S[:,0]-S[:,0].mean(); ps=[]; hz=S[:,2].mean()+212+gaussian_filter1d(T[:,2]-138,3.,mode='wrap')*.36; miss=[]
    lift=gaussian_filter1d(T[:,1],1.5,mode='wrap')*.55; top=np.c_[336+sx*.4,np.full(N,600.)+lift,hz]; T[:,0]=300+gaussian_filter1d(sx,2.,mode='wrap')*0
    for i in range(N):
        p=c['base'](i); U,F=c['dirs']['R'][i]; arm_dirs(p,'R',U,F,c['hand']('R','Right',i)); on_stick(p,T[i],top[i]); ps.append(finish(p,None,.18))
    INFO['stick']=(T,st,runs); ps.append(ps[0]); return ps
# ------------------------------------------------ skinning, feather, falling
def skinned(M,J,w,ps):
    p=M['p']/K; R=np.array(ps.R)*ps.S[:,None,None]; o=np.zeros_like(p)
    for k in range(4): j=J[:,k]; o+=w[:,k:k+1]*(np.einsum('ijk,ik->ij',R[j],p-BP[j])+ps.P[j])
    return o
def feather(ps,loop=True):
    """the feather trails behind the head; it never goes through the ground"""
    N=len(ps)-1; H=[p.R[ix['head']] for p in ps]; idx=(lambda n:n%N) if loop else (lambda n:max(n,0)); C1,C2=[],[]
    for lag,g_,C in((2,.55,C1),(4,.9,C2)):
        for n in range(N+1): C.append(L3.slerp(H[n],H[idx(n-lag)],g_))
    if loop: C1[N]=C1[0];C2[N]=C2[0]
    m=len(HD.FP)//2; fl=np.array([[q[0],g(q[1]),q[2]] for q in HD.FP]); f1,f2=ix['feather1'],ix['feather2']; axr=n_(V3(.2,.1,-1)) ; prev=0.
    for n,p in enumerate(ps):
        if n==N and ps[N] is ps[0]: break
        base1,base2=C1[n],C2[n]; root=p.P[ix['head']]+H[n]@OFF[f1]
        for a in np.arange(0,150,6.):
            best=None
            for ax in([0,0,0],[1,0,0],[-1,0,0],[0,0,1],[0,0,-1]) if a else ([0,0,0],):
                Rw=axis(ax,a) if any(ax) else np.eye(3); R1=Rw@base1; R2=(axis(ax,a*.3) if any(ax) else np.eye(3))@Rw@base2; P2=root+R1@OFF[f2]; y=np.r_[(root+(fl[:m]-BP[f1])@R1.T)[4:,1],(P2+(fl[m:]-BP[f2])@R2.T)[:,1]].min()
                if best is None or y>best[0]: best=(y,R1,R2,P2)
            if best[0]>14 or root[1]<16: break
        p.R[f1],p.P[f1]=best[1],root; p.R[f2],p.P[f2]=best[2],best[3]
def fall():
    """the library fall on this body: belly, chest and head rest on the ground instead of sinking in"""
    M=asm.assemble(); J,w=weights(M); nm=np.array(asm.NAMES)[M['id']]; bw=np.zeros((len(nm),NB)); np.add.at(bw,(np.arange(len(nm))[:,None],J),w); tr=(1250-M['p'][:,1]/K<740)&(bw[:,[ix[n] for n in('hips','spine','chest','clavicle_R','clavicle_L','pouch','purse')]].sum(1)>.7); hd=np.isin(nm,('skin','lids','eye','ear','beard','brow','hair','brim','crown','band'))
    n=CL['die']+1; add=np.zeros((n,3)); fix=[np.eye(3)]*n; kw=dict(hipadd=add,headfix=fix)
    pick=lambda m:{k:(M[k][m] if k in('p','id') else M[k]) for k in('p','id')}; Mt,Mh=pick(tr),pick(hd); 
    fast=lambda mm,p,JJ,ww:skinned(mm,JJ,ww,p)
    import types; keep=L3.play
    def base_only(c): return [c['base'](i) for i in range(c['N'])]
    for it in range(3):
        ps,_=L3.play('die',loop=0,hands=base_only,hipadd=add,headfix=fix); lo=[]
        for p in ps: finish(p); lo.append(fast(Mt,p,J[tr],w[tr])[:,1].min())
        lo=np.array(lo); up=np.maximum(3-lo,0); up=np.maximum(gaussian_filter1d(maximum_filter1d(up,5),1.6,mode='nearest'),up); add=add+up[:,None]*[0,1,0]
    print('hip raised',add[:,1].max().round()); cand=[(a,b,axis(V3(0,0,1),a)@axis(V3(1,0,0),b)) for a in range(-60,61,10) for b in range(-60,61,10)]; ps,_=L3.play('die',loop=0,hands=base_only,hipadd=add,headfix=fix); Vh=M['p'][hd][::7]/K; C=np.zeros((n,len(cand)))
    for i,p in enumerate(ps):
        h=ix['head']; c=p.P[h]
        for j,(a,b,R) in enumerate(cand): y=c[1]+((Vh-BP[h])@(R@p.R[h]).T)[:,1].min(); C[i,j]=(a/40.)**2+(b/40.)**2+max(3-y,0)**2*.05
    pth=L3.seq(np.vstack([C,C[::-1]]),[(a,b) for a,b,_ in cand],1.,(12.,12.))[:n]; pth=gaussian_filter1d(pth.astype(float),1.5,axis=0,mode='nearest'); print('head turn at the end',pth[-1].round()); return add,[axis(V3(0,0,1),a)@axis(V3(1,0,0),b) for a,b in pth]
def blink(i,at,N):
    """0..1 closed: down in 2 frames, shut for 0.12 s, up in 3"""
    v=0.
    for a in at:
        d=(i-a+N/2)%N-N/2; v=max(v,ss(-2.6,0,d) if d<0 else 1. if d<3.6 else 1-ss(3.6,6.8,d))
    return float(v)
def bump(i,c,w,N): d=(i-c+N/2)%N-N/2; return float(np.exp(-(d/w)**2))
SYL=((4,2.6,.75),(10,2.2,1.),(16,2.4,.55),(21,2.,.85),(31,2.6,1.),(37,2.,.6),(42,2.2,.9),(48,2.6,.7),(60,2.8,1.),(66,2.,.65),(71,2.2,.95),(78,2.4,.5),(83,2.,.8))
def express(n,ps):
    """expressions; all of them run through the end of the loop without a jump"""
    N=len(ps)-1; w=2*np.pi/N
    for i,p in enumerate(ps):
        if i==N and ps[N] is ps[0]: break
        if n=='idle': f=dict(lid=blink(i,(47,61,168),N),brow=(1.1*np.sin(w*i)+.8*np.sin(3*w*i+1)-1.5*blink(i,(47,61,168),N),0),smile=.015+.01*np.sin(2*w*i),tilt=.5*np.sin(w*i+2),jaw=0)
        if n=='walk': f=dict(lid=blink(i,(72,),N),brow=(3.2+.8*np.sin(2*w*i),-2.),smile=.03,jaw=.008)
        if n=='run': f=dict(jaw=.062+.026*np.sin(w*i),lid=.14,brow=(-2.5+.8*np.sin(w*i),7.),smile=-.03)
        if n=='cheer': e=.62+.38*ss(4,40,i)*(1-ss(N-32,N-4,i)); f=dict(jaw=e*(.112+.018*np.sin(2*np.pi*i*round(N/9)/N)),lid=max(.30*e,blink(i,(103,),N)),brow=(9.5*e,-3*e),smile=.24*e,tilt=.8*np.sin(3*w*i))
        if n=='attack': h=ss(5,13,i)*(1-ss(26,40,i)); f=dict(jaw=.045+.095*ss(12,16,i)*(1-ss(22,30,i)),lid=.16+.06*h,brow=(-3.5-3.5*h,10+8*h),smile=-.05-.05*h)
        if n=='die': c=ss(46,66,i); f=dict(jaw=.03+.075*ss(2,10,i)*(1-.75*ss(50,75,i)),lid=max(c,.35*ss(4,14,i)),brow=(4*ss(2,10,i)*(1-c)-1.5*c,-13*ss(2,10,i)*(1-.8*c)),smile=-.05*ss(2,10,i)*(1-c))
        if n=='talk':
            j=max(a*bump(i,c,k,N) for c,k,a in SYL); f=dict(jaw=.012+.105*j,lid=blink(i,(26,),N),brow=(1.+5.5*bump(i,10,7,N)+4*bump(i,60,8,N)+2*bump(i,42,5,N),-2*bump(i,60,8,N)),smile=.03+.05*bump(i,86,10,N)+.03*bump(i,37,6,N)-.02*j,tilt=2.2*bump(i,33,9,N))
        face(p,**f)
def poses(n):
    if n=='run': ps,INFO[n]=L3.play('run',speed=RUNV,hip_dy=-8.,pw=4.,prefer=lambda i:V3(.16,.50,.85))
    if n=='walk': ps,INFO[n]=L3.play('walk',speed=WALKV,thr=.03,loop=0,press=16.,hands=hands_walk)
    if n=='idle': ps,INFO[n]=L3.play('idle',loop=1.,amount=.4,press=16.,hands=hands_idle)
    if n=='cheer': ps,INFO[n]=L3.play('cheer',pw=2.5,prefer=lambda i:n_(V3(-.45,.80,.12)))
    if n=='attack': ps,INFO[n]=L3.play('attack',bend=45,pw=4.,sm=.25,prefer='blade',shield=1)
    if n=='talk': ps,INFO[n]=L3.play('talk',loop=0,press=16.,hands=hands_idle)
    if n=='die': a,f=fall(); ps,INFO[n]=L3.play('die',loop=0,fist=.15,pw=2.,prefer=lambda i:V3(.2,.85,.35)*(1-ss(40,62,float(i)))+V3(.35,.06,.95)*ss(40,62,float(i)),hipadd=a,headfix=f)
    feather(ps,n!='die'); express(n,ps); return ps
def tracks(ps):
    T=len(ps); R=np.zeros((T,NB,4));Tr=np.zeros((T,NB,3));S=np.ones((T,NB,3))
    for t,p in enumerate(ps):
        for b in range(NB):
            a=BA[b]; Rp=p.R[a] if a>=0 else np.eye(3); Pp=p.P[a] if a>=0 else 0; R[t,b]=Rot.from_matrix(Rp.T@p.R[b]).as_quat(); Tr[t,b]=Rp.T@(p.P[b]-Pp)*K; S[t,b]=p.S[b]
            if t and R[t,b]@R[t-1,b]<0: R[t,b]*=-1
    return np.arange(T)/30.,R,Tr,S
CB=[ix[b] for b,_,_,_ in SHEET]
def clear(M,J,w,ps,loop=True,rounds=4):
    """last correction: move the cloth bones outwards until the skinned cloth itself (vertices and middles of the edges) clears legs and trousers"""
    nm=np.array(asm.NAMES)[M['id']]; f=M['f']; m=np.isin(nm,('coat','shirt','tails','sash'))&(1250-M['p'][:,1]/K>765); W=np.zeros((len(nm),NB)); np.add.at(W,(np.arange(len(nm))[:,None],J),w); fa=f[m[f].all(1)]; ed=np.unique(np.sort(np.vstack([fa[:,[0,1]],fa[:,[1,2]],fa[:,[2,0]]]),1),axis=0); ct=nm[ed[:,0]]=='coat'; rd=cloth.legs_d(Pose(),(M['p'][ed[:,0]]+M['p'][ed[:,1]])/2/K); ed=ed[rd>4]; ct=nm[ed[:,0]]=='coat'; MG=np.clip(cloth.legs_d(Pose(),(M['p'][ed[:,0]]+M['p'][ed[:,1]])/2/K)*.8,2,np.where(ct,13.,10.)); We=(W[ed[:,0]]+W[ed[:,1]])/2; We=We[:,CB]; s2=(We**2).sum(1); N=len(ps)-1; tot=0.
    for it in range(rounds):
        D=np.zeros((N+1,len(CB),3))
        for n in range(N+1):
            Y=skinned(M,J,w,ps[n]); X=(Y[ed[:,0]]+Y[ed[:,1]])/2; d=cloth.legs_d(ps[n],X); k=np.where((d<MG)&(s2>.03))[0]
            if len(k):
                g_=cloth.grad(ps[n],X[k]); fr=~ct[k]; g_[fr]=ps[n].R[1][:,2]; e=np.minimum(MG[k]-d[k],45); v=np.zeros((len(CB),3))
                for sw in range(8):
                    r=e-((We[k]@v)*g_).sum(1); j=r>0
                    if not j.any(): break
                    a=(We[k][j]/s2[k][j][:,None]); num=(a[:,:,None]*(g_[j]*r[j][:,None])[:,None,:]*We[k][j][:,:,None]).sum(0); den=We[k][j].sum(0)[:,None]+1e-6; v+=num/den
                D[n]=np.clip(v,-60,60)
        if loop: D[N]=D[0]
        D=gaussian_filter1d(maximum_filter1d(np.abs(D),3,axis=0,mode='wrap' if loop else 'nearest')*np.sign(gaussian_filter1d(D,1.,axis=0,mode='wrap' if loop else 'nearest')),.7,axis=0,mode='wrap' if loop else 'nearest') if it==0 else D; tot=max(tot,np.abs(D).max())
        for n in range(N+1):
            if n==N and ps[N] is ps[0]: break
            for j,b in enumerate(CB): ps[n].P[b]=ps[n].P[b]+D[n,j]
    if not loop:                                                                       # lying down: nothing of the light cloth below the ground
        v_=np.where(np.isin(nm,('shirt','tails','sash')))[0]; Wv=W[v_][:,CB]; v2=(Wv**2).sum(1); q=v2>.05; v_,Wv,v2=v_[q],Wv[q],v2[q]; G=np.zeros((N+1,len(CB)))
        for n in range(N+1):
            y=skinned(dict(p=M['p'][v_]),J[v_],w[v_],ps[n])[:,1]; e=np.minimum(np.maximum(3-y,0),90); u_=np.zeros(len(CB))
            for sw in range(14):
                r_=e-Wv@u_; j=r_>0
                if not j.any(): break
                a_=Wv[j]/v2[j][:,None]*r_[j][:,None]; u_+=(a_*Wv[j]).sum(0)/(Wv[j].sum(0)+1e-6)
            G[n]=u_
        G=np.maximum(gaussian_filter1d(G,1.5,axis=0,mode='nearest'),G)
        for n in range(N+1):
            for j,b in enumerate(CB): ps[n].P[b]=ps[n].P[b]+[0,G[n,j],0]
    return round(float(tot),1)
def bags(ps):
    """pouch and purse hang from the belt and lie on the coat tails: they swing out as far as the coat below them"""
    for n,q,c in(('pouch','R',1),('purse','L',2)):
        i=ix[n]; b=ix['cloth%s_1%d'%(q,c)]; h=ix['hips']; ang=[]
        for p in ps:
            H=p.R[h]; d0=n_(BP[b]-BP[i]); d1=n_(H.T@(p.P[b]-(p.P[h]+H@OFF[i]))); r=Rot.from_matrix(L3.swing(d0,d1)).as_rotvec(); ang.append(r)
        ang=np.array(ang)
        for t,p in enumerate(ps):
            if t==len(ps)-1 and ps[-1] is ps[0]: break
            p.R[i]=p.R[h]@Rot.from_rotvec(ang[t]*.85).as_matrix(); p.P[i]=p.P[h]+p.R[h]@OFF[i]
def measure(M,J,w,name,ps):
    import trimesh
    nm=np.array(asm.NAMES)[M['id']]; N=len(ps)-1; Y=[skinned(M,J,w,p) for p in ps]; r={}; so=nm=='sole'; x=M['p'][:,0]; f=M['f']; v=STR.get(name,0)/N; sl=[]
    if name!='die':
        for q,s in((-1,'R'),(1,'L')):
            c=INFO[name]['info'][s][0]; m=so&(x*q>0)&(M['p'][:,1]/K<6)
            for n in range(N):
                if c[n] and c[(n+1)%N]:
                    a,b=Y[n][m],Y[n+1][m]; k=(a[:,1]<2.5)&(b[:,1]<2.5)
                    if k.any(): d=(b-a)[k]; d[:,2]+=v; sl.append(np.linalg.norm(d[:,[0,2]],axis=1).max())
        r['foot slide mm/frame max']=round(max(sl)*K*1000,2)
    st=np.isin(nm,('stick','knob')); r['lowest mm: sole, stick, all']=[round(float(min(y[m][:,1].min() for y in Y)*K*1000),1) for m in(so,st,np.ones(len(nm),bool))]
    if name in('walk','idle','talk'):
        tp=nm=='knob'; t0=M['p']/K; tp=np.linalg.norm(t0-(GRIP+SDV*B.SB),axis=1)<20; Q=np.array([y[tp].mean(0) for y in Y]); c=INFO['stick'][1] if name=='walk' else np.ones(N,bool); d=[np.linalg.norm((Q[n+1]-Q[n]+[0,0,v])[[0,2]]) for n in range(N) if c[n] and c[(n+1)%N]]; r['stick slide mm/frame max']=round(max(d)*K*1000,2); r['stick set down']=len(INFO['stick'][2]) if name=='walk' else 1; r['share of time on ground']=round(float(c.mean()),2)
    m=np.isin(nm,('coat','shirt','tails','pockets'))&(1250-M['p'][:,1]/K>760); fa=f[m[f].all(1)]; lg=np.where(np.isin(nm,('pants','tcuff'))&(1250-M['p'][:,1]/K>860))[0][::2]; cnt=0;mx=0.
    for n in range(0,N+1,max(1,N//40)):                                         # leg points just outside the cloth
        c=(ps[n].P[ix['hips']]); dr=(Y[n][lg]-c); dr-=np.outer(dr@ps[n].R[1][:,1],ps[n].R[1][:,1]); dr/=np.linalg.norm(dr,axis=1,keepdims=True)+1e-9; t=trimesh.Trimesh(Y[n],fa,process=False); loc,ri,_=t.ray.intersects_location(Y[n][lg],-dr,multiple_hits=False)
        if len(ri): e=np.linalg.norm(loc-Y[n][lg][ri],axis=1); e=e[e<30]; cnt=max(cnt,len(e)); mx=max(mx,e.max(initial=0))
    r['leg points through the coat (max per frame, depth mm)']=(cnt,round(float(mx)*K*1000,1))
    sv=np.where(st)[0][::3]; bd=99.
    for n in range(N+1): bd=min(bd,float(L3.body_d(ps[n],Y[n][sv]).min()))
    r['stick to body and head mm min']=round(bd*K*1000,1)
    ed=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0); l0=np.linalg.norm(M['p'][ed[:,0]]-M['p'][ed[:,1]],axis=1)/K; w_=[0,'']
    for n in range(0,N+1,4):
        l=np.linalg.norm(Y[n][ed[:,0]]-Y[n][ed[:,1]],axis=1); k=(l-l0).argmax()
        if l[k]-l0[k]>w_[0]: w_=[round(float(l[k]-l0[k]),1),str(nm[ed[k,0]]),round(float(l0[k]),1),n]
    r['largest edge growth px (part, rest length, frame)']=w_; return r
def job(n):
    import time; t=time.time(); M=asm.assemble(); J,w=weights(M); ps=poses(n); lp=n!='die'; t1=time.time(); note=cloth.drape(ps,n,loop=lp); t2=time.time(); note['pushed']=clear(M,J,w,ps,lp); bags(ps); pickle.dump(tracks(ps),open('cache/clip_%s.pkl'%n,'wb')); r=measure(M,J,w,n,ps); i=INFO[n]['note']
    return n,'reach miss px %.1f'%max(p.miss for p in ps),note,r,dict(clear_search=round(float(i['stick_clear'].min())) if 'stick_clear' in i else None,arms_out={s:round(float(i[s][:,0].max())) for s in 'RL'},sec=[round(t1-t),round(t2-t1),round(time.time()-t2)])
def write_variant(path,M=None,J=None,w=None):
    """game models: own mesh, only the bones that carry something, same clips"""
    if M is None: M=asm.assemble(); J,w=weights(M)
    W=np.zeros((len(J),NB)); np.add.at(W,(np.arange(len(J))[:,None],J),w); use=W.max(0)>0; use[ix['hips']]=True; full=os.environ.get('FULLSKEL')
    if full: import json; use=np.array([n in json.load(open('cache/bones_near.json')) for n in BN])
    chain=lambda b:b if b<0 or use[b] else chain(BA[b]); keep=[b for b in range(NB) if use[b]]; new={b:i for i,b in enumerate(keep)}; par=[new.get(chain(BA[b]),-1) for b in keep]
    if VR.VAR=='near' : import json; json.dump([BN[b] for b in keep],open('cache/bones_near.json','w'))
    C={}
    for n in CL:
        if n=='talk' and VR.VAR=='far' and not full: continue
        t,R,T,S=pickle.load(open('cache/clip_%s.pkl'%n,'rb')); Rn=np.zeros((len(t),len(keep),4)); Tn=np.zeros((len(t),len(keep),3))
        for f in range(len(t)):
            GR=[None]*NB; GP=[None]*NB
            for b in range(NB): a=BA[b]; L=Rot.from_quat(R[f,b]).as_matrix(); GR[b]=GR[a]@L if a>=0 else L; GP[b]=GP[a]+GR[a]@T[f,b] if a>=0 else T[f,b]
            for i,b in enumerate(keep):
                a=keep[par[i]] if par[i]>=0 else -1; Ra=GR[a] if a>=0 else np.eye(3); q=Rot.from_matrix(Ra.T@GR[b]).as_quat(); Rn[f,i]=-q if f and q@Rn[f-1,i]<0 else q; Tn[f,i]=Ra.T@(GP[b]-(GP[a] if a>=0 else 0))
        C[n]=(t,Rn,Tn,S[:,keep])
    lut=np.array([new.get(b,0) for b in range(NB)]); asm.write(path,M,dict(names=[BN[b] for b in keep],parent=par,pos=BP[keep]*K,J=lut[J],W=w),C,maps=2); print(path,'bones',len(keep))
def write():
    M=asm.assemble(); J,w=weights(M); C={n:pickle.load(open('cache/clip_%s.pkl'%n,'rb')) for n in CL if os.path.exists('cache/clip_%s.pkl'%n)}; asm.write('orrin_new.glb',M,dict(names=BN,parent=BA,pos=BP*K,J=J,W=w),C)
if __name__=='__main__' and VR.VAR: write_variant('raw%s%s.glb'%(VR.X,'_full' if os.environ.get('FULLSKEL') else ''))
elif __name__=='__main__':
    from multiprocessing import Pool
    todo=os.environ.get('CLIPS','').split() or list(CL)
    if todo!=['none']:
        with Pool(2) as p:
            for r in p.imap_unordered(job,sorted(todo,key=lambda n:-CL[n]),1): print(*r,flush=True)
    write()
