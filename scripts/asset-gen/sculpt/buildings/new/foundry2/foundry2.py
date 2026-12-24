"""foundry level 2: workshop with stone ground floor and half-timbered upper floor, hipped roof with a cross gable, two furnaces with round chimneys, casting pit with crane, cannon"""
import sys,time,os,json,numpy as np
from blib.works import *
NAME='foundry2'; MATN='giess2'; G=-.720                                  # ground
X0,X1,Z0,Z1=-.652,.141,-.829,.340; XC=(X0+X1)/2; HW=(X1-X0)/2; F1=-.385; E=-.055; YR=E+HW; ZW,WW,XF=-.405,.225,.305   # walls, wing
FS=(-.280,.528); FE=(.605,-.413)                                          # furnaces
KW=dict(bev=.0095,chip=.28,th=.025,vary=.22,drop=.015,lift=(.95,1.4),tone=.11,yaw=.04,tilt=.03)
def build(seed=23):
    b=FB(seed); i=.016; lx,lz=X1-X0,Z1-Z0; wh=.130; ww=.105; wr=ww/2; wy=G+.205; ws=wy+wh/2-wr
    # ---- stone ground floor
    a_=lambda u,r,lo,sp:dict(rounds=[(u,sp,r+.038)],holes=[(u-r-.038,u+r+.038,lo,sp)]); j_=lambda *q:dict(rounds=sum([x['rounds'] for x in q],[]),holes=sum([x['holes'] for x in q],[]),size=(.125,.20))
    gr=.118; gs=G+.150; gu=Z1-i-.085; wW=(.30,.88); wN=(.40,)
    W=b.stone_base(X0+i,X1-i,Z0+i,Z1-i,G,F1,3,dict(E=j_(a_(gu,gr,G,gs)),W=j_(*[a_(u,wr,wy-wh/2,ws) for u in wW]),N=j_(*[a_(u,wr,wy-wh/2,ws) for u in wN]),S=dict(size=(.125,.20))),quoin=.115)
    b.door(W['E'],gu,G+.012,gr*2,gs+gr-G-.012,planks=6); b.arch(W['E'],gu,gs,gr,G,t=.046,n=7,jambs=1); b.strip(W['E'],(gu,G+.014),(gu,gs+gr-.01),.016,.0,.014,'beam',mid=False,group='door')
    for w,u in [(W['W'],u) for u in wW]+[(W['N'],u) for u in wN]: b.window(w,u,wy,ww,wh,arch=True); b.arch(w,u,ws,wr,wy-wh/2,t=.036,n=5,jambs=1)
    b.box((X1+.065,G+.012,Z1-gu-i),(.12,.026,.27),'stone',ch=.009,jit=.006,group='foot')
    # ---- timber floor
    pr=.022; sill=.050; v0,v1=F1+sill,E-.042; P=dict(S=Wall((X0,0,Z1),(1,0,0)),E=Wall((X1,0,Z1),(0,0,-1)),N=Wall((X1,0,Z0),(-1,0,0)),W=Wall((X0,0,Z0),(0,0,1)))
    def rail(w,a,c,y,h,big): e=.030 if big else 0.; b.strip(w,(a-e,y),(c+e,y),h,pr+(.010 if big else 0),.052,'board' if big else 'beam',capch=.006 if big else 0,group='frame')
    for n,w in P.items():
        L=lx if n in 'SN' else lz; b.slab(w,[[0,F1],[L,F1],[L,E],[0,E]],-.03,0,'plaster',group='plaster'); rail(w,0,L,F1+sill/2,sill,True); rail(w,0,L,E-.020,.044,False)
    for x,sx in ((X0,-1),(X1,1)):
        for z,sz in ((Z0,-1),(Z1,1)):
            c=np.array([x+sx*(pr-.028),0,z+sz*(pr-.028)]); b.beam(c+Y*(v0-.004),c+Y*(v1+.004),.066,.066,up=(1,0,0),mat='beam',mid=False,group='frame'); b.strap(c+Y*(F1+sill/2)+[sx*.004,0,sz*.004],Y,.070,.070,.040,up=(1,0,0),nails=((sx,0,0),) if sz<0 else ((0,0,sz),))
    post=lambda w,u,t=.036:b.strip(w,(u,v0-.004),(u,v1+.004),t,pr-.004,group='frame'); brace=lambda w,a,c,t=.030:b.strip(w,a,c,t,pr-.009,group='frame'); vm=(v0+v1)/2+.004; wa,wb=.092,.112
    win=lambda w,u,**k:b.window(w,u,vm,wa,wb,**k)
    # west: long back side; north: under the hip; south: beside the furnace; east: over the gate
    w=P['W']
    for u in (.31,.60,.90): post(w,u)
    win(w,.165); win(w,.75,shutters=False); win(w,1.05,shutters=False); brace(w,(.34,v0),(.455,v1)); brace(w,(.57,v0),(.455,v1))
    w=P['N']; post(w,.275); post(w,.545); win(w,.41); brace(w,(.035,v0),(.150,v1)); brace(w,(.245,v0),(.150,v1)); brace(w,(lx-.035,v0),(lx-.150,v1)); brace(w,(.575,v0),(lx-.150,v1))
    w=P['S']
    for sd in (-1,1): post(w,HW+sd*.155); win(w,HW+sd*.265,shutters=False)
    w=P['E']; win(w,.205); post(w,.38); brace(w,(.405,v0),(.50,v1)); u=Z1-ZW+WW+.03; brace(w,(lz-.035,v0),(u+.01,v1))
    # ---- south gable
    w=P['S']; b.slab(w,[[0,E-.01],[lx,E-.01],[HW,YR-.01]],-.03,0,'plaster',group='plaster')
    for u in (HW-.17,HW+.17): b.strip(w,(u,E-.004),(u,YR-abs(u-HW)-.02),.036,pr-.004,group='frame')
    b.strip(w,(HW-.20,E+.200),(HW+.20,E+.200),.034,pr-.002,group='frame')
    for sd in (-1,1): brace(w,(HW+sd*.33,E),(HW+sd*.18,E+.13))
    # ---- wing over the furnace yard
    by=F1+.022; w=Wall((XF,0,ZW+WW),(0,0,-1)); bw=2*WW; b.slab(w,[[0,by],[bw,by],[bw,E],[WW,E+WW-.01],[0,E]],-.16,0,'plaster',group='plaster')
    b.beam((XF+pr-.026,by+.004,ZW-WW-.034),(XF+pr-.026,by+.004,ZW+WW+.034),.054,.056,mat='board',capch=.006,group='frame'); b.beam((XF+pr-.024,E,ZW-WW-.01),(XF+pr-.024,E,ZW+WW+.01),.046,.040,mat='beam',group='frame')
    for sd in (-1,1):
        z=ZW+sd*(WW-.004); x=XF+pr-.028; b.beam((x,by+.03,z),(x,E-.018,z),.052,.052,up=(1,0,0),mat='beam',mid=False,group='frame'); b.beam((X1-.02,by+.004,z),(x-.026,by+.004,z),.050,.052,mat='board',mid=False,group='frame'); b.beam((X1+.02,E-.022,z),(x-.022,E-.022,z),.046,.040,mat='beam',mid=False,group='frame')
        b.post(XF-.014,z-sd*.010,G,by-.020,.058,foot=(.105,.060)); b.knee((XF-.034,by-.135,z-sd*.010),(X1+.055,by-.016,z-sd*.010),.036); b.knee((XF-.014,by-.125,z-sd*.030),(XF-.014,by-.016,z-sd*.130),.036); brace(w,(WW+sd*(WW-.03),by+.032),(WW+sd*(WW-.085),E-.02),.028)
    b.window(w,WW,(by+.030+E-.02)/2,.105,.112); b.window(w,WW,E+.082,.058,.062,shutters=False,sill=False)
    # ---- roof
    yr,(za,zb)=b.hip_roof(XC,HW,Z0,Z1,E,hips=(True,False),over=.070,over_g=.046,rows=5,tw=.155,notch={1:(ZW,WW)},kw=KW); yw=b.cross_gable(X1,E,ZW,WW,XF+.056,rows=3,over=.055,tw=.145,kw=KW); n1=.030
    b.ridge_beam((XC,yr+n1,za-.030),(XC,yr+n1,zb-.012),parts=2); b.ridge_beam((X1-WW-.056,yw+n1-.008,ZW),(XF+.050,yw+n1-.006,ZW),w=.078,h=.062,parts=1)
    for sd in (-1,1):
        t=np.array([XC,yr+.004,zb]); f=np.array([XC+sd*(HW+.074),E-.074,zb]); b.barge(t,f,(0,0,1),w=.084,T=.056,mat='board'); a=N(f-t); up=N(Y-a*(a@Y)); b.strap(f+up*.018-a*.040,a,.084,.056,.044,up=(0,0,1),nails=((0,0,1),up))
        b.barge((XF+.056,yw+.004,ZW),(XF+.056,E-.058,ZW+sd*(WW+.058)),(1,0,0),w=.072,T=.044,mat='board')
    b.knob((XC,yr+.030,zb-.010),(0,0,1),.122,.100); b.knob((XF+.054,yw+.022,ZW),(1,0,0),.100,.080)
    b.box((XC,yr+.034,za+.002),(.118,.100,.118),'honey',ch=.026,puff=.14,jit=.004,group='knob')          # head where the hips meet
    fz=-.300; b.saddle((XC,yr+.072,fz),(0,0,1)); b.flag((XC,yr+.080,fz),0.713-.026-yr-.080,(.80,0,-.55),size=(.215,.130),r=.0115)
    # ---- furnaces
    S=lambda *k:[(h,r,m) for h,r,m in k]
    h=b.furnace((FS[0],G,FS[1]),(.360,.340),.320,'S',r=.087,sill=.060,rise=.095); o=np.array([FS[0],G+h,FS[1]+.017]); q=S((.112,.160,'ring'),(.104,.150,'ring'),(.098,.138,'ring'),(.098,.122,'brick'),(.096,.117,'brick'),(.100,.118,'ring'),(.096,.112,'ring'),(.094,.108,'ring'),(.092,.105,'ring'),(.092,.130,'ring')); y=b.stack(o,q); b.hoop(o+Y*.313,.123,n=11); print('south top',G+h+y)
    h=b.furnace((FE[0],G,FE[1]),(.278,.310),.285,'S',r=.070,sill=.048,rise=.085,over=.014); o=np.array([FE[0]+.012,G+h,FE[1]]); q=S((.108,.138,'ring'),(.100,.131,'ring'),(.096,.123,'brick'),(.096,.118,'brick'),(.096,.113,'brick'),(.098,.117,'ring'),(.096,.107,'ring'),(.094,.104,'ring'),(.092,.102,'ring'),(.090,.100,'ring'),(.090,.126,'ring')); y2=b.stack(o,q); b.hoop(o+Y*.206,.124,n=11); print('east top',G+h+y2)
    b.box((FS[0]-.010,G+.026,.752),(.260,.052,.112),'stone',ch=.011,jit=.006,group='foot'); b.box((FS[0]+.012,G+.013,.873),(.310,.026,.144),'stone',ch=.008,jit=.006,group='foot'); b.box((FE[0]-.01,G+.013,FE[1]+.205),(.230,.026,.100),'stone',ch=.008,jit=.006,group='foot')
    # ---- yard
    b.cannon((.425,G,.070),-np.pi/2+.10,L=.450,r=.050); pit=np.array([.390,G,.755]); b.casting_pit(pit,.150,moulds=((-.052,.040),),mr=.046,mh=.105,blocks=10); b.crane((.678,G,.475),pit+[.030,0,-.045],H=.40,drop=.130)
    b.ball_pile((.060,G,.800),.036,3,yaw=.5); b.coal_heap((-.612,G,.600),.135,.180,.105,lumps=11,r=.034); b.shovel((-.600,G+.052,.665),(-.655,G+.300,.800))
    b.log_pile((.500,G,-.762),.03,L=.40,r=.046,rows=(3,2),n=7); b.barrel((.215,G,-.320),.050,.122)
    bend(b.parts,lambda P:np.concatenate([P[...,:1],np.maximum(P[...,1:2],G),P[...,2:]],-1)); return b                          # nothing below the ground
def lod2(P,S0,u0,S1,v1,u1,img,out,TX):
    """far level: parts without bevels, small parts left out; masonry and half-timbering become plain walls painted with the fine model"""
    from blib import bake as K
    gone=('nail','stone','core','arch','win','door','plaster','frame','brace','lump','strap','hoop','slab','inner','stake'); p=YB(3); c=np.array
    def block(x0,x1,z0,z1,y0,y1,faces='SENW',gable=None,d=.0):
        W=dict(S=(Wall((x0,0,z1+d),(1,0,0)),x1-x0),E=(Wall((x1+d,0,z1),(0,0,-1)),z1-z0),N=(Wall((x1,0,z0-d),(-1,0,0)),x1-x0),W=(Wall((x0-d,0,z0),(0,0,1)),z1-z0))
        for f in faces:
            w,l=W[f]; q=[[-d,y0],[l+d,y0],[l+d,y1],[-d,y1]] if gable!=f else [[-d,y0],[l+d,y0],[l+d,y1],[l/2,y1+l/2],[-d,y1]]; p.slab(w,q,-.02,0,'plank')
    block(X0,X1,Z0,Z1,G,F1,d=.004); block(X0,X1,Z0,Z1,F1,E,gable='S',d=.018); block(X1-.05,XF,ZW-WW,ZW+WW,F1,E,'SEN',gable='E',d=.018); p.slab(Wall((0,F1+.002,0),(0,0,1),(1,0,0)),[[ZW-WW,X1],[ZW+WW,X1],[ZW+WW,XF],[ZW-WW,XF]],0.,.004,'plank')
    for (x,z),a,d_,h,o in ((FS,.360,.340,.320,.020),(FE,.278,.310,.285,.014)): block(x-a/2,x+a/2,z-d_/2,z+d_/2,G,G+h,d=.008); p.box((x,G+h+.014,z),(a+2*o,.034,d_+2*o),'stone',ch=0.)
    Q=p.parts
    for q in Q: q.dens=1.6
    SP=K.soup(Q,1); keep=v1&np.array([P[i].lod2 and P[i].group not in gone for i in S1['I']]); A1={k:S1[k][keep] for k in S1}; al={k:np.concatenate([A1[k],SP[k]+(len(P) if k=='I' else 0)]) for k in A1}; AP=P+Q
    for k,q in enumerate(Q): q.id=len(P)+k
    vis=K.visible(AP,al,G); vis[:len(A1['I'])]=True; isl,n=K.comps(AP,al,vis); T2=256; uv,_=K.atlas(AP,al,isl,n,T2,1); SS=4; X=T2*SS; v=np.where(uv.any((1,2)))[0]; v=v[[AP[i].like is None for i in al['I'][v]]]; I,W,D=K.raster(uv[v]*SS,X,SS*1.+.5); yy,xx=np.where(I>=0); f=v[I[yy,xx]]; w=W[yy,xx]; w=np.stack([1-w.sum(1),w[:,0],w[:,1]],1); w=np.clip(w,0,1); w/=w.sum(1,keepdims=True); na=len(A1['I']); own=f<na
    def samp(u): x=np.clip(u-.5,0,TX-1.001); a=x.astype(int); t=x-a; g=lambda i,j:img[a[:,1]+j,a[:,0]+i]; return (g(0,0)*(1-t[:,:1])+g(1,0)*t[:,:1])*(1-t[:,1:])+(g(0,1)*(1-t[:,:1])+g(1,1)*t[:,:1])*t[:,1:]
    c=np.zeros((len(f),3)); c[own]=samp(np.einsum('ij,ijk->ik',w[own],u1[keep][f[own]])); o=~own; Pp=np.einsum('ij,ijk->ik',w[o],al['P'][f[o]]); Nn=al['N'][f[o],0]; vv=np.where(u0.any((1,2)))[0]; sc=K.Scene(S0['P'][vv]); pr,a,b,far=sc.first(Pp+Nn*.045,-Nn,.12); mis=pr<0; tr=vv[np.maximum(pr,0)]; u=u0[tr]; cc=samp(u[:,0]*(1-a-b)[:,None]+u[:,1]*a[:,None]+u[:,2]*b[:,None]); cc[mis]=[95,80,66]; c[o]=cc; print('  far: rays missed',mis.mean().round(3))
    im=np.zeros((X,X,3),np.float32); cv=np.zeros((X,X),np.float32); im[yy,xx]=c; cv[yy,xx]=1; ds=lambda a:a.reshape((T2,SS,T2,SS)+a.shape[2:]).mean((1,3)); c1=ds(cv); im=K.fill(ds(im)/np.maximum(c1,1e-6)[...,None],c1>0); K.Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(out+f'/{NAME}.lod2_color.png')
    K.write(out,NAME+'.lod2',al,uv,T2,material=MATN,node=NAME+'.lod2_uv',color=True,names=dict(color=NAME+'.lod2_baked_color'),q=92,chroma='4:4:4'); mv=np.array([p.move for p in AP]); json.dump(mv[al['I'][uv.any((1,2))]].astype(int).tolist(),open(out+'/x.mv','w'))
if __name__=='__main__':
    from blib import bake as K
    t=time.time(); q='quick' in sys.argv; b=build(); P=b.parts; out='out'; os.makedirs(out,exist_ok=True); TX=1024; pad=2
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
    img=K.bake(P,S0,u0,G,TX,lights=b.lights,SS=1 if q else 2,rays=(8,14) if q else (20,36),out=out,name=NAME); K.write(out,NAME,S0,u0,TX,material=MATN,node='Mesh_0',q=90,qn=88,chroma='4:4:4',color=True,normal=True,names=dict(color='Image_0',normal='normal')); K.write(out,NAME+'.lod1',S1,u1,TX,material=MATN,node='Mesh_0')
    B0=lambda S,v:S['P'][v].reshape(-1,3); print('bbox',B0(S0,v0).min(0).round(3),B0(S0,v0).max(0).round(3)); mv=np.array([p.move for p in P])
    'nolod2' in sys.argv or lod2(P,S0,u0,S1,v1&u1.any((1,2)),u1,img,out,TX); print('total',round(time.time()-t,1))
