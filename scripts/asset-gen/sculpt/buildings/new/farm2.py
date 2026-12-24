"""farm level 2: farmhouse with stone ground floor, timber upper floor, tiled roof with cross gable, wooden trestle mill"""
import sys,time,os,json,numpy as np
from blib.parts import *
G=-.952                                                                # ground
def build(seed=7):
    b=B(seed); X0,X1,Z0,Z1=-.130,.660,-.20,.66; F1=-.585; E=-.235; zc=(Z0+Z1)/2; hz=(Z1-Z0)/2; ov=.07; Yr=E+hz; xc,hw,ZB=.165,.225,.725; Yc=E+hw
    # ---- stone ground floor
    i=.018; dw,dh=.20,.285; door=(xc-(X0+i),dw)
    ww=.13; wh=.155; wy=G+.215
    hole=lambda u,r,sp:dict(rounds=[(u,sp,r+.045)],holes=[(u-r-.045,u+r+.045,0,0)])
    r=dw/2; sp=G+dh-r; u=door[0]; S=dict(rounds=[(u,sp,r+.05)],holes=[(u-r-.05,u+r+.05,G,sp)])
    LX=X1-X0-2*i; LZ=Z1-Z0-2*i; wr=ww/2; ws=wy+wh/2-wr; w2=.532
    S['rounds'].append((w2,ws,wr+.045)); S['holes'].append((w2-wr-.045,w2+wr+.045,wy-wh/2,ws))
    eu=(.24,.60); EE=dict(rounds=[(q,ws,wr+.045) for q in eu],holes=[(q-wr-.045,q+wr+.045,wy-wh/2,ws) for q in eu])
    NN=dict(rounds=[(.55,sp,.085+.05),(.22,ws,wr+.045)],holes=[(.55-.135,.55+.135,G,sp),(.22-wr-.045,.22+wr+.045,wy-wh/2,ws)]); WW=dict(rounds=[(.55,ws,wr+.045)],holes=[(.55-wr-.045,.55+wr+.045,wy-wh/2,ws)])
    W=b.stone_base(X0+i,X1-i,Z0+i,Z1-i,G,F1,4,dict(S=S,E=EE,N=NN,W=WW))
    b.door(W['S'],u,G+.02,dw,dh-.02); b.arch(W['S'],u,sp,r,G,n=7,jambs=2); b.door(W['N'],.55,G+.02,.17,dh-.02); b.arch(W['N'],.55,sp,.085,G,n=7,jambs=2)
    for w,q in ((W['S'],w2),(W['E'],eu[0]),(W['E'],eu[1]),(W['N'],.22),(W['W'],.55)): b.window(w,q,wy,ww,wh,arch=True); b.arch(w,q,ws,wr,wy-wh/2,t=.042,n=5,jambs=1)
    # steps
    b.box((xc,G+.017,Z1+.075),(.27,.034,.13),'stone',ch=.01,jit=.004); b.box((xc+.01,G+.011,Z1+.14),(.33,.022,.07),'stone',ch=.007,jit=.004)
    # ---- timber floor
    pr=.022; sill=.05; T=.052
    for y,h in ((F1+sill/2,sill),(E-.022,.044)):
        for a,c in (((X0,Z1),(X1,Z1)),((X1,Z1),(X1,Z0)),((X1,Z0),(X0,Z0)),((X0,Z0),(X0,Z1))):
            d=N(np.array([c[0]-a[0],0,c[1]-a[1]])); o=np.cross(Y,d)*-1; o=np.array([-d[2],0,d[0]])*-1; big=y<E-.1; e=.03 if big else .0
            b.beam(np.array([a[0],y,a[1]])+o*(pr-.02)-d*e,np.array([c[0],y,c[1]])+o*(pr-.02)+d*e,.05,h,mat='board' if big else 'beam',capch=.006 if big else 0,group='frame')
    P=dict(S=Wall((X0,0,Z1),(1,0,0)),E=Wall((X1,0,Z1),(0,0,-1)),N=Wall((X1,0,Z0),(-1,0,0)),W=Wall((X0,0,Z0),(0,0,1))); lx,lz=X1-X0,Z1-Z0; v0,v1=F1+sill,E-.044
    for n,w in P.items(): L=lx if n in 'SN' else lz; b.slab(w,[[0,F1],[L,F1],[L,E],[0,E]],-.03,0,'plaster',group='plaster')
    for x in (X0,X1):
        for z in (Z0,Z1): sx=1 if x==X1 else -1; sz=1 if z==Z1 else -1; b.beam((x+sx*(pr-.026),v0-.004,z+sz*(pr-.026)),(x+sx*(pr-.026),v1+.004,z+sz*(pr-.026)),.062,.062,up=(1,0,0),mat='beam',mid=False,group='frame')
    post=lambda w,u,t=.036:b.strip(w,(u,v0-.004),(u,v1+.004),t,pr-.004,group='frame'); brace=lambda w,a,c,t=.03:b.strip(w,a,c,t,pr-.009,group='frame')
    vm=(v0+v1)/2+.002; wa,wb=.095,.125
    # south: bay in the middle, window on the right
    bx0,bx1=xc-hw-X0,xc+hw-X0; b.window(P['S'],.642,vm,wa*.86,wb,box=True)
    # east gable side: two windows, posts, braces
    for q in (.225,.635): b.window(P['E'],q,vm,wa,wb,box=q<.3)
    post(P['E'],lz/2); brace(P['E'],(.03,v0+.0),(.095,v1)); brace(P['E'],(lz-.03,v0),(lz-.095,v1))
    b.window(P['N'],.25,vm,wa,wb); b.window(P['N'],.60,vm,wa,wb); post(P['N'],.425); post(P['N'],.11); post(P['N'],.74); b.window(P['W'],.55,vm,wa,wb); post(P['W'],.36); brace(P['W'],(.03,v0),(.15,v1)); brace(P['W'],(.33,v0),(.21,v1)); post(P['W'],lz-.11)
    # ---- gable triangles
    for n,z0 in (('E',0),('W',0)):
        w=P[n]; b.slab(w,[[0,E-.01],[lz,E-.01],[hz,E+hz-.01]],-.03,0,'plaster',group='plaster'); b.window(w,hz,E+.145,.09,.105,shutters=False)
        post2=lambda u:b.strip(w,(u,E-.004),(u,E+hz-abs(u-hz)-.02),.034,pr-.004,group='frame'); post2(hz-.115); post2(hz+.115); b.strip(w,(hz-.165,E+.236),(hz+.165,E+.236),.034,pr-.002,group='frame')
        for sd in (-1,1): brace(w,(hz+sd*.315,E-.01),(hz+sd*.112,E+.125))
    # ---- bay over the door
    by=F1+.02; w=Wall((xc-hw,0,ZB),(1,0,0)); bw=2*hw; b.slab(w,[[0,by],[bw,by],[bw,E],[hw,E+hw-.01],[0,E]],-.12,0,'plaster',group='plaster')
    b.beam((xc-hw-.03,by+.006,ZB+pr-.026),(xc+hw+.03,by+.006,ZB+pr-.026),.052,.054,mat='board',capch=.006,group='frame'); b.beam((xc-hw-.01,E+.0,ZB+pr-.024),(xc+hw+.01,E+.0,ZB+pr-.024),.046,.04,mat='beam',group='frame')
    for sd in (-1,1):
        x=xc+sd*(hw-.004); b.beam((x,by+.03,ZB+pr-.026),(x,E-.018,ZB+pr-.026),.05,.05,up=(1,0,0),mat='beam',mid=False,group='frame'); b.beam((x,by+.006,Z1-.02),(x,by+.006,ZB+pr-.052),.046,.05,mat='board',mid=False,group='frame')
        b.beam((x-sd*.02,by-.105,Z1+.012),(x-sd*.02,by-.012,ZB-.004),.032,.034,mat='beam',mid=False,group='frame'); brace(w,(hw+sd*(hw-.03),by+.03),(hw+sd*(hw-.085),E-.02),.028)
        b.box((x-sd*.02,by-.12,Z1+.006),(.05,.04,.045),'stone',ch=.008)
    b.window(w,hw,(by+.032+E-.02)/2,.12,.13,box=True); b.window(w,hw,E+.085,.062,.066,shutters=False,sill=False); 
    for sd in (-1,1): b.strip(w,(hw+sd*.082,E-.0),(hw+sd*.145,E+.092),.026,pr-.009,group='frame')
    # ---- roof (pitch 45 degrees, main ridge along x, bay ridge along z)
    q=np.sqrt(.5); ov2=ov*1.4142; RX0,RX1=X0-.054,X1+.07; tl=hz/q; ZF=ZB+.068; zm=zc+(Yr-Yc)
    Sf=dict(O=(0,E,Z1),S=(1,0,0),T=(0,q,-q)); Sb=dict(O=(0,E,Z0),S=(-1,0,0),T=(0,q,q)); at=(Yc-E)/q
    k=b.tiles(**Sf,t1=tl-.012,rows=5,tw=.148,s0=RX0+.012,s1=RX1-.012,over=ov2,notch=(xc,at,q)); b.tiles(**Sb,t1=tl-.012,rows=5,tw=.148,s0=-RX1+.012,s1=-RX0-.012,over=ov2)
    tb=hw/q; zl=lambda sx:(1,)                                              # bay slopes: s runs along z
    for sd in (-1,1):
        O=np.array([xc+sd*hw,E,0]); T_=np.array([-sd*q,q,0]); S_=np.array([0,0,-sd*1.]); s0,s1=((-ZF+.012,-Z1+hw+.05) if sd>0 else (Z1-hw-.05,ZF-.012))
        # valley: z >= Z1 - (E..) i.e. height of the bay slope above the main slope
        zv=lambda t:Z1-t*q                                                    # z of the valley at slope position t
        cut=((1,-q),-Z1-.004) if sd>0 else ((-1,-q),-Z1-.004)
        cut=(((1.,-q),-Z1-.004+0) if sd>0 else ((-1.,-q),-Z1-.004)); b.tiles(O,S_,T_,t1=tb-.012,rows=3,tw=.14,s0=s0,s1=s1,over=ov2*.75,cuts=(cut,))
    # boards under the tiles
    dk=lambda O,S,T,poly,mat='deck':b.add(loft(b.mat(mat),O,np.array([np.cross(N(S),N(T)),N(S),N(T)]),[(-.022,np.asarray(poly,float)),(-.0005,np.asarray(poly,float))],0.,group='deck',dens=.22))
    e=.012; dk(**Sf,poly=[[RX0+e,-ov2+.012],[xc-hw-.0,-ov2+.012],[xc-hw,0],[xc,at],[xc,tl],[RX0+e,tl]]) if 0 else None
    dk(**Sf,poly=[[RX0+e,-ov2+.012],[RX1-e,-ov2+.012],[RX1-e,tl],[RX0+e,tl]]); dk(**Sb,poly=[[-RX1+e,-ov2+.012],[-RX0-e,-ov2+.012],[-RX0-e,tl],[-RX1+e,tl]])
    for sd in (-1,1):
        O=np.array([xc+sd*hw,E,0]); T_=np.array([-sd*q,q,0]); S_=np.array([0,0,-sd*1.]); o=-ov2*.75+.012; P4=[[-(ZF-e),o],[-Z1+o*q,o],[-Z1+tb*q,tb],[-(ZF-e),tb]]; P4=P4 if sd>0 else [[-x,y] for x,y in P4[::-1]]; dk(O,S_,T_,P4)
    n1=.030; b.ridge((RX0+.01,Yr+n1,zc),(RX1-.01,Yr+n1,zc),w=.050,h=.030,seg=.125); b.ridge((xc,Yc+n1-.004,ZF-.01),(xc,Yc+n1-.004,zm-.03),w=.044,h=.028,seg=.12)
    for x,o in ((RX0,-1),(RX1,1)):
        for z,sz in ((Z0,-1),(Z1,1)): b.barge((x,Yr+.004,zc),(x,E-ov-.002,z+sz*(ov+.002)),(o,0,0))
        b.knob((x-o*.002,Yr+.020,zc),(1,0,0),.104,.078)
    for sd in (-1,1): b.barge((xc,Yc+.004,ZF),(xc+sd*(hw+ov*.75),E-ov*.75,ZF),(0,0,1),w=.066,T=.036)
    b.knob((xc,Yc+.017,ZF-.002),(0,0,1),.092,.07)
    # ---- chimney, flag
    b.chimney((.52,E+.11,Z0+.215),.135,.47,6); fx=.13; b.flag((fx,Yr+.05,zc),.32,(.80,0,-.55),size=(.20,.135)); b.box((fx,Yr+.062,zc),(.05,.018,.105),'iron',ch=.004); 
    for sd in (-1,1): b.beam((fx,Yr+.068,zc+sd*.046),(fx,Yr+.012,zc+sd*.082),.045,.010,up=(0,q,sd*q),mat='iron',ch=.002,mid=False)
    mill(b); props(b); return b
def mill(b):
    piv=np.array([-.43,.405,-.32]); ax=N([.97,0,-.235]); F=frame(ax); sx=-F[1] if F[1][2]<0 else F[1]                # sx: across, towards +z
    C=lambda a,s,y:np.array([piv[0],0,piv[2]])+ax*a+sx*s+np.array([0,y,0]); top=.294; g=dict(group='mill')
    ca=-.240; hT,hB=(.020,.036),(.122,.215); legs=[(i,j) for i in (-1,1) for j in (-1,1)]; ba=ca+.0
    def leg(i,j,t): return C(ca,0,0)*[1,1,0]+[0,0,-.310]+np.array([1.,0,0])*(i*(hT[0]+(hB[0]-hT[0])*t)+.082*t)+np.array([0,0,1.])*j*(hT[1]+(hB[1]-hT[1])*t)+Y*(top+(G-top)*t)
    for i,j in legs: b.beam(leg(i,j,1.),leg(i,j,0),.072,.072,up=(1,0,0),mat='board',mid=False,taper=.84,**g); p=leg(i,j,1); b.box(p+[0,.025,0],(.10,.05,.10),'stone',ch=.012,R=np.array([ax,Y,np.cross(ax,Y)]),puff=.15)
    for t,h in ((.50,.034),(.76,.038)):
        for s in (0,1):
            for j in (-1,1):
                a,c=(leg(-1,j,t),leg(1,j,t)) if s==0 else (leg(j,-1,t),leg(j,1,t)); d=N(c-a)*.034; b.beam(a-d,c+d,.042,h+.008,mat='beam',capch=.004,mid=False,**g)
        for i,j in legs: p=leg(i,j,t); a=N(leg(i,j,0)-p); b.beam(p-a*.028,p+a*.028,.078-.012*(1-t),.078-.012*(1-t),up=ax,mat='iron',ch=.007,mid=False,wob=0,lod2=False,**g)
    for s in (0,1):                                                         # crossed braces
        for j in (-1,1):
            f=(lambda k,t:leg(k,j,t)) if s==0 else (lambda k,t:leg(j,k,t))
            b.beam(f(-1,.46),f(1,.20),.028,.032,mat='beam',mid=False,**g) if (s+j)%2 else b.beam(f(1,.46),f(-1,.20),.028,.032,mat='beam',mid=False,**g); b.beam(f(1,.95),f(-1,.79),.030,.034,mat='beam',mid=False,**g)
    # head: boarded box with a small tiled roof
    R=np.array([ax,Y,np.cross(ax,Y)]); a0,a1=ca-.064,ca+.058; hs=.078; y0,y1=.302,.425
    b.box(C(ca,0,y0+.012),(a1-a0+.020,.024,2*hs+.05),'board',R=R,ch=.005,**g); wl=[Wall(C(a1,hs,0),-sx),Wall(C(a0,-hs,0),sx),Wall(C(a1,-hs,0),-ax),Wall(C(a0,hs,0),ax)]
    for w,L,gb in zip(wl,(2*hs,2*hs,a1-a0,a1-a0),(1,1,0,0)):
        n=4 if gb else 3
        for i in range(n):
            u0,u1=L*i/n+.001,L*(i+1)/n-.001; tp=lambda u:y1+(hs-abs(u-hs))*.75 if gb else y1; q=[[u0,y0+.02],[u1,y0+.02],[u1,tp(u1)],[u0,tp(u0)]]; b.slab(w,q,-.012,b.u(0,.004),'grey',capch=.003,grain='v',**g)
    for sd in (-1,1):
        T_=N(-sx*sd*1.+Y*.75); S_=ax*(1 if sd<0 else -1)*1.; S_=np.cross(T_,np.cross(S_,T_)); o=np.cross(S_,T_); S_=S_ if o[1]>0 else -S_; O=C(ca,sd*hs,y1+.002); tl=hs*1.25; b.tiles(O,S_,T_,t1=tl,rows=2,s0=-.070,s1=.066,over=.034,tw=.052,th=.011,yaw=.01)
        d=(a1-a0)/2+.004; nn=np.cross(S_,T_); b.add(loft(b.mat('deck'),O,np.array([nn,S_,T_]),[(-.010,np.array([[-d,-.032],[d,-.032],[d,tl],[-d,tl]])),(-.0005,np.array([[-d,-.032],[d,-.032],[d,tl],[-d,tl]]))],group='deck',dens=.4))
    b.ridge(C(ca-.074,0,y1+hs*.75+.014),C(ca+.066,0,y1+hs*.75+.014),w=.026,h=.017,seg=.08,drop=.012)
    # the game's cut takes everything in front of x = -.56: a fixed bearing on the head, the turning shaft starts right before it
    b.add(loft(b.mat('iron'),piv,F,[(-.20,ngon(8,.043)),(-.146,ngon(8,.043))],0.,capch=(0,.008),group='mill'))
    with b.opts(move=True): b.add(loft(b.mat('board'),piv,F,[(-.131,ngon(8,.014)),(-.124,ngon(8,.030)),(-.02,ngon(8,.032))],round=True,group='hub'))
    b.sails(piv,ax,R=.606,w=.152,r0=.17)
def props(b):
    b.barrel((.684,G,.30),.052,.125) ; b.barrel((.682,G,.185),.050,.12)
    b.bale((-.36,G,.10),.25); b.bale((-.33,G,.235),-.12); b.bale((-.35,G+.085,.165),.10)
    b.sackp((-.075,G,.735),.047,.10); b.sackp((.0,G,.775),.043,.09,(.12,.1)); b.sackp((-.10,G,.80) if 0 else (-.165,G,.745),.045,.095,(-.15,.05))
    b.fence((.40,G,.80),(.725,G,.80),.115,3)
def lod2(P,S0,u0,S1,v1,u1,img,out,TX):
    """far level: parts without bevels; small stones, windows and chimney blocks become plain boxes painted with the fine model"""
    from blib import bake as K
    gone=('stone','arch','chim','win','door','core','leaf'); p=B(3); X0,X1,Z0,Z1=-.130,.660,-.20,.66; i=.012; F1=-.585; E=-.235; wy=G+.215
    p.box(((X0+X1)/2,(G+F1)/2,(Z0+Z1)/2),(X1-X0-2*i,F1-G,Z1-Z0-2*i),'stone',ch=0); c=(.52,E+.11,Z0+.215); p.box(np.array(c)+[0,.196,0],(.137,.392,.137),'stone',ch=0); p.box(np.array(c)+[0,.431,0],(.16,.078,.16),'stone',ch=0)
    seen={}
    for q in P:                                                             # one slab over every window
        if q.group=='win' and q.mat is WIN.glass and len(q.arr(1)[0]): a=q.arr(1); seen.setdefault(q.id,(a[0][-1],a[1][-1,0],a))
    for T,n,a in seen.values():
        if n@[0,0,0]>1 or a[0][...,1].max()<F1: continue
        V=a[0].reshape(-1,3); u=np.cross([0,1.,0],n); s=V@u; w=(s.max()-s.min())/2; h=np.ptp(V[:,1])/2; m=u*(s.max()+s.min())/2+Y*(V[:,1].max()+V[:,1].min())/2+n*(V@n).max(); k=.004; sh=w>.034 and V[:,1].max()<E; W_=Wall(m,u); ww=w*(2.25 if sh else 1.)+.03; p.slab(W_,[[-ww,-h-.02],[ww,-h-.02],[ww,h+.024],[-ww,h+.024]],-.01,.02,'stone')
    Q=p.parts
    for q in Q: q.dens=2.1
    SP=K.soup(Q,1); keep=v1&np.array([P[i].lod2 and P[i].group not in gone for i in S1['I']]); A1={k:S1[k][keep] for k in S1}; al={k:np.concatenate([A1[k],SP[k]+(len(P) if k=='I' else 0)]) for k in A1}; AP=P+Q
    for k,q in enumerate(Q): q.id=len(P)+k
    vis=K.visible(AP,al,G); vis[:len(A1['I'])]=True; isl,n=K.comps(AP,al,vis); T2=256; uv,_=K.atlas(AP,al,isl,n,T2,1); SS=4; X=T2*SS; v=np.where(uv.any((1,2)))[0]; v=v[[AP[i].like is None for i in al['I'][v]]]; I,W,D=K.raster(uv[v]*SS,X,SS*1.+.5); yy,xx=np.where(I>=0); f=v[I[yy,xx]]; w=W[yy,xx]; w=np.stack([1-w.sum(1),w[:,0],w[:,1]],1); w=np.clip(w,0,1); w/=w.sum(1,keepdims=True); na=len(A1['I']); own=f<na
    def samp(u): x=np.clip(u-.5,0,TX-1.001); a=x.astype(int); t=x-a; g=lambda i,j:img[a[:,1]+j,a[:,0]+i]; return (g(0,0)*(1-t[:,:1])+g(1,0)*t[:,:1])*(1-t[:,1:])+(g(0,1)*(1-t[:,:1])+g(1,1)*t[:,:1])*t[:,1:]
    c=np.zeros((len(f),3)); c[own]=samp(np.einsum('ij,ijk->ik',w[own],u1[keep][f[own]])); o=~own; Pp=np.einsum('ij,ijk->ik',w[o],al['P'][f[o]]); Nn=al['N'][f[o],0]; vv=np.where(u0.any((1,2)))[0]; sc=K.Scene(S0['P'][vv]); pr,a,b,far=sc.first(Pp+Nn*.045,-Nn,.12); mis=pr<0; tr=vv[np.maximum(pr,0)]; u=u0[tr]; cc=samp(u[:,0]*(1-a-b)[:,None]+u[:,1]*a[:,None]+u[:,2]*b[:,None]); cc[mis]=[95,80,66]; c[o]=cc; print('  far: rays missed',mis.mean().round(3))
    im=np.zeros((X,X,3),np.float32); cv=np.zeros((X,X),np.float32); im[yy,xx]=c; cv[yy,xx]=1; ds=lambda a:a.reshape((T2,SS,T2,SS)+a.shape[2:]).mean((1,3)); c1=ds(cv); im=K.fill(ds(im)/np.maximum(c1,1e-6)[...,None],c1>0); K.Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(out+'/farm2.lod2_color.png')
    K.write(out,'farm2.lod2',al,uv,T2,material='bauer2',node='farm2.lod2_uv',color=True,names=dict(color='farm2.lod2_baked_color'),q=90,chroma='4:4:4'); mv=np.array([p.move for p in AP]); json.dump(mv[al['I'][uv.any((1,2))]].astype(int).tolist(),open(out+'/farm2.lod2.mv','w'))
class WIN: glass=None
if __name__=='__main__':
    from blib import bake as K
    t=time.time(); q='quick' in sys.argv; b=build(); P=b.parts; WIN.glass=b.m['glass']; out='out'; os.makedirs(out,exist_ok=True); TX=1024; pad=2
    S0,S1=K.soup(P,0),K.soup(P,1,lambda p:p.lod1); v0=K.visible(P,S0,G); v1=K.visible(P,S1,G)
    for S,v in ((S0,v0),(S1,v1)): v|=np.isin(S['I'],[p.id for p in P if p.group in ('deck','core')])&(S['N'][:,0,1]>-.1)   # seen only through the joints
    first={}                                                                # copies share the texture: visible if one copy is
    src=np.array([p.id if p.like is None else p.like for p in P])
    for S,v in ((S0,v0),(S1,v1)):
        cnt=np.zeros(len(P),int); idx=np.empty(len(v),int)
        for t_,i in enumerate(S['I']): idx[t_]=cnt[i]; cnt[i]+=1
        key=src[S['I']]*10000+idx; d=set(key[v]); sh=np.array([P[i].move for i in S['I']]); v|=np.isin(key,list(d))&sh
    print('parts',len(P),'triangles',len(v0),v0.sum(),'lod1',len(v1),v1.sum(),round(time.time()-t,1))
    import collections; c=collections.Counter(); [c.update({P[i].group:1}) for i in S0['I'][v0]]; print(c)
    isl,n=K.comps(P,S0,v0); u0,u1=K.atlas(P,S0,isl,n,TX,pad,(S1,v1)); 
    img=K.bake(P,S0,u0,G,TX,SS=1 if q else 2,rays=(8,14) if q else (20,36),out=out,name='farm2'); K.write(out,'farm2',S0,u0,TX,material='bauer2',node='Mesh_0',q=90,qn=88,chroma='4:4:4',color=True,normal=True,names=dict(color='Image_0',normal='normal')); K.write(out,'farm2.lod1',S1,u1,TX,material='bauer2',node='Mesh_0')
    B0=lambda S,v:S['P'][v].reshape(-1,3); print('bbox',B0(S0,v0).min(0).round(3),B0(S0,v0).max(0).round(3)); mv=np.array([p.move for p in P])
    json.dump(mv[S0['I'][u0.any((1,2))]].astype(int).tolist(),open(out+'/farm2.mv','w')); json.dump(mv[S1['I'][u1.any((1,2))]].astype(int).tolist(),open(out+'/farm2.lod1.mv','w'))
    lod2(P,S0,u0,S1,v1&u1.any((1,2)),u1,img,out,TX); print('total',round(time.time()-t,1))
