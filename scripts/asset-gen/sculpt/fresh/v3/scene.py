import bpy,numpy as np,math,mathutils
def reset(samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=samples; s.cycles.use_denoising=True; s.cycles.max_bounces=4
    s.view_settings.view_transform='Standard'; s.render.threads_mode='FIXED'; s.render.threads=2
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
    lp=nt.nodes.new('ShaderNodeLightPath'); bg2=nt.nodes.new('ShaderNodeBackground'); mx=nt.nodes.new('ShaderNodeMixShader')
    bg.inputs[0].default_value=(1,.93,.88,1); bg.inputs[1].default_value=.58; bg2.inputs[0].default_value=(.90,.84,.79,1)
    nt.links.new(lp.outputs[0],mx.inputs[0]);nt.links.new(bg.outputs[0],mx.inputs[1]);nt.links.new(bg2.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes['World Output'].inputs[0])
    return s
def sun(d,e,c,ang):
    l=bpy.data.lights.new('s','SUN'); l.energy=e;l.color=c;l.angle=math.radians(ang); o=bpy.data.objects.new('s',l); bpy.context.collection.objects.link(o)
    o.rotation_euler=mathutils.Vector(d).to_track_quat('-Z','Y').to_euler()
def lights(yaw):
    """camera-relative, like the sheet (every view lit the same)"""
    c,s=math.cos(yaw),math.sin(yaw)
    R=lambda v:(v[0]*c+v[2]*s, -(-v[0]*s+v[2]*c), v[1])
    sun(R((-.45,-.75,-.75)),2.6,(1,.95,.88),12)
    sun(R((.9,-.35,.35)),1.6,(.75,.82,1),15)
def material(name,rough=.6,spec=.35,sss=0,attr=None,img=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=spec
    if attr: n=nt.nodes.new('ShaderNodeVertexColor');n.layer_name=attr
    else: n=nt.nodes.new('ShaderNodeTexImage');n.image=img
    nt.links.new(n.outputs[0],b.inputs['Base Color'])
    if sss: b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=(1,.35,.2);b.inputs['Subsurface Scale'].default_value=.02
    return m
def addmesh(name,V,F,col,mat):
    """V in glTF axes (x right, y up, z front) metres"""
    me=bpy.data.meshes.new(name); P=np.stack([V[:,0],-V[:,2],V[:,1]],1).astype(np.float32)
    me.vertices.add(len(P));me.vertices.foreach_set('co',P.ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32)); me.polygons.foreach_set('loop_total',np.full(len(F),3,np.int32)); me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    if col is not None:
        a=me.color_attributes.new('c','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel())
    me.materials.append(mat); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o
def shoot(path,yaw,center,scale,res):
    """yaw 0 front, 90 = camera at +x (sees his left side)"""
    s=bpy.context.scene
    for o in list(s.objects):
        if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o)
    y=math.radians(yaw); lights(y)
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=scale; o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);s.camera=o
    d=(math.sin(y),-math.cos(y),0.0); C=(center[0],-center[2],center[1])
    o.location=[C[i]+d[i]*5 for i in range(3)]; o.rotation_euler=(math.pi/2,0,y)
    s.render.resolution_x,s.render.resolution_y=res; s.render.filepath=path; bpy.ops.render.render(write_still=True)
