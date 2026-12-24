"""glbview.py file out samples[:clip:frame] H view:y0_y1_x0_x1[:headyaw] ... : GLB beside the sheet, same scale"""
import sys,os,bpy,math
f,out,smp,H=sys.argv[1],sys.argv[2],sys.argv[3].split(':'),int(sys.argv[4]); a=sys.argv[5:]
import scene as SC, parts as A
from PIL import Image
SC.reset(int(smp[0])); bpy.context.scene.render.fps=30; bpy.ops.import_scene.gltf(filepath=f)
for m in bpy.data.materials:
    if m.node_tree and 'Principled BSDF' in m.node_tree.nodes: m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.3
arm=[o for o in bpy.data.objects if o.type=='ARMATURE']
for o in list(bpy.data.objects):
    if o.type=='MESH': 
        if arm and not o.find_armature(): bpy.data.objects.remove(o); continue
        o.shadow_terminator_shading_offset=.15; o.shadow_terminator_geometry_offset=.1
if arm:
    for t in arm[0].animation_data.nla_tracks: t.mute=True
    act=[x for x in bpy.data.actions if x.name.startswith(smp[1])][0]; arm[0].animation_data.action=act
    if act.slots: arm[0].animation_data.action_slot=act.slots[0]
    bpy.context.scene.frame_set(int(smp[2]))
import importlib.util
sys.argv=['x']; sp=importlib.util.spec_from_file_location('q','t/quick.py'); Q=importlib.util.module_from_spec(sp); sp.loader.exec_module(Q); Q.SC=SC
I=[Q.shot('t/_g%s.png'%os.getpid(),s.split(':')[0],[int(k) for k in s.split(':')[1].split('_')],H) for s in a]; Q.stack(I,out); print('fin')
