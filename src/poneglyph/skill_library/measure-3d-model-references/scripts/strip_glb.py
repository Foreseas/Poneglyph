"""strip_glb.py in.glb out.glb - keeps meshes, materials and textures of a GLB; drops rig, animation and node transforms,
so every program shows the same thing: the meshes as they are stored."""

import json, struct, sys

b = open(sys.argv[1], 'rb').read()
n = struct.unpack('<I', b[12:16])[0]
js = json.loads(b[20 : 20 + n])
rest = b[20 + n :]
for k in ('skins', 'animations', 'cameras'):
    js.pop(k, None)
meshes = sorted({nd['mesh'] for nd in js.get('nodes', []) if 'mesh' in nd})
js['nodes'] = [dict(name=js['meshes'][m].get('name', f'mesh{m}'), mesh=m) for m in meshes]
js['scenes'] = [dict(nodes=list(range(len(meshes))))]
js['scene'] = 0
for m in js['meshes']:
    for p in m['primitives']:
        for a in [a for a in p['attributes'] if a.startswith(('JOINTS', 'WEIGHTS'))]:
            del p['attributes'][a]
        p.pop('targets', None)
    m.pop('weights', None)
t = json.dumps(js, separators=(',', ':')).encode()
t += b' ' * (-len(t) % 4)
open(sys.argv[2], 'wb').write(
    b[:8] + struct.pack('<I', 12 + 8 + len(t) + len(rest)) + struct.pack('<I', len(t)) + b'JSON' + t + rest
)
print(len(meshes), 'meshes kept')
