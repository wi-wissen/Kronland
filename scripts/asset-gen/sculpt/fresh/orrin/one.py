"""one.py clip:frame:yaw:cx:cy:h ... : close looks at single frames of the finished GLB"""
import sys,bpy
a=sys.argv[1:]; import scene as SC
from PIL import Image
import os; SC.reset(int(os.environ.get('SMP',14))); s=bpy.context.scene; s.render.fps=30; bpy.ops.import_scene.gltf(filepath=os.environ.get('GLB','orrin_new.glb')); s.render.threads=2
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for t in arm.animation_data.nla_tracks: t.mute=True
for o in list(bpy.data.objects):
    if o.type=='MESH' and not o.find_armature(): bpy.data.objects.remove(o)
I=[]
for k in a:
    c,f,y,cx,cy,h=k.split(':'); act=[x for x in bpy.data.actions if x.name.startswith(c)][0]; arm.animation_data.action=act
    if act.slots: arm.animation_data.action_slot=act.slots[0]
    for b in arm.pose.bones: b.matrix_basis.identity()
    s.frame_set(int(f)); import math; yy=math.radians(float(y)); SC.shoot('t/_one%d.png'%os.getpid(),float(y),(float(cx)*math.cos(yy),float(cy),float(cx)*math.sin(yy)*1.),float(h),(int(os.environ.get('RES',640)),)*2); I.append(Image.open('t/_one%d.png'%os.getpid()).convert('RGB'))
n=min(4,len(I)); o=Image.new('RGB',(int(os.environ.get('RES',640))*n,int(os.environ.get('RES',640))*((len(I)+n-1)//n)))
for i,m in enumerate(I): o.paste(m,(int(os.environ.get('RES',640))*(i%n),int(os.environ.get('RES',640))*(i//n)))
o.save(os.environ.get('OUT','t/one.png'))
