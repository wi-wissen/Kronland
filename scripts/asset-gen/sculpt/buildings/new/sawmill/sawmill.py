"""sawmill level 1: open timber shed with a tiled roof and a circular saw, log yard behind it"""
import sys,time,os,json,numpy as np
from blib.yard import *
from blib.geo import bend
NAME='sawmill'; MATN='saege'; G=-.644                                    # ground
def build(seed=11):
    b=YB(seed); X0,X1,Z0,Z1=-.42,.42,-.08,.64; XM=-.03; E=-.085; zc=(Z0+Z1)/2; hz=(Z1-Z0)/2; ov=.10; Yr=E+hz; q=np.sqrt(.5); pw=.088; yb=E-.150    # yb = beam layer
    # ---- timber frame
    for x in (X0,XM,X1):
        for z in (Z0,Z1): b.post(x,z,G,yb-.02,pw if x!=XM else .072,foot=(.145,.078) if x!=XM else (.115,.06))
    for z in (Z0,Z1): b.beam((X0-.062,yb,z),(X1+.062,yb,z),.074,.074,mat='beam',capch=.010,group='frame')
    for x in (X0,X1): b.beam((x,yb+.004,Z0-.078),(x,yb+.004,Z1+.078),.082,.088,mat='board',capch=.012,group='frame')
    kn=lambda x,z,dx,dz,l=.12:b.knee((x+dx*.03,yb-l-.02,z+dz*.03),(x+dx*(l+.015),yb-.020,z+dz*(l+.015)))
    kn(X1,Z1,-1,0); kn(X1,Z1,0,-1); kn(X1,Z0,0,1); kn(XM,Z1,1,0); kn(X1,Z0,-1,0); kn(XM,Z0,1,0)
    for z,sz in ((Z1,1),(Z0,-1)): b.strap((X1-.004,yb+.004,z+sz*.052),(0,0,1),.082,.088,.026,nails=((1,0,0),))
    # ---- plank walls: closed room on the left, gables
    sill=G+.055; S=Wall((X0,0,Z1+.012),(1,0,0)); Nw=Wall((XM,0,Z0-.012),(-1,0,0)); W_=Wall((X0-.012,0,Z0),(0,0,1)); R_=Wall((XM+.012,0,Z1),(0,0,-1)); L=XM-X0; Lz=Z1-Z0; o=.03; vt=yb-.02
    dw,dh=.185,.305; du=L/2-.004; b.plank_wall(S,o,L-o,sill,vt,5,holes=((du-dw/2,du+dw/2,sill-.02,G+dh),),back=False); door(b,S,du,G+.012,dw,dh-.012)
    b.plank_wall(Nw,o,L-o,sill,vt,5,back=False)
    wu,wv,wa,wh=Lz*.52,G+.255,.115,.115; b.plank_wall(W_,o,Lz-o,sill,vt,9,holes=((wu-wa/2,wu+wa/2,wv-wh/2,wv+wh/2),),back=False); b.window(W_,wu,wv,wa,wh)
    b.plank_wall(R_,.03,Lz-.03,G+.0,yb+.02,8,back=False)
    for w,l in ((S,L),(Nw,L),(W_,Lz)):                                     # ground beams; the door leaves a gap
        parts=[(o-.02,l-o+.02)] if w is not S else [(o-.02,du-dw/2-.02),(du+dw/2+.02,l-o+.02)]
        for a,c in parts: b.beam(w.at(a,G+.032,-.004),w.at(c,G+.032,-.004),.054,.060,mat='board',mid=False,group='frame')
    b.strip(W_,(.04,G+.075),(.20,vt),.036,.014,.03,group='brace'); b.strip(W_,(Lz-.04,G+.075),(Lz-.20,vt),.036,.014,.03,group='brace'); b.strip(Nw,(.045,G+.075),(L-.045,vt),.036,.014,.03,group='brace')
    for x,n in ((X1+.004,1),(X0-.004,-1)):
        w=Wall((x,0,zc+n*hz),(0,0,-n)); v=yb+.03; hu=Yr-v-.030; b.plank_wall(w,hz-hu+.012,hz+hu-.012,v,lambda u:max(v+.004,Yr-.034-abs(u-hz)),9,holes=((hz-.05,hz+.05,v+.070,v+.170),),back=n>0)
        # hatch
        s=.05; m=v+.12; b.slab(w,[[hz-s,m-s],[hz+s,m-s],[hz+s,m+s],[hz-s,m+s]],-.016,-.010,'dark',group='win'); 
        for d in (-1,1): b.strip(w,(hz+d*(s+.008),m-s-.016),(hz+d*(s+.008),m+s+.016),.022,.012,.03,'board',mid=False,group='win'); b.strip(w,(hz-s-.030,m+d*(s+.008)),(hz+s+.030,m+d*(s+.008)),.022,.016,.03,'board',mid=False,group='win')
        b.strip(w,(hz,m-s),(hz,m+s),.016,.0,.014,'beam',mid=False,group='win')
    # floor of the open bay
    n=7; z0,z1=Z0-.03,Z1+.035
    for i in range(n): a=z0+(z1-z0)*i/n; c=z0+(z1-z0)*(i+1)/n; b.beam((XM-.012,G+.010,(a+c)/2),(X1+.045+b.r(.012),G+.010,(a+c)/2),c-a-.006,.026,mat='grey',ch=.004,mid=False,group='floor').tone*=b.u(.84,1.05)
    # ---- roof
    i0=len(b.parts); ov2=ov*1.4142; RX0,RX1=-.505,.505; tl=hz/q
    Sf=dict(O=(0,E,Z1),S=(1,0,0),T=(0,q,-q)); Sb=dict(O=(0,E,Z0),S=(-1,0,0),T=(0,q,q)); kw=dict(t1=tl-.012,rows=4,tw=.170,bev=.0095,chip=.3,s0=RX0+.02,s1=RX1-.02,over=ov2,th=.026,vary=.24,drop=.017,lift=(.95,1.45),tone=.12,yaw=.045,tilt=.035)
    b.tiles(**Sf,**kw); b.tiles(**Sb,**kw)
    dk=lambda O,S,T,poly:b.add(loft(b.mat('deck'),O,np.array([np.cross(N(S),N(T)),N(S),N(T)]),[(-.024,np.asarray(poly,float)),(-.0005,np.asarray(poly,float))],0.,group='deck',dens=.25)); e=.014
    for F in (Sf,Sb): dk(**F,poly=[[RX0+e,-ov2+.014],[RX1-e,-ov2+.014],[RX1-e,tl],[RX0+e,tl]])
    for x in (-.30,-.12,.06,.24):                                          # rafter tails under the eaves
        for z,sz in ((Z1,1),(Z0,-1)): b.beam((x,E-.048+.045,z-sz*.045),(x,E-.048-ov+.016,z+sz*(ov-.016)),.038,.040,mat='beam',mid=False,group='rafter')
    for x,o_ in ((RX0,-1),(RX1,1)):
        for z,sz in ((Z0,-1),(Z1,1)):
            t=np.array([x,Yr+.004,zc]); f=np.array([x,E-ov-.010,z+sz*(ov+.010)]); b.barge(t,f,(o_,0,0),w=.092,T=.066,mat='board'); a=N(f-t); up=N(Y-a*(a@Y)); c=f+up*.018-a*.045; b.strap(c,a,.092,.066,.050,up=(o_,0,0),nails=((o_,0,0),up))
        b.knob((x+o_*.004,Yr+.034,zc),(1,0,0),.132,.112)
    fx=.10; cuts=[RX0+.03,-.21,.22,RX1-.03]
    for a,c in zip(cuts[:-1],cuts[1:]): p=b.beam((a-.006,Yr+.030,zc+b.r(.003)),(c+.006,Yr+.030+b.r(.003),zc),.098*b.u(.94,1.04),.074,mat='ridge',ch=.022,capch=.005,group='ridge')
    b.box((fx,Yr+.066,zc),(.060,.022,.118),'iron',ch=.005,group='strap')
    for sd in (-1,1): b.beam((fx,Yr+.074,zc+sd*.052),(fx,Yr-.010,zc+sd*.100),.060,.014,up=(0,q,sd*q),mat='iron',ch=.003,mid=False,group='strap'); b.add(loft(b.mat('iron'),(fx,Yr+.032,zc+sd*.080),frame((0,.5,sd*.87)),[(0,ngon(6,.010)),(.010,ngon(6,.006))],round=True,cap=(False,True),group='nail',lod2=False))
    b.box((fx,Yr+.086,zc),(.040,.030,.040),'iron',ch=.005,group='strap'); b.flag((fx,Yr+.07,zc),.296,(.80,0,-.55),size=(.215,.135),r=.0115)
    def sag(P):                                                            # the ridge has settled a little, the eaves follow
        h=np.clip((P[...,1]-(E-.15))/(Yr-E+.15),0,1); k=np.clip(1-(P[...,0]/.5)**2,0,1); o=P.copy(); o[...,1]-=k*(.010+.016*h)+.004*np.sin(P[...,0]*9+P[...,2]*5)*k; return o
    bend(b.parts[i0:],sag)
    # ---- saw: bench runs out of the gable, half sawn trunk behind the blade
    zs=.285; top=G+.215; bx=.605; b.saw_bench(XM+.09,.935,zs,G,top,bx,r=.200,W=.205)
    lr=.074; a0,a1=.690,.962
    for sd in (-1,1): b.log((a0,top+lr*.93,zs+sd*.007),(a1,top+lr*.93,zs+sd*.007),lr,12,cut=(0,0,-sd))
    b.shaft((bx,top+.008,zs-.10),(bx,top+.008,.085)); b.wheel((bx,top+.008,.085),(0,0,1),.150,.036,.032,10,3,crank=-1)
    b.heap((bx-.01,G,zs+.045),.17,.13,.050); b.heap((.20,G+.022,zs-.03),.10,.07,.022,n=9)
    # ---- yard
    b.log_pile((.735,G,-.375),np.pi/2+.03,L=.52,r=.058,rows=(3,2)); b.log_pile((-.694,G,-.03),np.pi/2-.02,L=.50,r=.0515,rows=(4,3,2)); 
    b.board_stack((-.650,G,-.720),.05,L=.42,W=.27,layers=5,per=3); b.board_stack((-.700,G,.575),np.pi/2+.04,L=.42,W=.21,layers=3,per=3,taper=.34)
    c=np.array([.17,G,-.62]); h=b.trestle(c,.12,.21,.13,.15); R=rotY(.12); m=c+Y*(h+.052); b.log(m-R[0]*.20,m+R[0]*.19,.045,8); b.frame_saw(m+R[0]*.045+Y*.028,(.0,1,.12),R[2],.20,.105); b.heap((.225,G,-.60),.12,.10,.022)
    b.stump((.70,G,.625),.078,.105,yaw=2.4)
    for p,a,r in (((.882,G,.60),.45,.030),((.862,G,.725),-.25,.027)): d=rotY(a)[0]; p=np.array(p)+Y*r; b.log(p-d*.075,p+d*.075,r,7,mid=False)
    b.stove((-.275,G,-.300),(.235,.200),.425,'N',(.168,.71,.76),3,(0,-.006))
    b.box((-.02+XM+.24,G+.014,Z1+.140),(.0,.0,.0),'stone') if 0 else None; b.box((X0+du-.055,G+.012,Z1+.147),(.135,.030,.15),'stone',ch=.010,jit=.010,group='foot'); b.box((X0+du+.075,G+.009,Z1+.140),(.115,.024,.13),'stone',ch=.009,jit=.010,group='foot'); b.box((X0+du-.01,G+.004,Z1+.206),(.13,.018,.03),'stone',ch=.007,jit=.004,group='foot') if 0 else None
    bend(b.parts,lambda P:np.concatenate([P[...,:1],np.maximum(P[...,1:2],G),P[...,2:]],-1)); return b                          # nothing below the ground
def door(b,w,u,v0,a,h):
    """boarded door with lintel, frame and iron hinges"""
    b.door(w,u,v0,a-.012,h,arch=False,rec=.006,planks=4,mat='board')
    for sd in (-1,1): b.strip(w,(u+sd*(a/2+.006),v0-.008),(u+sd*(a/2+.006),v0+h+.01),.030,.020,.04,'beam',mid=False,group='frame')
    b.strip(w,(u-a/2-.045,v0+h+.014),(u+a/2+.045,v0+h+.014),.038,.030,.05,'board',mid=False,capch=.005,group='frame')
def lod2(P,S0,u0,S1,v1,u1,img,out,TX):
    """far level: parts without bevels, small parts left out; plank walls become one sheet painted with the fine model"""
    from blib import bake as K
    gone=('nail','stick','saw','rafter','plank','core','chim','stone','arch','floor','win','door','inner'); p=YB(3); X0,X1,Z0,Z1,XM=-.42,.42,-.08,.64,-.03; E=-.085; Yr=E+.36; yb=E-.15; zc=.28
    sh=lambda w,q:p.slab(w,q,-.02,.0,'plank'); lo=G; vt=yb-.02
    for w,l in ((Wall((X0,0,Z1+.016),(1,0,0)),XM-X0),(Wall((XM,0,Z0-.016),(-1,0,0)),XM-X0),(Wall((X0-.016,0,Z0),(0,0,1)),Z1-Z0),(Wall((XM+.016,0,Z1),(0,0,-1)),Z1-Z0)): sh(w,[[.02,lo],[l-.02,lo],[l-.02,vt],[.02,vt]])
    for x,n in ((X1+.010,1),(X0-.010,-1)): w=Wall((x,0,zc+n*.36),(0,0,-n)); v=yb+.03; h=Yr-v-.03; p.slab(w,[[.36-h,v],[.36+h,v],[.36,v+h]],-.03,0,'plank'); p.slab(Wall(w.at(0,0,-.03),-w.U),[[-.36-h,v],[-.36+h,v],[-.36,v+h]],-.001,0,'plank')
    p.box((.215,G+.012,.28),(.50,.024,.77),'grey',ch=0); c=np.array((-.275,G,-.300)); p.box(c+[0,.226,0],(.245,.452,.215),'stone',ch=0); p.box(c+[0,.78,-.006],(.150,.68,.150),'stone',ch=0); p.box(c+[0,1.095,-.006],(.158,.142,.158),'stone',ch=0)
    Q=p.parts
    for q in Q: q.dens=1.6
    SP=K.soup(Q,1); keep=v1&np.array([P[i].lod2 and P[i].group not in gone for i in S1['I']]); A1={k:S1[k][keep] for k in S1}; al={k:np.concatenate([A1[k],SP[k]+(len(P) if k=='I' else 0)]) for k in A1}; AP=P+Q
    for k,q in enumerate(Q): q.id=len(P)+k
    vis=K.visible(AP,al,G); vis[:len(A1['I'])]=True; isl,n=K.comps(AP,al,vis); T2=256; uv,_=K.atlas(AP,al,isl,n,T2,1); SS=4; X=T2*SS; v=np.where(uv.any((1,2)))[0]; v=v[[AP[i].like is None for i in al['I'][v]]]; I,W,D=K.raster(uv[v]*SS,X,SS*1.+.5); yy,xx=np.where(I>=0); f=v[I[yy,xx]]; w=W[yy,xx]; w=np.stack([1-w.sum(1),w[:,0],w[:,1]],1); w=np.clip(w,0,1); w/=w.sum(1,keepdims=True); na=len(A1['I']); own=f<na
    def samp(u): x=np.clip(u-.5,0,TX-1.001); a=x.astype(int); t=x-a; g=lambda i,j:img[a[:,1]+j,a[:,0]+i]; return (g(0,0)*(1-t[:,:1])+g(1,0)*t[:,:1])*(1-t[:,1:])+(g(0,1)*(1-t[:,:1])+g(1,1)*t[:,:1])*t[:,1:]
    c=np.zeros((len(f),3)); c[own]=samp(np.einsum('ij,ijk->ik',w[own],u1[keep][f[own]])); o=~own; Pp=np.einsum('ij,ijk->ik',w[o],al['P'][f[o]]); Nn=al['N'][f[o],0]; vv=np.where(u0.any((1,2)))[0]; sc=K.Scene(S0['P'][vv]); pr,a,b,far=sc.first(Pp+Nn*.045,-Nn,.12); mis=pr<0; tr=vv[np.maximum(pr,0)]; u=u0[tr]; cc=samp(u[:,0]*(1-a-b)[:,None]+u[:,1]*a[:,None]+u[:,2]*b[:,None]); cc[mis]=[95,80,66]; c[o]=cc; print('  far: rays missed',mis.mean().round(3))
    im=np.zeros((X,X,3),np.float32); cv=np.zeros((X,X),np.float32); im[yy,xx]=c; cv[yy,xx]=1; ds=lambda a:a.reshape((T2,SS,T2,SS)+a.shape[2:]).mean((1,3)); c1=ds(cv); im=K.fill(ds(im)/np.maximum(c1,1e-6)[...,None],c1>0); K.Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(out+f'/{NAME}.lod2_color.png')
    K.write(out,NAME+'.lod2',al,uv,T2,material=MATN,node=NAME+'.lod2_uv',color=True,names=dict(color=NAME+'.lod2_baked_color'),q=90,chroma='4:4:4'); mv=np.array([p.move for p in AP]); json.dump(mv[al['I'][uv.any((1,2))]].astype(int).tolist(),open(out+'/x.mv','w'))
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
    img=K.bake(P,S0,u0,G,TX,SS=1 if q else 2,rays=(8,14) if q else (20,36),out=out,name=NAME); K.write(out,NAME,S0,u0,TX,material=MATN,node='Mesh_0',q=90,qn=88,chroma='4:4:4',color=True,normal=True,names=dict(color='Image_0',normal='normal')); K.write(out,NAME+'.lod1',S1,u1,TX,material=MATN,node='Mesh_0')
    B0=lambda S,v:S['P'][v].reshape(-1,3); print('bbox',B0(S0,v0).min(0).round(3),B0(S0,v0).max(0).round(3)); mv=np.array([p.move for p in P])
    lod2(P,S0,u0,S1,v1&u1.any((1,2)),u1,img,out,TX); print('total',round(time.time()-t,1))
