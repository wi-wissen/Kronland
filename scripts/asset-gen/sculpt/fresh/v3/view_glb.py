"""view_glb.py file out samples views[:y0_y1_x0_x1[:H]] ...   renders a GLB beside the sheet"""
import sys,bpy,numpy as np
f,out,smp=sys.argv[1],sys.argv[2],int(sys.argv[3]); a=sys.argv[4:]; sys.argv=['x','o','1','f']
import scene as SC, run_body as RB
SC.reset(smp); bpy.ops.import_scene.gltf(filepath=f); RB.VW['h']=(38,None,270); RB.VW['q']=(38,None,1120)
for m in bpy.data.materials:
    if m.node_tree and 'Principled BSDF' in m.node_tree.nodes: m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.3
for o in bpy.data.objects:
    if o.type=="MESH": o.shadow_terminator_shading_offset=.15; o.shadow_terminator_geometry_offset=.1
for i,s in enumerate(a):
    p=s.split(':'); RB.shots(out+'_%d'%i if len(a)>1 else out,900 if len(p)<3 else int(p[2]),p[0].split(','),[int(k) for k in p[1].split('_')] if len(p)>1 and p[1] else None)
