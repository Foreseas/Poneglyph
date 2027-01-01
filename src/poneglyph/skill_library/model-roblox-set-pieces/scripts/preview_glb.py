#!/usr/bin/env python3
"""Render a GLB/glTF to one contact sheet so that you can look at what you built. numpy + Pillow only.

python preview_glb.py model.glb -o sheet.png                       front, 3/4, side, back with textures
python preview_glb.py model.glb -o face.png --focus Head --views 0,35,90
python preview_glb.py model.glb -o wire.png --mode wire            triangle density
python preview_glb.py model.glb -o parts.png --mode parts          one colour per mesh, with a legend
python preview_glb.py gate.glb -o gate.png --avatar 5.5            adds a grey 5.5-stud figure for scale
python preview_glb.py model.glb -o run.png --pose run              bends an R15 rig (run, reach, sit) to reveal gaps
python preview_glb.py scene.glb -o tent.png --only Tent            draws only meshes or materials with this text in the name
Views are yaw angles in degrees (0 = front, 90 = the model's left side, 180 = back); 30:20 adds a pitch of 20.
"""

import argparse, sys
import numpy as np
from PIL import Image, ImageDraw
from meshkit import box, ball, rasterize, read_model, rot, unit

PAL = np.array(
    [
        [214, 96, 77],
        [67, 147, 195],
        [146, 197, 90],
        [244, 180, 80],
        [150, 110, 190],
        [90, 190, 180],
        [220, 120, 170],
        [120, 130, 150],
        [230, 210, 90],
        [100, 160, 100],
        [200, 140, 100],
        [110, 110, 220],
    ],
    float,
)
BG = np.array([226, 229, 235.0])
POSES = {
    'run': dict(
        LeftUpperArm=('x', 45),
        LeftLowerArm=('x', -70),
        RightUpperArm=('x', -50),
        RightLowerArm=('x', -80),
        LeftUpperLeg=('x', -60),
        LeftLowerLeg=('x', 70),
        RightUpperLeg=('x', 30),
        RightLowerLeg=('x', 45),
        UpperTorso=('y', 12),
        Head=('y', -12),
    ),
    'reach': dict(
        LeftUpperArm=('z', 75),
        LeftLowerArm=('z', 30),
        RightUpperArm=('z', 38),
        RightLowerArm=('x', -90),
        Head=('x', 18),
        UpperTorso=('z', -8),
        LeftFoot=('x', 20),
    ),
    'sit': dict(
        LeftUpperLeg=('x', -85),
        RightUpperLeg=('x', -85),
        LeftLowerLeg=('x', 88),
        RightLowerLeg=('x', 88),
        LeftUpperArm=('z', -38),
        RightUpperArm=('z', 38),
        Head=('y', 40),
    ),
}


def dummy(h):
    """Plain figure of h studs: only a yardstick."""
    k = h / 5.5
    m = box((1.9, 1.9, 0.95), 0.2, 2, (0, 2.9, 0)) + ball(0.62, 14, 8, (0, 4.75, 0))
    for x in (-0.5, 0.5):
        m = m + box((0.85, 2.0, 0.9), 0.2, 2, (x, 1.0, 0)) + box((0.7, 1.9, 0.8), 0.2, 2, (x * 2.7, 2.9, 0))
    return m.scale(k)


def axes(up='y', turn=0.0):
    """Rotation that stands a file upright: up = the axis that points up in the file, turn = degrees around it."""
    return rot('y', turn) @ {'y': np.eye(3), 'z': rot('x', -90), '-z': rot('x', 90), 'x': rot('z', 90)}[up]


def gather(path, pose, focus, avatar, walls=False, only=None, up='y', turn=0.0):
    js, parts, ims = read_model(path, {k: rot(*q) for k, q in POSES[pose].items()} if pose in POSES else pose)
    tex = {}

    def image(ref, mode):
        if ref is None:
            return None
        src = js['textures'][ref['index']].get('source')
        if src is None:
            return None
        if (src, mode) not in tex:
            tex[src, mode] = np.asarray(ims[src].convert(mode), np.float32)
        return tex[src, mode]

    mats = []
    for m in js.get('materials', []) + [{}]:
        p = m.get('pbrMetallicRoughness', {})
        mats.append(
            dict(
                base=image(p.get('baseColorTexture'), 'RGB'),
                mr=image(p.get('metallicRoughnessTexture'), 'RGB'),
                nrm=image(m.get('normalTexture'), 'RGB'),
                emi=image(m.get('emissiveTexture'), 'RGB'),
                factor=np.array(p.get('baseColorFactor', (1, 1, 1, 1))[:3], float) ** (1 / 2.2),
                rough=p.get('roughnessFactor', 1.0),
                metal=p.get('metallicFactor', 1.0),
            )
        )
    parts = [p for p in parts if not p['name'].startswith('Collider_')] if not walls else parts
    if only:
        label = lambda p: p['name'] + ' ' + (js['materials'][p['mat']].get('name', '') if p['mat'] is not None else '')
        parts = [p for p in parts if only.lower() in label(p).lower()] or sys.exit(
            f'no mesh or material contains "{only}"'
        )
    names = list(dict.fromkeys(p['name'] for p in parts))
    V, F, N, UV, mi, pi, o = [], [], [], [], [], [], 0
    for p in parts:
        n = p['N'] if p['N'] is not None else np.zeros_like(p['V'])
        V.append(p['V'])
        F.append(p['F'] + o)
        N.append(n)
        UV.append(p['UV'] if p['UV'] is not None else np.zeros((len(p['V']), 2)))
        mi.append(np.full(len(p['F']), p['mat'] if p['mat'] is not None else len(mats) - 1))
        pi.append(np.full(len(p['F']), names.index(p['name'])))
        o += len(p['V'])
    V, N = np.vstack(V) @ axes(up, turn).T, [np.vstack(N) @ axes(up, turn).T]
    lo, hi = V.min(0), V.max(0)
    size, tris = hi - lo, sum(len(q) for q in F)
    if focus:
        if ':' in focus:
            a, b = (float(q) for q in focus.split(':'))
            s = np.ptp(V[:, 1])
            s = s if max(a, b) <= 1 else 1
            y0, y1 = lo[1] + a * s, lo[1] + b * s
            k = (V[:, 1] >= y0) & (V[:, 1] <= y1)
        else:
            k = np.concatenate([np.full(len(p['V']), focus.lower() in p['name'].lower()) for p in parts])
        if not k.any():
            sys.exit(f'nothing matches --focus {focus}; parts: {", ".join(names)}')
        lo, hi = V[k].min(0), V[k].max(0)
    if avatar:
        d = dummy(avatar)
        d.move(hi[0] + avatar * 0.35, V[:, 1].min(), (V[:, 2].min() + V[:, 2].max()) / 2 if not focus else 0)
        n = d.normals(True)
        V = np.vstack([V, d.V])
        F.append(d.F + o)
        N.append(n)
        UV.append(np.zeros((len(d.V), 2)))
        mi.append(np.full(len(d.F), -2))
        pi.append(np.full(len(d.F), len(names)))
        hi = np.maximum(hi, d.V.max(0))
        lo = np.minimum(lo, d.V.min(0))
    return dict(
        size=size,
        tris=tris,
        V=V,
        F=np.vstack(F),
        N=np.vstack(N),
        UV=np.vstack(UV),
        mi=np.concatenate(mi),
        pi=np.concatenate(pi),
        mats=mats,
        names=names,
        lo=lo,
        hi=hi,
    )


def shot(S, yaw, pitch, size, mode, ss=2):
    W, H = size[0] * ss, size[1] * ss
    a, p = np.radians(yaw), np.radians(pitch)
    R = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]]) @ np.array(
        [[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]
    )
    V = S['V'] @ R.T
    F = S['F']
    c = (S['lo'] + S['hi']) / 2 @ R.T
    e = S['hi'] - S['lo']
    rad = np.hypot(e[0], e[2])
    s = min(W / max(rad, 1e-9), H / max(e[1] * np.cos(p) + rad * abs(np.sin(p)), 1e-9)) * 0.95
    P = np.stack([(V[:, 0] - c[0]) * s + W / 2, H / 2 - (V[:, 1] - c[1]) * s, -V[:, 2]], 1)
    _, tb, b1, b2 = rasterize(P, F, W, H)
    hit = np.nonzero(tb >= 0)[0]
    t = tb[hit]
    B = np.stack([1 - b1[hit] - b2[hit], b1[hit], b2[hit]], 1)
    f = F[t]
    fn = unit(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
    n = unit(np.einsum('nk,nkj->nj', B, (S['N'] @ R.T)[f]))
    weak = np.linalg.norm(n, axis=1) < 0.5
    n[weak] = fn[t][weak]
    back = fn[t][:, 2] < 0
    col = np.full((len(hit), 3), 178.0)
    rough, metal, emi = np.full(len(hit), 0.8), np.zeros(len(hit)), np.zeros((len(hit), 3))
    if mode == 'parts':
        col = PAL[S['pi'][t] % len(PAL)] * 0.8 + 40
    elif mode == 'color':
        uv = np.einsum('nk,nkj->nj', B, S['UV'][f])
        mt = S['mi'][t]
        for i in np.unique(mt):
            k = np.nonzero(mt == i)[0]
            if i == -2:
                col[k] = 150
                continue
            M = S['mats'][i]
            look = lambda im: im[
                ((uv[k, 1] % 1) * im.shape[0]).astype(int).clip(0, im.shape[0] - 1),
                ((uv[k, 0] % 1) * im.shape[1]).astype(int).clip(0, im.shape[1] - 1),
            ]
            col[k] = (look(M['base']) if M['base'] is not None else 255) * M['factor']
            if M['mr'] is not None:
                q = look(M['mr']) / 255
                rough[k], metal[k] = q[:, 1] * M['rough'], q[:, 2] * M['metal']
            elif M['base'] is None:
                metal[k] = 0
            if M['emi'] is not None:
                emi[k] = look(M['emi'])
            if M['nrm'] is not None:
                T = F[t[k]]
                e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
                q1, q2 = S['UV'][T[:, 1]] - S['UV'][T[:, 0]], S['UV'][T[:, 2]] - S['UV'][T[:, 0]]
                det = q1[:, 0] * q2[:, 1] - q1[:, 1] * q2[:, 0]
                sg = np.where(det < 0, -1, 1)[:, None]
                tu, tv = unit((e1 * q2[:, 1:] - e2 * q1[:, 1:]) * sg), unit((e2 * q1[:, :1] - e1 * q2[:, :1]) * sg)
                m = look(M['nrm']) / 127.5 - 1
                n[k] = unit(tu * m[:, :1] - tv * m[:, 1:2] + n[k] * np.maximum(m[:, 2:], 0.05))
    n = np.where(n[:, 2:3] < 0, n * [1, 1, -0.2], n)
    n = unit(n)
    key, fill, rim = unit([-0.5, 0.75, 0.75]), unit([0.8, 0.15, 0.5]), unit([0.2, 0.5, -0.6])
    hlf = unit(key + [0, 0, 1])
    sh = (
        0.40
        + 0.16 * n[:, 1]
        + 0.62 * np.clip(n @ key, 0, 1)
        + 0.20 * np.clip(n @ fill, 0, 1)
        + 0.25 * np.clip(n @ rim, 0, 1)
    )
    gloss = (1 - rough).clip(0, 1)
    spec = (np.clip(n @ hlf, 0, 1) ** (6 + 90 * gloss**2)) * (0.10 + 0.9 * gloss) * (0.35 + 0.65 * metal)
    env = metal * gloss * (0.35 + 0.5 * np.clip(n[:, 1], 0, 1))
    out = col * (sh * (1 - 0.45 * metal * gloss))[:, None] + (spec * 190)[:, None] + col * env[:, None]
    out += col * emi.max(1, keepdims=True) / 255  # like Roblox: glow = mask x colour map, so dark spots cannot glow
    if mode == 'wire':  # pixel distance to the nearest edge, about 1 px wide lines
        q = P[F]
        area = np.abs(
            (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1])
            - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])
        )
        edge = np.stack([np.hypot(*(q[:, (k + 1) % 3, :2] - q[:, (k + 2) % 3, :2]).T) for k in range(3)], 1)
        d = (B * (area[:, None] / np.maximum(edge, 1e-6))[t]).min(1)
        out = np.where((d < 1.1)[:, None], out * 0.42, out)
    if mode in ('clay', 'wire', 'parts') and back.any():
        out[back] = out[back] * 0.3 + np.array([200, 30, 60]) * 0.7  # visible back faces are errors
    im = np.empty((H * W, 3))
    im[:] = BG
    im[hit] = out.clip(0, 255)
    return Image.fromarray(im.reshape(H, W, 3).astype(np.uint8)).resize(size, Image.LANCZOS), s / ss


def sheet(
    path,
    out,
    views='0,40,90,180',
    mode='color',
    size=(460, 700),
    focus=None,
    avatar=0,
    pose='rest',
    cols=0,
    walls=False,
    only=None,
    up='y',
    turn=0.0,
):
    S = gather(path, pose, focus, avatar, walls, only, up, turn)
    shots = []
    for v in views.split(','):
        y, _, p = v.partition(':')
        im, s = shot(S, float(y), float(p or 0), size, mode)
        d = ImageDraw.Draw(im)
        L = next((q for q in (100, 50, 20, 10, 5, 2, 1, 0.5, 0.2, 0.1) if q * s < size[0] * 0.4), 0.1)
        d.line([(12, size[1] - 14), (12 + L * s, size[1] - 14)], fill=(40, 44, 52), width=3)
        d.text((14, size[1] - 30), f'{L:g} units', fill=(40, 44, 52))
        d.text((12, 8), f'yaw {float(y):g}' + (f' pitch {float(p):g}' if p else ''), fill=(40, 44, 52))
        if mode == 'parts' and not shots:
            [
                d.text((12, 26 + 12 * i), n[:26], fill=tuple(int(q) for q in PAL[i % len(PAL)] * 0.75))
                for i, n in enumerate(S['names'][:46])
            ]
        shots.append(im)
    cols = cols or len(shots)
    rows = -(-len(shots) // cols)
    im = Image.new('RGB', (size[0] * cols, size[1] * rows), tuple(BG.astype(int)))
    [im.paste(q, (i % cols * size[0], i // cols * size[1])) for i, q in enumerate(shots)]
    im.save(out)
    e = S['size']
    print(f'{out}: {len(shots)} views, {S["tris"]} triangles, size {e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} units')
    return im


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('model')
    a.add_argument('-o', '--out', default='preview.png')
    a.add_argument('--views', default='0,40,90,180')
    a.add_argument('--mode', choices=['color', 'clay', 'wire', 'parts'], default='color')
    a.add_argument(
        '--focus',
        help='part name, or height range such as 0.8:1 (share of the height) or 4.5:6 (units above the ground)',
    )
    a.add_argument('--avatar', type=float, default=0)
    a.add_argument('--size', default='460x700')
    a.add_argument('--cols', type=int, default=0)
    a.add_argument(
        '--pose',
        choices=['rest', 'scene', *POSES],
        default='rest',
        help='run, reach and sit bend an R15 rig to reveal gaps at the joints',
    )
    a.add_argument('--only', help='part of a mesh or material name')
    a.add_argument('--up', choices=['x', 'y', 'z', '-z'], default='y', help='axis that points up in the file')
    a.add_argument('--turn', type=float, default=0, help='degrees around the vertical axis')
    a.add_argument('--colliders', action='store_true', help='also draw the invisible Collider_ boxes')
    q = a.parse_args()
    sheet(
        q.model,
        q.out,
        q.views,
        q.mode,
        tuple(int(x) for x in q.size.split('x')),
        q.focus,
        q.avatar,
        q.pose,
        q.cols,
        q.colliders,
        q.only,
        q.up,
        q.turn,
    )
