"""The smith (worker_smith): reference figure of the kit."""
from engine.figure import Figure,local
from engine.cloth import Panel
from blocks.mats import *
from blocks.head import *
from blocks.hats import beanie
from blocks.trunk import *
from blocks.arms import *
from blocks.legs import *
X=local(__file__,'shapes')
def build():
    F=Figure('smith',views=dict(front=dict(x=509,box=(20,900)),side=dict(x=1338,box=(950,1550)),back=dict(x=1930,box=(1580,2450))),ground=1250,top=55)
    head=Head(); beard=Beard(head); body=Torso(); arm=Arm()
    F.add(head.parts(body),beard.part(),shorthair(head,beard.C),beanie())
    # skin seen in the open shirt
    opening=lambda P:np.maximum(np.clip(454-P[:,1],0,60)*.42-np.abs(P[:,0]),np.minimum(112-np.abs(P[:,0]),(398-P[:,1])-np.abs(P[:,0])*.12))
    def neckline(c,P): x,y,z=P.T; v=opening(P); c=mix(c,A(SKIN)*.95,ss(-1,1.5,v)*np.where(y<396,z>-30,z>40)); return mix(c,A((170,130,98)),np.exp(-(v/1.6)**2)*(z>40)*(y<456)*(y>400)*.7)
    F.add(body.part(color=neckline,under=('straps','scarf'),keep=lambda P:~((P[:,1]<400)&(np.abs(P[:,0])<104)&(P[:,2]>14))))
    F.add(arm.sleeve(arm.rolled(),body),arm.forearm())
    ap=Apron(body); bib=[(-77,519),(74,519),(75,530),(76,619),(70,626),(0,629),(-68,626),(-76,619),(-76,530)]; low=[(-106,743),(-60,748),(10,750),(17,755),(25,750),(60,748),(110,743),(113,800),(116,876),(110,883),(55,889),(0,891),(-55,889),(-108,883),(-114,876),(-111,800)]
    F.add(ap.part(pockets=[bib,low],deco=[scratches([(120,930,126,914),(60,812,78,796),(66,832,84,802),(-60,610,-52,604),(50,596,58,584),(20,950,34,944),(100,908,108,905)]),tint(lambda x,y,z:ss(890,985,y)*ss(.35,.75,fbm(x,y,.035,60)),(164,86,44),.5)]),
          ap.pocket(rivets=[(-99,756),(101,756),(-102,872),(104,872)],top=(536,68)))
    F.add(belt(row=674),straps(body),studs([(94,470),(-94,470)],lambda x,y,z:body.s(x,y,z)-15,r=9.5,h=6,name='buttons'),scarf(body))
    F.add(Trousers().part(),TurnUp().part(),Boots().parts(),X.parts())
    F.J.update(shoulder=(134,424,-68),elbow=(262,581,-100),wrist=(330,706,-60)); F.hands=X.HANDS
    F.tool('hammer','R',grip=X.G,axis=X.D_,face=(0,1,0),hide=('carry',))
    F.prop('forge',clips=('hammer',),pos=(-20,1250,262)); F.prop('tongs',clips=('hammer',),pos=X.TA); F.prop('crate',clips=('carry',),pos=X.KC)
    F.cloth.append(Panel('apron',ap.rest,pin='hips',cols=5,rows=4))
    F.clips=local(__file__,'clips').clips(X); return F
