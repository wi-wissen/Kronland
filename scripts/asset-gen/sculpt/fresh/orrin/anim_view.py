"""anim_view.py clip out n H [views]: contact sheet from the finished GLB (imported, not from the script)"""
import sys,bpy,math
clip,out,n,H=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); views=(sys.argv[5] if len(sys.argv)>5 else 'f,s,b').split(','); smp=int(sys.argv[6]) if len(sys.argv)>6 else 10
import scene as SC
from PIL import Image,ImageDraw
SC.reset(smp); s=bpy.context.scene; s.render.fps=30; s.render.threads=2; bpy.ops.import_scene.gltf(filepath='orrin_new.glb')
for m in bpy.data.materials:
    if m.node_tree and 'Principled BSDF' in m.node_tree.nodes: m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.3
for o in list(bpy.data.objects):
    if o.type=='MESH' and not o.find_armature(): bpy.data.objects.remove(o)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; act=bpy.data.actions[clip] if clip in bpy.data.actions else [a for a in bpy.data.actions if a.name.startswith(clip)][0]
for t in arm.animation_data.nla_tracks: t.mute=True
arm.animation_data.action=act
if hasattr(act,'slots') and act.slots: arm.animation_data.action_slot=act.slots[0]
for b in arm.pose.bones: b.matrix_basis.identity()
from bpy import data
bpy.ops.mesh.primitive_plane_add(size=20); pl=bpy.context.object; pl.location=(0,0,-.001); mt=bpy.data.materials.new('g');mt.use_nodes=True;mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.55,.52,.49,1);mt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1;pl.data.materials.append(mt)
f0,f1=act.frame_range; N=f1-f0; HH=2.3 if clip=='cheer' else 1.9 if clip=='attack' else 1.75; W=int(H*dict(cheer=.72,attack=1.0,die=1.45).get(clip,.86)); im=Image.new('RGB',(W*n,H*len(views)))
SCL=HH*max(1.,W/H); ZC=dict(die=.3).get(clip,.05); fr=[f0+round(N*i/(n-(clip=='die'))) for i in range(n)]

for j,v in enumerate(views):
    yaw=dict(f=0,s=-90,b=180,q=35,l=90)[v]
    for i,f in enumerate(fr):
        s.frame_set(int(f)); SC.shoot('t/_%s.png'%clip,yaw,(0,HH/2-.06,ZC if v!='f' else 0),SCL,(W,H)); im.paste(Image.open('t/_%s.png'%clip),(W*i,H*j)); ImageDraw.Draw(im).text((W*i+4,H*j+3),'%d'%int(f-f0),fill=(60,40,40))
im.save(out)
