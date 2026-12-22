"""Quick look at the dense sculpt: vertex colours, Cycles on the CPU."""
import bpy, sys, numpy as np, math
from mathutils import Vector


def scene(meshes, sun=3.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.80, 0.85, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
    for (rx, rz, e, c) in ((50, 35, sun, (1, .95, .86)), (60, -120, sun * .35, (.8, .9, 1))):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.angle = .35; l.color = c
        o = bpy.data.objects.new('s', l); o.rotation_euler = (math.radians(rx), 0, math.radians(rz)); sc.collection.objects.link(o)
    for name, v, f, c, gloss in meshes:
        me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.loops.add(len(f) * 3); me.polygons.add(len(f))
        z = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)  # to Blender: Z up
        me.vertices.foreach_set('co', z.ravel()); me.loops.foreach_set('vertex_index', f.ravel().astype(np.int32))
        me.polygons.foreach_set('loop_start', np.arange(0, len(f) * 3, 3)); me.polygons.foreach_set('loop_total', np.full(len(f), 3))
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.update()
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        lin = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        a.data.foreach_set('color', np.concatenate([lin, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        n = m.node_tree.nodes.new('ShaderNodeVertexColor'); n.layer_name = 'Col'
        m.node_tree.links.new(n.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8 - .6 * gloss
        b.inputs['Specular IOR Level'].default_value = .25 + .5 * gloss
        me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new(name, me))
    return sc


def shoot(sc, out, target, dist, az, el=5, size=(700, 700), fov=22):
    cd = bpy.data.cameras.new('c'); cd.angle = math.radians(fov); o = bpy.data.objects.new('c', cd); sc.collection.objects.link(o)
    a, e = math.radians(az), math.radians(el); t = Vector((target[0], -target[2], target[1]))
    o.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    o.rotation_euler = (t - o.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


def sheet(parts, out, target, dist, views=((0, 5), (40, 5), (90, 5), (180, 8)), size=(480, 540), fov=22):
    from PIL import Image
    ms = []
    for p in parts:
        v, f = p.mesh(); n = p.normal(v, detail=True); ms.append((p.name, v, f, np.clip(p.color(v, n), 0, 1).astype(np.float32), p.gloss))
        print(p.name, len(f))
    sc = scene(ms); im = Image.new('RGB', (size[0] * len(views), size[1]))
    for i, (az, el) in enumerate(views):
        shoot(sc, f'/tmp/_v{i}.png', target, dist, az, el, size, fov); im.paste(Image.open(f'/tmp/_v{i}.png').convert('RGB'), (i * size[0], 0))
    im.save(out)
