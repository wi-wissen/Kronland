import os,sys,time,numpy as np
import head as H, headcol as C
from sdf import *
import scene as SC
from PIL import Image
U=1.55/1183/4
def toM(P): return np.stack([P[:,0]*U,(4800-P[:,1])*U,P[:,2]*U],1)
Q=float(sys.argv[2]) if len(sys.argv)>2 else 4.
PARTS=[('skin',H.skin,C.skin,(-420,260,-420),(420,1180,620),1,.52,.35,.15),
('neck',H.neck,C.skin,(-460,680,-400),(460,1430,440),2,.5,.4,.15),
('eye',H.eyeball,C.eye,(-260,480,110),(260,710,340),.8,.15,.22,0),
('ear',H.ear,C.ear,(-560,540,-330),(560,920,60),.8,.45,.4,.15),
('beard',H.beard,C.beard,(-400,560,-180),(400,1230,520),.9,.52,.35,0),
('brow',H.brow,C.brow,(-320,390,60),(320,560,520),.8,.52,.35,0),
('hair',H.hair,C.hair,(-400,280,-450),(400,960,300),1.2,.52,.35,0),
('cuff',H.cuff,C.cuff,(-460,120,-540),(460,860,560),1,.85,.04,0),
('dome',H.dome,C.dome,(-440,20,-560),(440,640,460),1.2,.85,.04,0)]
if __name__=='__main__':
    t=time.time(); out=sys.argv[1]; views=(sys.argv[3] if len(sys.argv)>3 else 'f,s,q').split(',')
    s=SC.reset(20)
    for n,f,c,lo,hi,q,r,sp,ss_ in PARTS:
        P,Fc=mesh(f,lo,hi,q*Q); 
        SC.addmesh(n,toM(P),Fc,lin(np.clip(c(P),0,255)),SC.material(n,r,sp,ss_,attr='c'))
    print('mesh',time.time()-t,flush=True)
    im=Image.open(os.environ['SHEET']).convert('RGB')
    H_=900; px=U*4; rows=[]
    for v in views:
        ref=None
        if v=='f': yaw,cx,cz,box,w=0,(510-509)*4,0,(385,55,635,355),250
        if v=='s': yaw,cx,cz,box,w=-90,0,(1347-1338)*4,(1207,55,1487,355),280; 
        if v=='q': yaw,cx,cz,box,w=38,0,0,None,270
        if v=='b': yaw,cx,cz,box,w=180,0,0,(1795,55,2065,355),270
        if v=='e': yaw,cx,cz,box,w=0,0,0,None,150
        h=300 if v!='e' else 100; yc=(55+150-50)*4 if v!='e' else 640
        W=int(H_*w/h); c=toM(np.array([[cx,yc,cz]],float))[0]
        SC.shoot('/tmp/_%s.png'%v if 0 else out+'_%s.png'%v,yaw,c,max(w,h)*px,(W,H_))
        r=Image.open(out+'_%s.png'%v).convert('RGB')
        if box: rows.append(im.crop(box).resize((W,H_),3))
        rows.append(r)
        print(v,time.time()-t,flush=True)
    # side camera at +x sees him facing LEFT; the reference crop (view 2) faces right -> use mirrored render
    o=Image.new('RGB',(sum(r.width for r in rows),H_)); X=0
    for r in rows: o.paste(r,(X,0)); X+=r.width
    o.save(out+'.png')
