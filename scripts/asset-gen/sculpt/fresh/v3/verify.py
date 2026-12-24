"""verify.py: measure in the finished GLB as imported by Blender: loop closure, stance slide, hammer contact, head rigidity"""
import bpy,numpy as np
from scipy.spatial.transform import Rotation
import asm
s=bpy.context.scene; bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.fps=30; bpy.ops.import_scene.gltf(filepath='smith_v3.glb',merge_vertices=False)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; ob=[o for o in bpy.data.objects if o.type=='MESH' and o.find_armature()][0]
for t in arm.animation_data.nla_tracks: t.mute=True
nm=np.array(asm.NAMES)[asm.assemble()['id']]; print('verts',len(ob.data.vertices),len(nm),'bones',len(arm.data.bones),'tris',len(ob.data.polygons)); K=4*1.55/1183/4
def pts(f):
    s.frame_set(f); e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh(); v=np.empty(len(m.vertices)*3,'f4'); m.vertices.foreach_get('co',v); e.to_mesh_clear(); return v.reshape(-1,3)@np.array(e.matrix_world)[:3,:3].T+np.array(e.matrix_world)[:3,3]
for a in bpy.data.actions:
    arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    for b in arm.pose.bones: b.matrix_basis.identity()
    f0,f1=[int(round(x)) for x in a.frame_range]; Y=[pts(f) for f in range(f0,f1+1)]; hd=np.isin(nm,('skin','beard','brow','eye','ear','hair','cuff','dome')); d=[np.linalg.norm(y[hd][::7]-y[hd][3],axis=1) for y in Y]
    out=dict(sec=round((f1-f0)/30,2),loop_mm=round(float(np.abs(Y[0]-Y[-1]).max()*1000),3),head_deform_mm=round(float(np.abs(np.array(d)-d[0]).max()*1000),3),min_z_mm=round(float(min(y[nm=='sole'][:,2].min() for y in Y)*1000),1))
    if a.name.startswith('hammer'): out['gap_mm']=[(f,round(float((Y[f][nm=='hammer'][:,2].min()-Y[f][nm=='hot'][:,2].max())*1000),1)) for f in range(27,33)]
    else: out['props_size_mm']=round(float(max(np.ptp(Y[3][np.isin(nm,(k,))],axis=0).max() for k in('anvil','block','tongs','hot'))*1000),2)
    print(a.name,out,flush=True)
