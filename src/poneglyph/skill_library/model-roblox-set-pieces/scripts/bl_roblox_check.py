"""bl_roblox_check - checks a model in Blender against what Roblox Studio expects, repairs the usual faults, exports it the
documented way and proves the export by reading it back.

blender -b --factory-startup -P bl_roblox_check.py -- model.glb                      report only
blender -b --factory-startup -P bl_roblox_check.py -- model.blend --fix --out model.fbx
blender -b --factory-startup -P bl_roblox_check.py -- body.fbx --avatar --out body_checked.fbx

input   .glb .gltf .fbx or .blend
--fix   applies location, rotation and scale of every mesh and armature, limits every vertex to 4 joints and normalises the
        weights. Nothing else is changed; everything it cannot repair stays a PROBLEM line.
--out   .fbx or .glb. Exported with the settings of the Roblox documentation, read back into an empty scene and compared
        (size, triangles, bones, joints per vertex). The last line says ROUND TRIP ok or what changed.
--avatar  also checks what a body for the avatar system needs: 15 meshes named <Part>_Geo, triangle budgets, bone order,
        attachments, cages, size.

Lines that start with PROBLEM must be fixed before the import into Studio. Lines with NOTE are things to know.
"""

import argparse
import sys

import bpy
from mathutils import Vector

A = argparse.ArgumentParser()
A.add_argument('model'), A.add_argument('--out'), A.add_argument('--fix', action='store_true')
A.add_argument('--avatar', action='store_true')
arg = A.parse_args(sys.argv[sys.argv.index('--') + 1 :])

LIMBS = [a + b for a in ('Left', 'Right') for b in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot')]
R15 = ['Head', 'UpperTorso', 'LowerTorso'] + LIMBS
PARENT = dict(HumanoidRootNode='Root', LowerTorso='HumanoidRootNode', UpperTorso='LowerTorso', Head='UpperTorso')
for side in ('Left', 'Right'):
    PARENT.update(
        {side + 'UpperArm': 'UpperTorso', side + 'LowerArm': side + 'UpperArm', side + 'Hand': side + 'LowerArm'}
    )
    PARENT.update(
        {side + 'UpperLeg': 'LowerTorso', side + 'LowerLeg': side + 'UpperLeg', side + 'Foot': side + 'LowerLeg'}
    )
BUDGET = dict(
    Head=4000, Torso=1750, LeftArm=1248, RightArm=1248, LeftLeg=1248, RightLeg=1248
)  # triangles of an avatar body
ATTACH = 'FaceCenter FaceFront Hat Hair LeftCollar RightCollar Neck BodyBack BodyFront Root WaistFront WaistBack WaistCenter RightShoulder RightGrip LeftShoulder LeftGrip RightFoot LeftFoot'.split()


def load(path):
    low = path.lower()
    if low.endswith('.blend'):
        bpy.ops.wm.open_mainfile(filepath=path)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if low.endswith(('.glb', '.gltf')):
            # without this switch the importer adds an 'Icosphere' mesh as bone shape, and the exporter would ship it as a loose part
            bpy.ops.import_scene.gltf(filepath=path, disable_bone_shape=True)
        elif hasattr(bpy.ops.wm, 'fbx_import'):
            bpy.ops.wm.fbx_import(filepath=path)
        else:
            bpy.ops.import_scene.fbx(filepath=path)
    u = bpy.context.scene.unit_settings  # Roblox: Unit System None, Rotation Degrees. 1 Blender unit is then 1 stud.
    u.system, u.system_rotation = 'NONE', 'DEGREES'
    bpy.context.view_layer.update()


def survey(tag):
    """numbers of the scene as it stands; returned for the comparison after the round trip"""
    sc = bpy.context.scene
    every = [o for o in sc.objects if o.type == 'MESH']
    cages = [o for o in every if o.name.endswith(('_OuterCage', '_InnerCage'))]
    atts = [o for o in sc.objects if o.name.endswith('_Att')]
    meshes = [o for o in every if o not in cages and o not in atts]
    arms = [o for o in sc.objects if o.type == 'ARMATURE']
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    tris, infl, problems, notes = {}, 0, [], []
    placed = walls = 0
    for o in meshes:
        me = o.data
        tris[o.name] = sum(len(p.vertices) - 2 for p in me.polygons)
        for v in me.vertices:
            w = o.matrix_world @ v.co
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
            infl = max(infl, sum(1 for g in v.groups if g.weight > 1e-4))
        wall = o.name.startswith('Collider_')  # invisible collision boxes need neither UVs nor a material
        walls += wall
        if len(me.uv_layers) != 1 and not wall:
            problems.append(f'{o.name}: {len(me.uv_layers)} UV maps, Studio reads one')
        if len(me.materials) != 1 and not wall:
            problems.append(
                f'{o.name}: {len(me.materials)} materials. A MeshPart shows one SurfaceAppearance: one material per mesh'
            )
        if tris[o.name] > 20000:
            problems.append(f'{o.name}: {tris[o.name]} triangles, a mesh may have 20,000')
        moved = (
            any(abs(s - 1) > 1e-4 for s in o.scale)
            or any(abs(r) > 1e-4 for r in o.rotation_euler)
            or o.location.length > 1e-4
        )
        if moved and arms:
            problems.append(
                f'{o.name}: location {tuple(round(v, 3) for v in o.location)}, rotation {tuple(round(r, 3) for r in o.rotation_euler)}, scale {tuple(round(s, 4) for s in o.scale)} not applied (Object > Apply > All Transforms, or --fix)'
            )
        placed += bool(moved and not arms)
        if not arms and any(abs(abs(s) - abs(o.scale[0])) > 1e-4 for s in o.scale):
            problems.append(f'{o.name}: scale {tuple(round(s, 4) for s in o.scale)} differs per axis; apply the scale')
        if any(m.type != 'ARMATURE' for m in o.modifiers):
            problems.append(
                f'{o.name}: modifiers '
                + ', '.join(m.name for m in o.modifiers if m.type != 'ARMATURE')
                + ' not applied; apply or delete them'
            )
        if arms and not any(m.type == 'ARMATURE' for m in o.modifiers):
            problems.append(
                f'{o.name} is not bound to the armature: a helper object? Delete it, or it arrives as a loose part'
            )
        if arg.avatar and any(len(p.vertices) > 4 for p in me.polygons):
            problems.append(f'{o.name}: faces with more than 4 corners; avatar bodies allow triangles and quads only')
    if not meshes:
        print(f'{tag} PROBLEM no meshes in the file')
        return dict(size=(0, 0, 0), tris=0, bones=0, infl=0, meshes=0)
    size = hi - lo
    feet, shins = [o for o in meshes if 'Foot' in o.name], [o for o in meshes if 'LowerLeg' in o.name]
    if (
        feet and shins
    ):  # a foot lies in front of its shin. Blender's front view looks along +Y, so a figure seen from the front faces -Y.
        mean_y = lambda os: (
            sum((o.matrix_world @ v.co).y for o in os for v in o.data.vertices) / sum(len(o.data.vertices) for o in os)
        )
        if mean_y(feet) - mean_y(shins) < -0.01 * size.z:
            print(
                f'{tag} the figure faces -Y in Blender: right. The export turns that into +Z of the file, as Roblox wants it.'
            )
        else:
            problems.append(
                'the figure does not face -Y in Blender (front view, numpad 1): turn it, apply the rotation, export again'
            )
    print(f'{tag} size x {size.x:.3f}  y {size.y:.3f}  z (up) {size.z:.3f}   lowest point z {lo.z:.3f}')
    print(f'{tag} meshes {len(meshes)}  triangles {sum(tris.values())}  most joints on one vertex {infl}')
    for n, t in sorted(tris.items()):
        print(f'{tag}   {n:<24} {t}')
    if infl > 4:
        problems.append(
            f'{infl} joints on one vertex, Studio keeps 4 (Weights > Limit Total 4, then Normalize All; or --fix)'
        )
    bones = {}
    for a in arms:
        bones = {b.name: (b.parent.name if b.parent else None) for b in a.data.bones}
        print(
            f'{tag} armature {a.name}: {len(bones)} bones, scale {tuple(round(s, 4) for s in a.scale)}, rotation {tuple(round(r, 3) for r in a.rotation_euler)}'
        )
        if any(abs(s - 1) > 1e-4 for s in a.scale) or any(abs(r) > 1e-4 for r in a.rotation_euler):
            problems.append(
                f'armature {a.name}: scale or rotation not applied. Bones must arrive with scale 1 and no rotation (--fix)'
            )
        if 'Root' in bones:
            head = a.matrix_world @ a.data.bones['Root'].head_local
            if head.length > 1e-3:
                problems.append(f'bone Root sits at {tuple(round(v, 3) for v in head)}, it must sit at 0, 0, 0')
        used = {g.name for o in meshes for g in o.vertex_groups}
        if 'Root' in used and any(
            g.group == o.vertex_groups['Root'].index and g.weight > 1e-4
            for o in meshes
            if 'Root' in o.vertex_groups
            for v in o.data.vertices
            for g in v.groups
        ):
            problems.append('vertices are weighted to the bone Root; Root must not move any vertex')
    if len(arms) > 1:
        problems.append(f'{len(arms)} armatures, one is expected')
    if 'LowerTorso' in bones and not 3.0 <= size.z <= 12.0:
        problems.append(
            f'the figure is {size.z:.3f} units tall. 1 unit is 1 stud and a character is about 5 to 6.5 studs: scale it by {5.7 / size.z:.4g} (or to the height you want) and apply the scale'
        )
    if bones and all(b in bones for b in ('LowerTorso', 'UpperTorso')):
        wrong = [f'{b} hangs on {bones[b]}, expected {p}' for b, p in PARENT.items() if b in bones and bones[b] != p]
        missing = [b for b in ['Root', 'HumanoidRootNode'] + R15 if b not in bones]
        if wrong:
            problems.append('R15 bone order: ' + '; '.join(wrong))
        if missing:
            problems.append('R15 bones missing: ' + ' '.join(missing))
    for m in bpy.data.materials:
        if not m.use_nodes or not m.users:
            continue
        for n in m.node_tree.nodes:
            if n.type != 'BSDF_PRINCIPLED':
                continue
            row = []
            for inp in ('Base Color', 'Metallic', 'Roughness', 'Normal'):
                s, img = n.inputs[inp], None
                if s.is_linked:
                    f = s.links[0].from_node
                    while f and f.type != 'TEX_IMAGE':
                        f = next((link.from_node for i in f.inputs for link in i.links), None)
                    img = f.image if f else None
                row.append(
                    f'{inp} '
                    + (
                        f'{img.size[0]}x{img.size[1]}'
                        if img
                        else (f'{s.default_value:.2f}' if inp in ('Metallic', 'Roughness') else 'no picture')
                    )
                )
                if img and max(img.size) > 4096:
                    problems.append(
                        f'{m.name}: texture {img.size[0]}x{img.size[1]}, Studio takes up to 4096 (Marketplace 2048)'
                    )
            print(f'{tag} material {m.name}: ' + ', '.join(row))
    if arg.avatar:
        geo = {o.name.replace('_Geo', ''): tris[o.name] for o in meshes if o.name.endswith('_Geo')}
        if [p for p in R15 if p not in geo]:
            problems.append(
                'avatar parts missing (15 meshes named <Part>_Geo): ' + ' '.join(p for p in R15 if p not in geo)
            )
        sums = dict(Head=geo.get('Head', 0), Torso=geo.get('UpperTorso', 0) + geo.get('LowerTorso', 0))
        for side in ('Left', 'Right'):
            sums[side + 'Arm'] = sum(geo.get(side + p, 0) for p in ('UpperArm', 'LowerArm', 'Hand'))
            sums[side + 'Leg'] = sum(geo.get(side + p, 0) for p in ('UpperLeg', 'LowerLeg', 'Foot'))
        for k, t in sums.items():
            if t > BUDGET[k]:
                problems.append(f'{k}: {t} triangles, the avatar budget is {BUDGET[k]}')
        if not (1.0 <= size.x <= 8.0 and 4.0 <= size.z <= 10.0 and 0.5 <= size.y <= 4.0):
            problems.append(
                f'body size {size.x:.2f} x {size.z:.2f} x {size.y:.2f} studs (width, height, depth) outside 1 x 4 x 0.5 to 8 x 10 x 4'
            )
        have = {o.name.replace('_Att', '') for o in atts}
        if [n for n in ATTACH if n not in have]:
            notes.append(
                'attachments missing (objects named <Name>_Att): '
                + ' '.join(n for n in ATTACH if n not in have)
                + '. Avatar Setup in Studio can add them.'
            )
        if len(cages) < 15:
            notes.append(
                f'{len(cages)} outer cages (<Part>_OuterCage), a body for layered clothing needs 15. Avatar Setup in Studio can add them.'
            )
    if placed:
        notes.append(
            f'{placed} objects carry their own position, rotation or even scale. That is fine for props: it keeps pivots and lets copies share one mesh. Import with Insert Using Scene Position.'
        )
    if walls:
        notes.append(
            f'{walls} collision boxes (Collider_...): make them invisible and solid in Studio, the _finish.luau script does it'
        )
    for p in problems:
        print(f'{tag} PROBLEM {p}')
    for n in notes:
        print(f'{tag} NOTE {n}')
    if not problems:
        print(f'{tag} no problems found')
    return dict(size=tuple(size), tris=sum(tris.values()), bones=len(bones), infl=infl, meshes=len(meshes))


def fix():
    """the repairs that are always safe"""
    sc = bpy.context.scene
    if not any(o.type == 'ARMATURE' for o in sc.objects):
        print('FIX nothing to do: without a rig, objects keep their placement (pivots and shared meshes)')
        return
    objs = [o for o in sc.objects if o.type in ('MESH', 'ARMATURE')]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = next((o for o in objs if o.type == 'ARMATURE'), objs[0])
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    arm = next((o for o in objs if o.type == 'ARMATURE' and 'Root' in o.data.bones), None)
    if arm and (arm.matrix_world @ arm.data.bones['Root'].head_local).length > 1e-4:  # the rig stood beside the origin
        off = arm.matrix_world @ arm.data.bones['Root'].head_local
        for o in objs:
            if o.parent not in objs:
                o.location -= off
        bpy.context.view_layer.update()
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        print('FIX moved the model so that the bone Root sits at 0, 0, 0')
    for o in objs:
        if o.type == 'MESH' and o.vertex_groups:
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
            bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    bpy.context.view_layer.update()
    print('FIX applied transforms of', len(objs), 'objects; limited weights to 4 joints and normalised them')


def export(path):
    if path.lower().endswith('.fbx'):
        bpy.ops.export_scene.fbx(
            filepath=path,
            use_selection=False,
            object_types={'ARMATURE', 'MESH', 'EMPTY'},
            apply_scale_options='FBX_SCALE_UNITS',  # Transform > Apply Scalings = FBX Unit Scale: 1 unit stays 1 stud
            axis_forward='-Z',  # -Z Forward, Y Up: a figure that faces -Y in Blender faces +Z in the file
            axis_up='Y',
            use_custom_props=True,  # Include > Custom Properties
            add_leaf_bones=False,  # Armature > Add Leaf Bones off, or every chain arrives with an extra joint
            bake_anim=False,  # switch on only for files that carry keyframes
            path_mode='COPY',
            embed_textures=True,  # Path Mode Copy + the small box beside it: the file carries its pictures
            mesh_smooth_type='FACE',
        )
        print(
            'NOTE .fbx carries colour and normal map only. Roughness and metalness: save them as PNG and set them on the SurfaceAppearance in Studio, or export .glb, which carries all four maps.'
        )
    else:
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_animations=False, export_yup=True)


load(arg.model)
a = survey('IN ')
if arg.fix:
    fix()
    a = survey('FIX')
if arg.out:
    export(arg.out)
    load(arg.out)
    b = survey('OUT')
    ok = True
    for k in a:
        same = all(abs(x - y) < 2e-3 * max(1, abs(x)) for x, y in zip(a[k], b[k])) if k == 'size' else a[k] == b[k]
        ok &= same
        print(f'ROUND TRIP {k}: {"same" if same else "CHANGED"}  {a[k]} -> {b[k]}')
    print('ROUND TRIP', 'ok' if ok else 'differs: read the lines above')
