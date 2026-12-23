import sys,time,numpy as np
from sdf import mesh,lin
import parts as A, scene as SC
from PIL import Image
t=time.time(); out=sys.argv[1]; q=float(sys.argv[2]); views=sys.argv[3].split(',')
sheet=Image.open(__import__('os').environ['SHEET']).convert('RGB')
VW={'f':(0,(20,55,900,1265),509),'s':(-90,(950,55,1550,1265),1338),'b':(180,(1580,55,2450,1265),1930),'q':(38,None,800),'r':(-40,None,900)}
def shots(out,H=1000,views=views,win=None):
    rows=[]
    for v in views:
        yaw,box,o=VW[v]; w=box[2]-box[0] if box else o; y0,y1=(55,1265) if win is None else win[:2]
        if win and box: box=(win[2]+o,y0,win[3]+o,y1); w=win[3]-win[2]
        c=np.zeros(3); c[1]=(1250-(y0+y1)/2)*4*A.U
        if box:
            m=((box[0]+box[2])/2-o)*4*A.U
            if v=='f': c[0]=m
            if v=='s': c[2]=m
            if v=='b': c[0]=-m
        W=int(H*w/(y1-y0)); SC.shoot(out+'_%s.png'%v,yaw,c,max(w,y1-y0)*4*A.U,(W,H))
        if box: rows.append(sheet.crop(box).resize((W,H),3))
        rows.append(Image.open(out+'_%s.png'%v).convert('RGB'))
    o=Image.new('RGB',(sum(r.width for r in rows),H));X=0
    for r in rows:o.paste(r,(X,0));X+=r.width
    o.save(out+'.png')
if __name__=='__main__':
    SC.reset(14)
    for n,f,c,lo,hi,vx,r,sp,ss,s in A.P:
        V,F=mesh(f,lo,hi,vx*q); SC.addmesh(n,A.toM(V,s),F,lin(np.clip(c(V),0,255)),SC.material(n,r,sp,ss,attr='c'))
        print(n,len(F),round(time.time()-t,1),flush=True)
    for i,a in enumerate(sys.argv[4:]):
        p=a.split(':'); shots(out+'_z%d'%i,900,p[0].split(','),[int(k) for k in p[1].split('_')] if len(p)>1 else None)
    if len(sys.argv)<5: shots(out,900)
    print('done',time.time()-t)
