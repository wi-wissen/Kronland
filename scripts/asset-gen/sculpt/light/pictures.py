"""pictures.py faces|bodies|sizes|loop   comparison pictures and the hammer loop -> final/"""
import sys,os,subprocess; import sheet as s
from PIL import Image,ImageDraw
ALL=['master','near','far','today']; T='final/'
def head(im,names,w,h=34):
    o=Image.new('RGB',(im.width,im.height+h),(250,248,243)); o.paste(im,(0,h)); d=ImageDraw.Draw(o); [d.text((i*w+10,8),n,fill=(30,30,30),font=s.font(17)) for i,n in enumerate(names)]; return o
LAB=['Vorlage  29.645 Dreiecke','Neu nah  %s','Neu fern  %s','Heute nah  11.391']
def names():
    import numpy as np; n=[len(np.load('work/Smith/%s.npz'%k)['F']) for k in('near','far')]; return [LAB[0],LAB[1]%f'{n[0]:,}'.replace(',','.'),LAB[2]%f'{n[1]:,}'.replace(',','.'),LAB[3]]
def run(k):
    if k=='faces':
        R=[dict(s.HD,az=12,at=[0,1.37,0],span=.46),dict(s.HD,az=60,at=[0,1.37,0],span=.46),dict(clip='hammer',u=.35,az=-15,el=12,at=[-.27,1.5,0],span=.62),dict(clip='walk',u=.3,az=80,el=8,at=[0,.62,.03],span=.5)]; s.grid(T+'a.png',R,ALL,480,440,label=False)
        im=Image.open(T+'a.png').convert('RGB'); t=[dict(f='today',clip='hammer',u=.72,az=40,el=12,at=[.0,1.15,.35],span=.75,x=0,y=0,w=480,h=440)]; head(im,names(),480).save(T+'a_face_hands.jpg',quality=92); os.remove(T+'a.png')
    if k=='bodies':
        R=[dict(clip='hammer',u=u,az=25,el=22,at=[-.05,.9,.05],span=2.15) for u in(0,.35,.62,.70)]+[dict(clip='walk',u=u,az=a,el=22,at=[0,.8,0],span=1.9) for u,a in((.05,25),(.18,25),(.3,205),(.42,115))]
        im=Image.new('RGB',(8*330,4*400)); 
        for j in (0,1): s.render([dict(out=T+'b.png',W=1320,H=1600,tiles=[dict(r,f=m,x=i*330,y=k_*400,w=330,h=400) for k_,m in enumerate(ALL) for i,r in enumerate(R[j*4:j*4+4])])]); im.paste(Image.open(T+'b.png').convert('RGB'),(j*1320,0))
        d=ImageDraw.Draw(im); [d.text((8,i*400+6),n,fill=(20,20,20),font=s.font(20)) for i,n in enumerate(names())]; im.save(T+'b_body_moments.jpg',quality=92); os.remove(T+'b.png')
    if k=='sizes':
        P=[('hammer',.3),('hammer',.7),('walk',.1)]; M=[*ALL,'todayfar']; W=1.5; out=[]; tiles=[];y=0; box={}
        for N in(160,80,40):
            h=int(N*1.5);w=int(N*1.25)
            for i,m in enumerate(M):
                for j,(c,u) in enumerate(P): tiles.append(dict(f=m,clip=c,u=u,az=40,el=54,at=[0,.8,.05],span=h*1.55/N,x=(i*3+j)*w,y=y,w=w,h=h,bg=0x86a35c))
            box[N]=(y,w,h); y+=h
        s.render([dict(out=T+'c.png',W=3000,H=y,tiles=tiles)]); src=Image.open(T+'c.png').convert('RGB'); L=names()+['Heute fern  2.088']; im=Image.new('RGB',(1900,1950),(250,248,243)); d=ImageDraw.Draw(im); f=s.font(18)
        d.text((10,8),'Echte Pixel, Kameraneigung 54 Grad (Bild bei 100 % ansehen).  Rechts: 80 und 40 px vergrößert',fill=(20,20,20),font=f)
        for i,m in enumerate(M):
            Y=44+i*380; d.text((10,Y),L[i],fill=(20,20,20),font=f); x=10
            for N in(160,80,40): y0,w,h=box[N]; im.paste(src.crop((i*3*w,y0,i*3*w+3*w,y0+h)),(x,Y+28)); d.text((x,Y+28+h+4),'%d px'%N,fill=(90,90,90),font=s.font(14)); x+=3*w+8 if N!=80 else 0; Y+=0 if N!=80 else 150
            Y=44+i*380+28; x=10+600+8+300+20
            for N,z in((80,2),(40,4)): y0,w,h=box[N]; q=src.crop((i*3*w,y0,i*3*w+(2 if 1 else 3)*w,y0+h)).resize((2*w*z,h*z),0); im.paste(q,(x,Y)); d.text((x,Y+h*z+4),'%d px, %d x'%(N,z),fill=(90,90,90),font=s.font(14)); x+=2*w*z+12
        im.save(T+'c_game_sizes.png'); os.remove(T+'c.png')
    if k=='loop':
        w,h=440,520; os.makedirs('work/f',exist_ok=True); fr={}
        for m in ALL:
            n=56 if m=='today' else 42; s.render([dict(out='work/f/%s.png'%m,W=w*7,H=h*8,tiles=[dict(f=m,clip='hammer',u=i/n,az=25,el=22,at=[-.05,.9,.05],span=2.15,x=i%7*w,y=i//7*h,w=w,h=h) for i in range(n)])]); im=Image.open('work/f/%s.png'%m).convert('RGB'); fr[m]=[im.crop((i%7*w,i//7*h,i%7*w+w,i//7*h+h)) for i in range(n)]
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(w*4,h+34),'-r','30','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-movflags','+faststart',T+'hammer_loop.mp4'],stdin=subprocess.PIPE)
        for t in range(168): o=Image.new('RGB',(w*4,h)); [o.paste(fr[m][t%len(fr[m])],(i*w,0)) for i,m in enumerate(ALL)]; p.stdin.write(head(o,names(),w).tobytes())
        p.stdin.close(); p.wait()
for k in sys.argv[1:]: run(k)
