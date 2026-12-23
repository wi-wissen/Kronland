"""face_sheets.py: faces.png (strongest moment of every clip next to the neutral face), talk_strip.png, frames of a talking loop, versions.png (three models side by side)
   the camera follows the head, so the faces can be compared. usage: face_sheets.py faces|talk|loop|versions"""
import sys,os,bpy,math,mathutils
import scene as SC
from PIL import Image,ImageDraw,ImageFont
what=sys.argv[1]; F_=lambda s:ImageFont.load_default(size=s)
def load(f,smp):
    SC.reset(smp); s=bpy.context.scene; s.render.fps=30; bpy.ops.import_scene.gltf(filepath=f); s.render.threads=2
    arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    for t in arm.animation_data.nla_tracks: t.mute=True
    for o in list(bpy.data.objects):
        if o.type=='MESH' and not o.find_armature(): bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if m.node_tree and 'Principled BSDF' in m.node_tree.nodes: m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.3
    return arm
def pose(arm,c,f):
    act=[x for x in bpy.data.actions if x.name.startswith(c)][0]; arm.animation_data.action=act
    if act.slots: arm.animation_data.action_slot=act.slots[0]
    for b in arm.pose.bones: b.matrix_basis.identity()
    bpy.context.scene.frame_set(int(f))
def head(arm,off=(0,.075,.0),dy=0.):
    """centre of the face and the direction it looks (glTF axes: x left, y up, z front)"""
    n='Head' if 'Head' in arm.pose.bones else 'head'; b=arm.pose.bones[n]; M=arm.matrix_world@b.matrix; R=M.to_3x3()@arm.data.bones[n].matrix_local.to_3x3().inverted(); Z=R@mathutils.Vector((0,-1,0)); p=M.to_translation()+R@mathutils.Vector((0,-.05,off[1])); return (p.x,p.z+dy,-p.y),math.degrees(math.atan2(Z.x,-Z.y))
def shot(arm,c,f,H=520,h=.52,turn=-18,fix=None):
    pose(arm,c,f); p,y=head(arm); y=y+turn if fix is None else fix; p=p if fix is None else CEN; SC.shoot('t/_fs_%s.png'%what,y,p,h,(H,H)); return Image.open('t/_fs_%s.png'%what).convert('RGB')
def label(im,t): ImageDraw.Draw(im).text((12,8),t,fill=(70,45,40),font=F_(24)); return im
if what=='faces':
    a=load('orrin_new.glb',20); L=[('idle',0,'neutral (idle)'),('idle',63,'idle: blink'),('walk',20,'walk: attentive'),('run',6,'run: breathing'),('cheer',146,'cheer: laughing'),('attack',18,'attack: shouting'),('attack',0,'attack: teeth clenched'),('die',22,'die: pain'),('die',89,'die: eyes closed'),('talk',60,'talk')]
    I=[label(shot(a,c,f,fix=None),t) for c,f,t in L]; o=Image.new('RGB',(520*5,520*2))
    for i,m in enumerate(I): o.paste(m,(520*(i%5),520*(i//5)))
    o.save('faces.png')
if what=='talk':
    a=load('orrin_new.glb',20); I=[label(shot(a,'talk',f),'talk %.2f s'%(f/30)) for f in(0,10,26,37,60,86)]; o=Image.new('RGB',(520*6,520))
    for i,m in enumerate(I): o.paste(m,(520*i,0))
    o.save('talk_strip.png')
if what=='loop':
    a=load('orrin_new.glb',int(os.environ.get('SMP',6))); pose(a,'talk',0); CEN,_=head(a); CEN=(CEN[0],CEN[1]-.07,CEN[2]); os.makedirs('t/loop',exist_ok=True)
    for f in range(0,96,2): shot(a,'talk',f,H=560,h=.80,fix=-16).save('t/loop/%03d.png'%(f//2))
if what=='versions':
    R=[]
    for f,t in(('orrin_new.glb','master'),('raw_near.glb','near'),('raw_far.glb','far')):
        a=load(f,int(os.environ.get("SMP",20))); row=[]
        for c,fr,y,cc,h,H in(('idle',0,-18,None,.52,560),('cheer',146,-10,None,.52,560),('idle',0,-30,(0,.8,0),1.75,560),('run',7,-35,(0,.8,0),1.75,560),('attack',18,-35,(0,.8,0),1.9,560)):
            pose(a,c,fr); p,yy=head(a); SC.shoot('t/_fs_v.png',y+yy if cc is None else y,cc or p,h,(H,H)); im=Image.open('t/_fs_v.png').convert('RGB'); row.append(label(im,t) if not row else im)
        gs=Image.new('RGB',(200,560),(244,238,232))
        for i,(c,fr,H) in enumerate((('idle',0,150),('run',7,150),('idle',0,80),('cheer',146,80))): pose(a,c,fr); SC.shoot('t/_fs_v.png',-35,(0,.95,0),2.1,(H,H)); gs.paste(Image.open('t/_fs_v.png').convert('RGB'),((200-H)//2,(10,180,350,450)[i]))
        row.append(gs); o=Image.new('RGB',(sum(i.width for i in row),560)); X=0
        for i in row: o.paste(i,(X,0)); X+=i.width
        R.append(o)
    o=Image.new('RGB',(R[0].width,1680))
    for i,m in enumerate(R): o.paste(m,(0,560*i))
    o.save('versions.png')
