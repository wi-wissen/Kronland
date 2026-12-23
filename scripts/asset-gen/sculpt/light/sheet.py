"""sheet.py kind out.png [args]  build a job for view/shot.mjs and label the picture"""
import json,sys,subprocess,os
from PIL import Image,ImageDraw,ImageFont
N=dict(omaster='Orrin master',onear='Orrin near',ofar='Orrin far, automatic config',master='master',near='new near',far='new far',today='today near',todayfar='today far')
def font(s): 
    for p in('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p,s)
    return ImageFont.load_default(s)
def render(jobs): json.dump(jobs,open('work/jobs.json','w')); subprocess.run(['node','view/shot.mjs','work/jobs.json'],check=True)
def grid(out,rows,cols,w,h,o={},label=True):
    """rows: list of tile dicts (clip u az el at span, t=name), cols: model ids"""
    t=[dict(r,f=c,x=i*w,y=j*h,w=w,h=h) for i,c in enumerate(cols) for j,r in enumerate(rows)]; render([dict(out=out,W=w*len(cols),H=h*len(rows),tiles=t,o=o)])
    if label:
        im=Image.open(out).convert('RGB'); d=ImageDraw.Draw(im); f=font(max(12,h//24))
        for i,c in enumerate(cols):
            for j,r in enumerate(rows): d.text((i*w+6,j*h+4),N.get(c,c)+('  '+r['t'] if r.get('t') else ''),fill=(20,20,20),font=f)
        im.save(out)
HD=dict(clip='idle',u=0,el=0,at=[0,1.4,0],span=.52)
if __name__=='__main__':
    k,out=sys.argv[1:3]; a=sys.argv[3:]; ALL=['master','near','far','today']
    if k=='head': grid(out,[dict(HD,az=0),dict(HD,az=40),dict(HD,az=90)],ALL,480,480,json.loads(a[0]) if a else {})
    if k=='clip':          # clip az el n [models] [span]
        c,az,el,n=a[0],float(a[1]),float(a[2]),int(a[3]); m=a[4].split(',') if len(a)>4 else ['near']; sp=float(a[5]) if len(a)>5 else 2.1; o=json.loads(a[6]) if len(a)>6 else {}
        if len(m)==1: t=[dict(f=m[0],clip=c,u=(i+.0)/n,az=az,el=el,at=[0,.9,0],span=sp,x=(i%6)*300,y=(i//6)*340,w=300,h=340) for i in range(n)]; render([dict(out=out,W=300*min(6,n),H=340*((n+5)//6),tiles=t,o=o)])
        else: grid(out,[dict(clip=c,u=i/n,az=az,el=el,at=[0,.9,0],span=sp) for i in range(n)],m,300,340,o)
    if k=='zoom':          # clip u az el x,y,z span models [opts]
        c,u,az,el=a[0],*map(float,a[1:4]); grid(out,[dict(clip=c,u=u,az=az,el=el,at=[float(v) for v in a[4].split(',')],span=float(a[5]))],a[6].split(','),700,700,json.loads(a[7]) if len(a)>7 else {})
    if k=='check':         # contact sheet of many poses: model out-prefix
        t=[];i=0
        for c,n in(('hammer',8),('walk',6),('run',6),('carry',4),('idle',4),('cheer',8),('die',6)):
            for j in range(n):
                for az in(25,205): t.append(dict(f=a[0],clip=c,u=(j+.5*(c=='die'))/n if c!='die' else (j+1)/n,az=az,el=20,at=[0,.85,0],span=2.2,x=(i%12)*230,y=(i//12)*270,w=230,h=270)); i+=1
        render([dict(out=out,W=230*12,H=270*((i+11)//12),tiles=t)])
