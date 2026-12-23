"""Nelia: young woman, long plait, hooded cape, sword for the attack."""
from engine.figure import Figure
from engine.cloth import Strand
from blocks.mats import *
from blocks.head import *
from blocks.hair import *
from blocks.trunk import *
from blocks.wear import *
from blocks.arms import *
from blocks.legs import *
from blocks.weapons import sword
def build():
    F=Figure('nelia',views=dict(front=dict(x=476,box=(100,860)),side=dict(x=1235,box=(930,1440)),back=dict(x=1950,box=(1600,2300)),left=dict(x=2745,box=(2500,3080))),ground=1258,top=88)
    F.J.update(hips=(0,728,-10),spine=(0,672,-8),chest=(0,560,-10),neck=(0,398,-22),head=(0,345,-16),clavicle=(30,425,-34),thigh=(66,790,-10),knee=(102,955,-26))
    head=Head(WOMAN,skin=(255,172,124))
    body=Skirted(W=([372,392,410,440,480,540,592,642,700,745,790],[38,62,92,108,100,92,84,92,118,134,143]),F=([372,400,440,480,522,560,592,642,700,790],[34,46,70,90,97,90,84,90,100,108]),B=([372,400,440,540,592,642,700,790],[46,72,86,84,78,82,94,104]),waist=662,hem=787,top=376,neck=(44,46,424),n=2.2)
    arm=Arm(upper=((96,452,-30,46),(126,490,-36,50),(158,532,-44,52),(186,580,-50,48)),fore=((186,582,-50,42),(207,612,-50,40),(245,660,-52,35),(286,714,-52,28)))
    boots=Boots(x=150,z=-54,out=19,k=.88,shaft=1052)
    F.J.update(arm.joints()); F.J.update(boots.joints())
    # ---- head and hair
    F.add(head.parts(None,brow=((112,58,34),(74,36,22),(150,88,56))))
    F.add(Part('neck',lambda x,y,z:smax(smax(smin(ell2(x,z+8-.10*(y-370),36,39,2.1),smax(body.s(x,y,z)+5,400-y,8),18),320-y,8),y-480,8),skinmat(head.skin),bind='neck',tri=500,dens=.9,vox=1.5,color=lambda c,P:mix(T(A(head.skin)*[.92,.77,.72],len(P)),A(head.skin),.3+.7*ss(362,410,P[:,1]))))
    hair=Combed(W=([82,96,120,150,190,230,270,300,330,365],[26,66,96,112,121,122,114,98,74,44]),F=([82,100,130,165,210,260],[50,84,108,118,116,104]),B=([82,100,130,180,240,300,330,365],[60,100,126,144,146,146,142,128]),
        face=[(-90,252),(-83,224),(-62,206),(-45,184),(-30,160),(-8,150),(18,154),(44,156),(60,180),(74,212),(88,240),(100,290),(100,420),(-100,420),(-100,290)],temple=([176,190,215,250,270],[130,86,48,10,-6]),earhole=((114,276,-30),(26,38,33)),start=(12,112,92),end=(0,322,-138),part=(16,7.),low=(330,-60),ear=(262,-6),clumps=17,color=BLOND)
    F.add(hair.part_())
    r=lambda *p:list(p)
    F.add(locks([r((14,112,98,9),(-14,121,113,17),(-54,160,110,20),(-94,206,68,16),(-110,248,32,11),(-117,280,10,6),(-108,302,6,2)),               # large strands left and right of the forehead
                 r((18,112,98,9),(44,123,113,17),(74,164,103,20),(99,212,62,16),(112,250,28,10),(121,278,10,6),(115,304,6,2)),
                 r((-92,226,58,8),(-98,268,30,9),(-88,300,24,8),(-86,328,26,6),(-93,352,24,3),(-88,362,24,1)),(r((92,226,58,8),(99,268,30,9),(91,300,24,8),(89,328,26,6),(97,350,24,3),(93,361,24,1)))],BLOND,tri=1800))
    braid=Braid([(0,312,-140,50),(0,350,-160,50),(0,400,-168,42),(0,470,-174,35),(0,540,-176,28),(0,570,-176,28),(0,620,-176,26),(0,668,-172,10)],turns=1.6,tie=.66,tail=27,color=BLOND)
    F.add(braid.parts()); F.cloth.append(Strand('braid',braid.line(),bones=6,radius=24.,stiff=.9,hits=('chest','spine','hips')))
    # ---- shirt, vest, belt
    gap=([392,430,470,560,640,700,790],[78,48,33,33,30,34,46])
    F.add(body.part(linen((246,224,202),.6),yoke=None,f=lambda x,y,z:smax(smax(smax(body.shirt(x,y,z,4.),np.where(z>0,(480-y)*.55-np.abs(x),-9.),3),-smax(body.s(x,y,z)+5,662-y,3),3),np.where(z>0,(12+.10*(y-662))*(y>655)-np.abs(x),-9.),3) ,keep=lambda P:~((P[:,1]>470)&(P[:,1]<655)&(np.abs(P[:,0])>48)),deco=[rim(lambda x,y,z:y-787,1.,9,True,(250,232,214),(190,150,120),.8)],tri=1300,under=('vest',)))
    F.parts[-1].bind='trunk+skirt'
    vest=garment(body,grow=9.,thick=4.5,gap=gap,hem=742,top=392,arm=((112,452,-28),(48,66,64)),cloth_='skirt',tri=1500,mat=leather((112,66,40),(74,42,28),(150,94,58),k=.8))
    F.add(vest); F.cloth.append(body.panel(cols=8,rows=2,margin=9.))
    F.add(lacing(lambda x,y,z:body.shirt(x,y,z,4.)-2,(478,512,548,580,606),half=24,color=(150,84,44)),studs([(s*a,y) for y,a in((478,52),(505,51),(560,49),(604,46)) for s in(-1,1)],vest.top,r=7,h=4,name='vestbuttons',mat=metal((160,96,52),(110,60,34),(.4,.1),.4)))
    F.add(belt(row=652,w=104,f=106,b=97,h=21,tilt=.02,mat=leather((142,76,40),(92,46,26),(186,108,60),s=13,k=1.,rough=(.48,.18))),buckle(lambda x,y,z:loft(x,z,104,106,97,2.3)-8,652,0,31,31,6,mat=metal((150,112,84),(104,72,54),(.36,.12),.5)),
          pouch((-98,672,76),(50,56,23),turn=-34,name='pouch'))
    # ---- arms
    F.add(arm.sleeve(arm.rolled(r=(54,58),cut=-20,rolls=((-34,17,3,.05),(-8,15,5,-.03)),inner=(44,47)),body,mat=linen((246,224,202),.6),elbow=(-22,20,.12),deep=46,tri=900),arm.forearm(head.skin,tri=260),
          arm.band(58,140,35,30,4.5,3.,mat=leather((98,58,40),(62,36,28),(140,86,56),s=9)),arm.band(66,82,39,38,3,1.,name='bracerstrap',tri=240,mat=leather((82,46,34),(54,32,26),s=4)),arm.band(116,132,36,34,3,1.,name='bracerstrap2',tri=240,mat=leather((82,46,34),(54,32,26),s=4)))
    hand=Hand(wrist=(286,714,-52),along=(.36,.92,.10),palm=(-.80,.32,.05),k=.80,curl=.10,thumb=.05,slim=.88); F.add(hand.part(head.skin,tri=1000)); F.hands=dict(R=hand.chains(),L=hand.chains())
    # ---- legs
    F.add(Trousers(W=([690,740,790,840,880],[90,108,120,132,142]),F=86.,B=([690,780,840,900],[98,106,100,90]),LC=([800,880,952,990,1040,1070],[72,90,107,118,130,138]),LW=([800,880,952,985,1015,1070],[70,62,56,62,58,42]),LZ=([800,900,1000,1070],[-6,-20,-40,-50]),LD=([800,880,952,990,1070],[88,76,70,72,46]),top=690,crotch=815,end=1066,seat=((50,795,-60),(50,52,40)),fold=.8).part(twill((160,92,50),(120,64,34),k=.5),color=(96,54,30),pockets=None),
          TurnUp(x=134,z=-50,row=1050,r=(66,68),h=37,slope=(.05,.10),inner=(54,56),flare=5.,notch=(8,.30)).part(suede((190,122,64),(150,90,44))),boots.parts(base=(132,70,42),dark=(88,44,28),sole=(96,54,36)))
    # ---- cape
    cape=Cape(W=([372,392,430,470,512,652,850,1095],[62,110,157,195,214,219,246,283]),B=([372,400,440,512,600,652,850,1095],[92,112,126,142,152,158,198,254]),F=([372,400,450,520,600],[50,86,114,104,90]),hem=1095,n=3.2,zf=([500,540,580,700,1080],[40,-45,-85,-92,-125]),fold=15.); F.add(cape.part(),hoodrolls(),clasp(lambda x,y,z:cape.s(x,y,z)-4)); F.cloth.append(cape.panel())
    # ---- sword, only in the attack
    gp=hand.grip_point()*[-1,1,1]; gd=hand.grip_axis()*[-1,1,1]; F.add(sword(gp,gd,e=hand.ea*[-1,1,1],length=390,width=19)); F.tool('sword','R',grip=gp,axis=gd,face=hand.ea*[-1,1,1],only=('attack',))
    F.clips=dict(idle={},walk={},run={},cheer=dict(grip=(.9,.9)),attack=dict(hang='blade'),die={}); return F
