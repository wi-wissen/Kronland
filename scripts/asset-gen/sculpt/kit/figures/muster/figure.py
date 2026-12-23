"""Pattern figure: shows blocks that smith and Nelia do not use. MUSTER=0..4 python fig.py muster look f,s,b,q --sheet <any sheet>"""
import os
from engine.figure import Figure
from blocks.mats import *
from blocks.head import *
from blocks.face import *
from blocks.hair import *
from blocks.trunk import *
from blocks.wear import *
from blocks.hats import *
from blocks.arms import *
from blocks.weapons import *
def build():
    n=int(os.environ.get('MUSTER','0')); F=Figure('muster',views=dict(front=dict(x=476,box=(100,860)),side=dict(x=1235,box=(930,1440)),back=dict(x=1950,box=(1600,2300)),left=dict(x=2745,box=(2500,3080))),ground=1258,top=88)
    F.J.update(hips=(0,728,-10),spine=(0,672,-8),chest=(0,560,-10),neck=(0,398,-22),head=(0,345,-16),clavicle=(30,425,-34),thigh=(66,790,-10),knee=(102,955,-26))
    head=[Face(),Face(width=.95,cheek=.4,jaw=.88,chinlen=8,eye=.9,slant=4,nose=1.05,bridge=3,smile=4,mouth=32,freckles=0,skin=(214,140,96),lipcol=(170,60,56),iriscol=(70,92,60),browcol=((54,34,26),(36,22,18),(80,54,40)),blush=.4),Face(age=1.,eye=.9,cheek=.9,lash=.5,brow=1.1,nose=1.15,noseup=-2,smile=6,skin=(250,176,136),freckles=0,browcol=((150,140,132),(110,100,96),(190,182,176))),Face(width=1.04,cheek=1.5,jaw=1.08,eye=.95,slant=-2,nose=1.15,nosew=1.15,mouth=40,lips=1.4,lash=.7,iriscol=(60,110,150),freckles=0),Face()][n]; F.add(head.parts())
    body=Skirted(W=([372,392,410,440,480,540,592,642,700,745,790,1000],[38,62,92,108,100,92,84,92,118,134,143,170]),F=([372,400,440,480,522,560,592,642,700,790,1000],[34,46,70,90,97,90,84,90,100,108,130]),B=([372,400,440,540,592,642,700,790,1000],[46,72,86,84,78,82,94,104,128]),waist=662,hem=787,top=376,neck=(44,46,424),n=2.2)
    arm=Arm(upper=((96,452,-30,46),(126,490,-36,50),(158,532,-44,52),(186,580,-50,48)),fore=((186,582,-50,42),(207,612,-50,40),(245,660,-52,35),(286,714,-52,28))); F.J.update(arm.joints())
    G=np.array((300.,740.,-40.)); D=np.array((0,-1.,0))
    F.add(garment(body,grow=12.,thick=5.,gap=([392,430,560,640,1000],[50,24,20,22,60]),hem=985,top=392,name='coat',mat=leather((96,60,42),(64,38,28),(140,90,60))))
    F.add(*{0:lambda:[brimhat(),spear(G,D)],1:lambda:[helmet(cheek=(70,1.05),neck=60),axe(G,D,e=(1,0,0)),shield((-250,650,0),(-.3,0,1.))],2:lambda:[hoodup(),bow(G,f=(1,0,0)),collar(body)],3:lambda:[headscarf(head),staff(G,D),scabbard((-120,690,-10),(-.2,.95,-.25))],4:lambda:[brimhat(kind='straw'),bun(),collar(body)]}[n]())
    return F
