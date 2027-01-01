"""bl_render - renders a model in Blender with a fixed straight-on camera, so that two models can be compared pixel by pixel.

blender -b --factory-startup -P bl_render.py -- model.glb out_prefix [options]      writes out_prefix_0.png, _1.png, ... (one per view)

--span a:b      shares of the height of the file that become 0 and 1 (default 0:1 = lowest point to highest point).
                Give both models the span between the SAME two landmarks (soles and chin, chin and crown), measured in each file.
--window=x0:x1,y0:y1   what the camera sees, in units of the span (default -0.6:0.6,-0.05:1.25). x = 0 is the middle of the model.
--views 0,40,90 degrees around the vertical axis (0 = front, 90 = the model's left side, 180 = back)
--size 900      width of the picture in pixels; the height follows the window
--albedo        painted colour only, no light: compares the PAINT apart from the form
--nometal       metal value 0 on every material. A converted file may carry "specular 0.5" in the metal channel; its skin then
                renders half metallic and darker than it is painted, and you would darken your own paint for nothing.
--clay          one grey material on everything: compares the FORM apart from the paint
--drop a+b      leave out objects whose name contains one of these (hair that hides a face, a coat that hides a body)
--keep-pose     keep rig and node transforms. Default: every mesh as it is stored (bind pose), which is what the other tools measure.

The background is transparent, the light is the same in every call. Works with .glb, .gltf and .fbx.
"""

import argparse
import math
import sys

import bpy
from mathutils import Matrix, Vector

A = argparse.ArgumentParser()
A.add_argument('model'), A.add_argument('out')
A.add_argument('--span', default='0:1'), A.add_argument('--window', default='-0.6:0.6,-0.05:1.25')
A.add_argument('--views', default='0,40,90'), A.add_argument('--size', type=int, default=900)
A.add_argument('--albedo', action='store_true'), A.add_argument('--nometal', action='store_true')
A.add_argument('--clay', action='store_true'), A.add_argument('--keep-pose', action='store_true')
A.add_argument('--drop', default='')
a = A.parse_args(sys.argv[sys.argv.index('--') + 1 :])
(x0, x1), (y0, y1) = ([float(v) for v in p.split(':')] for p in a.window.split(','))
s0, s1 = (float(v) for v in a.span.split(':'))

bpy.ops.wm.read_factory_settings(use_empty=True)
if a.model.lower().endswith('.fbx'):
    bpy.ops.wm.fbx_import(filepath=a.model) if hasattr(bpy.ops.wm, 'fbx_import') else bpy.ops.import_scene.fbx(
        filepath=a.model
    )
else:
    bpy.ops.import_scene.gltf(filepath=a.model, disable_bone_shape=True)
sc = bpy.context.scene
drop = [d.lower() for d in a.drop.split('+') if d]
for o in list(sc.objects):
    if o.type == 'MESH' and any(d in o.name.lower() for d in drop):
        bpy.data.objects.remove(o)
meshes = [o for o in sc.objects if o.type == 'MESH']
if not a.keep_pose:
    for o in meshes:
        o.animation_data_clear()
        for m in list(o.modifiers):
            if m.type == 'ARMATURE':
                o.modifiers.remove(m)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in list(sc.objects):
        if o.type != 'MESH':
            bpy.data.objects.remove(o)
bpy.context.view_layer.update()
pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
lo = Vector([min(p[k] for p in pts) for k in range(3)])
hi = Vector([max(p[k] for p in pts) for k in range(3)])
H = hi.z - lo.z  # after the import the model stands up along Z and looks along -Y
base, unit = lo.z + s0 * H, (s1 - s0) * H
xc, yc = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
print(
    'FRAME height of the file',
    round(H, 4),
    ' span starts at',
    round(base - lo.z, 4),
    ' unit',
    round(unit, 4),
    ' meshes',
    len(meshes),
)

piv = bpy.data.objects.new('pivot', None)
sc.collection.objects.link(piv)
piv.location = (xc, yc, 0)
bpy.context.view_layer.update()
for o in list(sc.objects):
    if o.parent is None and o is not piv:
        o.parent = piv
        o.matrix_parent_inverse = piv.matrix_world.inverted()

for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    nt = m.node_tree
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not p or not out:
        continue
    if a.nometal:
        for link in list(p.inputs['Metallic'].links):
            nt.links.remove(link)
        p.inputs['Metallic'].default_value = 0
    if a.albedo:
        e = nt.nodes.new('ShaderNodeEmission')
        src = p.inputs['Base Color']
        if src.is_linked:
            nt.links.new(src.links[0].from_socket, e.inputs[0])
        else:
            e.inputs[0].default_value = src.default_value
        nt.links.new(e.outputs[0], out.inputs['Surface'])
if a.clay:
    clay = bpy.data.materials.new('clay')
    clay.use_nodes = True
    b = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.62, 0.62, 0.62, 1)
    b.inputs['Roughness'].default_value = 0.85
    for o in meshes:
        o.data.materials.clear()
        o.data.materials.append(clay)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
wd, ht = (x1 - x0) * unit, (y1 - y0) * unit
cam.data.type = 'ORTHO'
cam.data.ortho_scale = max(wd, ht)
cam.data.clip_start, cam.data.clip_end = 0.01 * unit, 1000 * unit
cam.location = (xc + (x0 + x1) / 2 * unit, yc - 50 * unit, base + (y0 + y1) / 2 * unit)
cam.rotation_euler = (math.radians(90), 0, 0)


def sun(d, energy, color=(1, 1, 1)):
    L = bpy.data.lights.new('sun', 'SUN')
    L.energy, L.color, L.angle = energy, color, math.radians(12)
    o = bpy.data.objects.new('sun', L)
    sc.collection.objects.link(o)
    o.rotation_euler = Vector(d).normalized().to_track_quat('Z', 'Y').to_euler()


sun((-0.5, -0.75, 0.75), 3.2), sun((0.8, -0.5, 0.15), 1.0, (0.9, 0.95, 1)), sun((0.2, 0.6, 0.5), 1.4)
w = bpy.data.worlds.new('world')
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.86, 0.88, 0.93, 1), 0.55
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = a.size, int(a.size * ht / wd), 100
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'  # no film look: colours come out as they are painted
try:
    sc.view_settings.look = 'None'
except Exception:
    pass
for name in (
    'BLENDER_EEVEE',
    'BLENDER_EEVEE_NEXT',
    'CYCLES',
):  # the name of the fast engine changed between Blender versions
    try:
        sc.render.engine = name
        break
    except Exception:
        continue
if sc.render.engine == 'CYCLES':
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 48, True, 'CPU'
for i, v in enumerate(float(v) for v in a.views.split(',')):
    piv.rotation_euler = (0, 0, -math.radians(v))
    sc.render.filepath = f'{a.out}_{i}.png'
    bpy.ops.render.render(write_still=True)
    print('WROTE', sc.render.filepath)
