#!/usr/bin/env python3
"""Measure a reference GLB/glTF and write a report that somebody else can build from. numpy + Pillow only.

python inspect_model.py ref.glb -o report                     report/report.md, report.json and picture sheets
python inspect_model.py ref.glb -o report --height 5.9        the same, plus lengths in studs at this total height
python inspect_model.py ref.glb --profile 0,.60,0:0,.86,0     cross-sections along a line, ready for loft() or limb()
python inspect_model.py ref.glb --profile ... --piece 3       the same for one connected piece of the report
python inspect_model.py ref.glb -o gate --only Gate           only meshes or materials whose name contains "Gate"

Numbers without a unit are shares of the total height. Origin: floor level, middle of the model.
+Y is up, +Z is the front, +X is the model's own left. Use --up z or --turn 180 if the file is oriented differently.
"""

import argparse, json, math, os, re, subprocess, sys
import numpy as np
from meshkit import read_model, unit
from preview_glb import axes

TAKEN = re.compile(r'^(M|MI|MF|SK|SM|S|T|BP|FX|Fortnite|Valorant)_[A-Z]\w+_\w+|mixamorig|ValveBiped', re.I)
JOINTS = {  # R15 name: patterns for Unreal, Mixamo, Blender, VRM and Roblox skeletons
    'LowerTorso': r'^(pelvis|hips?|lowertorso)$',
    'UpperTorso': r'^(spine_?0?[2-5]|spine2|chest|upper_?chest|uppertorso)$',
    'Head': r'^head$',
    'Neck': r'^neck(_?0?1)?$',
    'LeftUpperArm': r'^(upperarm_l|leftarm|upper_arm[._]l|leftupperarm)$',
    'LeftLowerArm': r'^(lowerarm_l|leftforearm|forearm[._]l|leftlowerarm)$',
    'LeftHand': r'^(hand_l|lefthand|hand[._]l)$',
    'LeftUpperLeg': r'^(thigh_l|leftupleg|thigh[._]l|leftupperleg)$',
    'LeftLowerLeg': r'^(calf_l|leftleg|shin[._]l|leftlowerleg)$',
    'LeftFoot': r'^(foot_l|leftfoot|foot[._]l)$',
}


def spellings(bone):
    """Bone name without tool prefixes and without the numbers that Sketchfab appends."""
    n = re.sub(r'^(mixamorig\d*|bip0*1|def|org)[:_\-. ]*', '', bone, flags=re.I)
    return n, re.sub(r'_\d+$', '', n), re.sub(r'_\d+_\d+$', '', n)


# ---------------------------------------------------------------- geometry


def labels(E, n):
    """Connected components: E = rows of node ids that belong together."""
    lab = np.arange(n)
    while True:
        new = lab.copy()
        np.minimum.at(new, E.ravel(), np.repeat(lab[E].min(1), E.shape[1]))
        new = new[new]
        if (new == lab).all():
            return lab
        lab = new


def objects(parts):
    """Names of meshes that stand apart from each other, so the file probably holds several models."""
    boxes = {}
    for p in parts:
        lo, hi = p['V'].min(0), p['V'].max(0)
        a, b = boxes.get(p['name'], (lo, hi))
        boxes[p['name']] = np.minimum(a, lo), np.maximum(b, hi)
    sets = [([n], *b) for n, b in boxes.items()]
    i = 0
    while i < len(sets):
        n, lo, hi = sets[i]
        m = 0.02 * np.ptp([lo, hi], axis=0).max()
        near = [q for q in sets if q[0] is not n and (q[1] < hi + m).all() and (q[2] > lo - m).all()]
        if near:
            keep = [q for q in sets if q[0] is not n and all(q[0] is not r[0] for r in near)]
            sets = keep + [
                (
                    n + sum((q[0] for q in near), []),
                    np.min([lo] + [q[1] for q in near], 0),
                    np.max([hi] + [q[2] for q in near], 0),
                )
            ]
            i = 0
        else:
            i += 1
    return [q[0] for q in sets]


def load(path, up='y', turn=0.0, only=None):
    """Everything as one welded triangle soup in shares of the total height, plus per-triangle bookkeeping."""
    js, parts, ims = read_model(path)
    apart = objects(parts)
    if only:
        mats = [m.get('name', '') for m in js.get('materials', [])] + ['']
        test = lambda p: (
            only.lower() in p['name'].lower() or only.lower() in mats[-1 if p['mat'] is None else p['mat']].lower()
        )
        parts = [p for p in parts if test(p)]
        if not parts:
            sys.exit(
                f'no mesh or material contains "{only}"; there are: {", ".join(sorted({n for q in apart for n in q}))}'
            )
    M = axes(up, turn)
    V = np.vstack([p['V'] for p in parts]) @ M.T
    off = np.cumsum([0] + [len(p['V']) for p in parts])
    F = np.vstack([p['F'] + o for p, o in zip(parts, off)])
    lo, hi = V.min(0), V.max(0)
    H = hi[1] - lo[1]
    org = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    P = (V - org) / H
    _, first, inv = np.unique(np.round(P * 2e5).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    W, G = P[first], inv.ravel()[F]
    keep = (G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 2] != G[:, 0])
    part = np.repeat(np.arange(len(parts)), [len(p['F']) for p in parts])
    uv = np.vstack([p['UV'] if p['UV'] is not None else np.full((len(p['V']), 2), np.nan) for p in parts])[F]
    out = dict(
        js=js,
        ims=ims,
        parts=parts,
        apart=[] if only else apart,
        H=H,
        size=hi - lo,
        org=org,
        M=M,
        V=W,
        F=G[keep],
        part=part[keep],
        uv=uv[keep],
    )
    lab = labels(out['F'], len(W))[out['F'][:, 0]]
    _, out['piece'] = np.unique(lab, return_inverse=True)
    A = W[out['F']]
    cross = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    out['area'] = np.linalg.norm(cross, axis=1) / 2
    out['edge'] = np.linalg.norm(A[:, 1] - A[:, 0], axis=1)
    out['vol'] = np.einsum('ij,ij->i', A[:, 0], cross) / 6
    return out


POWERS = np.array([0.8, 1, 1.3, 1.6, 2, 2.4, 3, 4, 5, 7, 12])
FILLS = np.array([math.gamma(1 + 1 / n) ** 2 / math.gamma(1 + 2 / n) for n in POWERS])


def loops(V, F, o, n, s, f):
    """Closed outlines where the plane through o with normal n cuts the mesh. s = side axis, f = front axis."""
    d = (V - o) @ n
    d[d == 0] = 1e-12
    S = d[F] > 0
    k = S.any(1) & ~S.all(1)
    T, S = F[k], S[k]
    if not len(T):
        return []
    odd = np.where(S.sum(1) == 1, S.argmax(1), (~S).argmax(1))
    r = np.arange(len(T))
    a, b, c = T[r, odd], T[r, (odd + 1) % 3], T[r, (odd + 2) % 3]
    cut = lambda i, j: V[i] + (V[j] - V[i]) * (d[i] / (d[i] - d[j]))[:, None] - o
    key = lambda i, j: np.minimum(i, j) * len(V) + np.maximum(i, j)
    P, Q = cut(a, b), cut(a, c)
    p, q = np.stack([P @ s, P @ f], 1), np.stack([Q @ s, Q @ f], 1)
    _, e = np.unique(np.r_[key(a, b), key(a, c)], return_inverse=True)
    lab = labels(e.reshape(2, -1).T, e.max() + 1)[e[: len(T)]]
    sign = np.where(S[r, odd], 1, -1)
    out = []
    for i in np.unique(lab):
        m = lab == i
        X = np.r_[p[m], q[m]]
        lo, hi = X.min(0), X.max(0)
        w = np.maximum(hi - lo, 1e-9)
        area = abs((sign[m] * (p[m][:, 0] * q[m][:, 1] - p[m][:, 1] * q[m][:, 0])).sum()) / 2
        fill = area / (w[0] * w[1])
        out.append(
            dict(x=(lo[0] + hi[0]) / 2, z=(lo[1] + hi[1]) / 2, half=w[0] / 2, lo=lo, hi=hi, area=area, fill=fill)
        )
        out[-1]['power'] = float(np.interp(fill, FILLS, POWERS))
    return sorted(out, key=lambda q: -q['area'])


def profile(D, a, b, n=10, piece=None):
    """Cross-sections at right angles to the line a -> b. Picks the outline around the line at every station."""
    F = D['F'] if piece is None else D['F'][D['piece'] == piece]
    a, b = np.asarray(a, float), np.asarray(b, float)
    y = unit(b - a)
    f = np.array([0, 0, 1.0]) if abs(y[2]) < 0.8 else np.array([0, 1.0, 0])
    f = unit(f - y * (f @ y))
    s = np.cross(y, f)  # the same axes as meshkit: half width along s, front and back along f
    rows = []
    for t in np.linspace(0, 1, n):
        L = [q for q in loops(D['V'], F, a + (b - a) * np.clip(t, 1e-4, 1 - 1e-4), y, s, f) if q['half'] > 0.002]
        if L:
            miss = lambda q: math.hypot(max(q['lo'][0], -q['hi'][0], 0), max(q['lo'][1], -q['hi'][1], 0))
            q = min(L, key=lambda q: (round(miss(q), 3), -q['area']))
            rows.append((t, q['half'], q['hi'][1], -q['lo'][1], q['power'], q['x']))
    return rows


# ---------------------------------------------------------------- surface: colours and maps


def sample(D, n=60000):
    """Random points on the surface, evenly by area, with the values of all maps there."""
    g = np.random.default_rng(0)
    A = D['area'] / D['area'].sum()
    t = np.sort(g.choice(len(A), n, p=A))
    r = g.random((n, 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    B = np.c_[1 - r.sum(1), r]
    uv = (D['uv'][t] * B[..., None]).sum(1)
    js, mats = D['js'], D['js'].get('materials', [])
    out = dict(
        tri=t, color=np.full((n, 3), 0.8), rough=np.ones(n), metal=np.zeros(n), glow=np.zeros(n), mat=np.zeros(n, int)
    )
    out['y'] = (D['V'][D['F'][t]] * B[..., None]).sum(1)[:, 1]
    cache = {}

    def look(ref, k):
        i = js['textures'][ref['index']]['source']
        im = cache.setdefault(i, np.asarray(D['ims'][i].convert('RGB'), np.float32) / 255)
        u = np.nan_to_num(uv[k]) % 1.0
        return im[(u[:, 1] * (im.shape[0] - 1)).astype(int), (u[:, 0] * (im.shape[1] - 1)).astype(int)]

    out['mat'] = np.array([-1 if p['mat'] is None else p['mat'] for p in D['parts']])[D['part'][t]]
    for i, m in enumerate(mats):
        k = np.nonzero(out['mat'] == i)[0]
        if not len(k):
            continue
        p = m.get('pbrMetallicRoughness', {})
        c = np.array(p.get('baseColorFactor', [1, 1, 1, 1])[:3], float) ** (1 / 2.2)
        out['color'][k] = c * (look(p['baseColorTexture'], k) if p.get('baseColorTexture') else 1)
        mr = look(p['metallicRoughnessTexture'], k) if p.get('metallicRoughnessTexture') else np.ones((len(k), 3))
        out['rough'][k], out['metal'][k] = mr[:, 1] * p.get('roughnessFactor', 1), mr[:, 2] * p.get('metallicFactor', 1)
        if m.get('emissiveTexture'):
            out['glow'][k] = look(m['emissiveTexture'], k).max(1)
    return out


def palette(C, k=6):
    """Main colours as [(hex, share)], biggest first."""
    k = min(k, len(C))
    if not k:
        return []
    Q = C[:: max(1, len(C) // 6000)]
    M = [Q.mean(0)]
    for _ in range(k - 1):
        M.append(Q[np.min([((Q - m) ** 2).sum(1) for m in M], 0).argmax()])
    M = np.array(M)
    for _ in range(12):
        n = ((Q[:, None] - M[None]) ** 2).sum(2).argmin(1)
        M = np.array([Q[n == i].mean(0) if (n == i).any() else M[i] for i in range(k)])
    s = np.bincount(n, minlength=k) / len(Q)
    return [
        ('#%02x%02x%02x' % tuple((M[i] * 255 + 0.5).clip(0, 255).astype(int)), round(float(s[i]), 2))
        for i in np.argsort(-s)
        if s[i] > 0.015
    ]


# ---------------------------------------------------------------- report


def measure(D):
    js, H = D['js'], D['H']
    S = sample(D)
    name = lambda i: 'none' if i < 0 else js['materials'][i].get('name') or f'material {i}'
    R = dict(
        size=(D['size'] / H).round(3).tolist(),
        height_in_file=float(H),
        triangles=len(D['F']),
        asset=js.get('asset', {}),
    )
    R['images'] = [f'{i.size[0]}x{i.size[1]}' for i in D['ims']]
    R['separate_objects'] = D['apart'] if len(D['apart']) > 1 else []

    rows = []
    for i, p in enumerate(D['parts']):
        k = D['part'] == i
        if not k.any():
            continue
        u = D['uv'][k]
        cover = (
            np.abs(
                (u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1])
                - (u[:, 2, 0] - u[:, 0, 0]) * (u[:, 1, 1] - u[:, 0, 1])
            ).sum()
            / 2
        )
        rows.append(
            dict(
                name=p['name'],
                material=name(-1 if p['mat'] is None else p['mat']),
                triangles=int(k.sum()),
                area=float(D['area'][k].sum()),
                edge=float(np.median(D['edge'][k])),
                uv_cover=None if np.isnan(cover) else round(float(cover), 2),
            )
        )
    R['meshes'] = sorted(rows, key=lambda r: -r['triangles'])

    F, V, pc = D['F'], D['V'], D['piece']
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, inv, cnt = np.unique(e[:, 0] * len(V) + e[:, 1], return_inverse=True, return_counts=True)
    open_ = np.bincount(np.tile(pc, 3), cnt[inv.ravel()] == 1)
    tris, area, order = np.bincount(pc), np.bincount(pc, D['area']), np.argsort(pc, kind='stable')
    ends = np.r_[0, np.cumsum(tris)]
    pieces = []
    who = pc[S['tri']]
    for i in np.argsort(-tris):
        T = F[order[ends[i] : ends[i + 1]]]
        X = V[T].reshape(-1, 3)
        lo, hi = X.min(0), X.max(0)
        ev = np.sqrt(np.maximum(np.linalg.eigvalsh(np.cov(X.T)), 1e-12))
        shape = (
            'rod'
            if ev[2] > 3.2 * ev[1]
            else 'plate'
            if ev[1] > 4 * ev[0]
            else 'ball'
            if ev[2] < 1.35 * ev[0]
            else 'block'
        )
        c = S['color'][who == i]
        pieces.append(
            dict(
                id=int(i),
                triangles=int(tris[i]),
                lo=lo.round(3).tolist(),
                hi=hi.round(3).tolist(),
                shape=shape,
                open_edges=int(open_[i]),
                area=float(area[i]),
                material=name(
                    int(np.array([-1 if p['mat'] is None else p['mat'] for p in D['parts']])[D['part'][order[ends[i]]]])
                ),
                color=palette(c, 2)[0][0] if len(c) > 4 else None,
            )
        )
    R['piece_count'] = len(pieces)
    groups = {}
    for p in pieces:
        groups.setdefault((p['triangles'], p['material']), []).append(p)
    R['pieces'] = [dict(g[0], count=len(g), triangles_all=g[0]['triangles'] * len(g)) for g in groups.values()]
    R['pieces'].sort(key=lambda p: -p['triangles_all'])

    R['slices'] = []
    for y in np.arange(0.025, 1, 0.025):
        L = loops(V, F, np.array([0, y, 0]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
        L = [q for q in L if q['area'] > 2e-5][:6]
        R['slices'].append(
            dict(
                y=round(float(y), 3),
                width=round(
                    float(max((q['hi'][0] for q in L), default=0) - min((q['lo'][0] for q in L), default=0)), 3
                ),
                outlines=[
                    dict(
                        x=round(float(q['x']), 3),
                        z=round(float(q['z']), 3),
                        half_width=round(float(q['half']), 3),
                        depth=round(float(q['hi'][1] - q['lo'][1]), 3),
                        power=round(q['power'], 1),
                        concave=bool(q['fill'] < 0.66),
                    )
                    for q in L
                ],
            )
        )
    c = V[F].mean(1)
    R['by_height'] = [
        dict(
            lo=round(a, 1),
            triangles=int(((c[:, 1] >= a) & (c[:, 1] < a + 0.1)).sum()),
            colors=palette(S['color'][(S['y'] >= a) & (S['y'] < a + 0.1)], 4),
        )
        for a in np.arange(0, 1, 0.1).tolist()
    ]
    key = lambda P: set(map(tuple, np.round(P * 100).astype(int)))
    a, b = key(V), key(V * [-1, 1, 1])
    R['symmetry'] = round(len(a & b) / max(len(a), 1), 2)

    R['materials'] = []
    for i in np.unique(S['mat']):
        k = S['mat'] == i
        R['materials'].append(
            dict(
                name=name(int(i)),
                area=round(float(k.mean()), 3),
                colors=palette(S['color'][k]),
                roughness=round(float(S['rough'][k].mean()), 2),
                metal=round(float((S['metal'][k] > 0.5).mean()), 2),
                metal_grey=round(float(((S['metal'][k] > 0.2) & (S['metal'][k] < 0.8)).mean()), 2),
                glow=round(float((S['glow'][k] > 0.5).mean()), 3),
            )
        )
    R['bones'], R['joints'] = 0, {}
    for sk in js.get('skins', []):
        R['bones'] += len(sk['joints'])
        for j, P in zip(sk['joints'], sk.get('bind', [])):
            for k, pat in JOINTS.items():
                if any(re.match(pat, q, re.I) for q in spellings(js['nodes'][j].get('name', ''))):
                    R['joints'][k] = ((D['M'] @ P - D['org']) / H).round(3).tolist()
    R['joints'] = {k: R['joints'][k] for k in JOINTS if k in R['joints']}
    words = [name(-1 if p['mat'] is None else p['mat']) for p in D['parts']] + [p['name'] for p in D['parts']]
    R['taken_names'] = sorted({w for w in words if w and TAKEN.match(w)})
    return R


def write(R, path, studs):
    """report.md: tables in shares of the height, plus studs where it helps."""
    st = (lambda v: f' = {v * studs:.2f}') if studs else (lambda v: '')
    ex = R['asset'].get('extras') if isinstance(R['asset'].get('extras'), dict) else {}
    L = ['# Measurements', '']
    L += [
        f'File height {R["height_in_file"]:.4g} units, width {R["size"][0]:.3f}, depth {R["size"][2]:.3f} of the height. {R["triangles"]:,} triangles in {R["piece_count"]} connected pieces, {R["bones"]} bones, mirror symmetry {R["symmetry"]:.0%}.',
        f'Exporter: {R["asset"].get("generator", "unknown")}. Images: {", ".join(R["images"]) or "none"}.',
    ]
    if studs:
        L += [f'Values after "=" are studs for a total height of {studs}.']
    if max(R['size'][0], R['size'][2]) > 1.4:
        L += ['', 'Wider or deeper than high: if color.png shows it lying down, repeat with `--up z` or `--up=-z`.']
    if R['separate_objects']:
        L += [
            '',
            f'**{len(R["separate_objects"])} objects stand apart in this file.** All shares below mix them; measure each one again with `--only`: '
            + '; '.join(', '.join(q[:3]) for q in R['separate_objects'][:12])
            + '.',
        ]
    L += ['', '## Rights', '']
    L += [
        f'- The file says: license {ex.get("license", "not stated")}, author {ex.get("author", "not stated")}, source {ex.get("source", "not stated")}. Whoever uploads a file can only license what they own.'
    ]
    L += [
        f'- **Names typical for assets taken from another game: {", ".join(R["taken_names"][:6])}. Use the numbers, do not reuse meshes or textures.**'
        if R['taken_names']
        else '- No names that point to another game. Still look at the pictures for logos, real people and known characters.'
    ]
    L += [
        '',
        '## Meshes',
        '',
        '| Mesh | Material | Triangles | Share | Surface | Median edge | UV cover |',
        '|---|---|---:|---:|---:|---:|---:|',
    ]
    tot = sum(m['area'] for m in R['meshes'])
    for m in R['meshes'][:40]:
        L.append(
            f'| {m["name"]} | {m["material"]} | {m["triangles"]:,} | {m["triangles"] / R["triangles"]:.0%} | {m["area"] / tot:.0%} | {m["edge"]:.4f}{st(m["edge"])} | {"none" if m["uv_cover"] is None else m["uv_cover"]} |'
        )
    L += [
        '',
        '## Pieces',
        '',
        'Connected shells, equal ones grouped. Shape: rod = tube, plate = panel or box, ball = ball, lathe or sdf, block = loft or sdf.',
        '',
        '| Id | Count | Triangles each | Height range | x range | z range | Shape | Closed | Colour | Material |',
        '|---:|---:|---:|---|---|---|---|---|---|---|',
    ]
    for p in R['pieces'][:45]:
        r = [f'{p["lo"][i]:.3f} to {p["hi"][i]:.3f}' for i in range(3)]
        L.append(
            f'| {p["id"]} | {p["count"]} | {p["triangles"]:,} | {r[1]} | {r[0]} | {r[2]} | {p["shape"]} | {"yes" if not p["open_edges"] else str(p["open_edges"]) + " open edges"} | {p["color"] or ""} | {p["material"]} |'
        )
    rest = R['pieces'][45:]
    if rest:
        L.append(
            f'\n{sum(p["count"] for p in rest)} more pieces with {sum(p["triangles_all"] for p in rest):,} triangles are in report.json.'
        )
    if R['joints']:
        L += ['', '## Joints', '', '| Joint | x | y | z |', '|---|---:|---:|---:|'] + [
            f'| {k} | ' + ' | '.join(f'{v:.3f}{st(v)}' for v in q) + ' |' for k, q in R['joints'].items()
        ]
    L += [
        '',
        '## Slices from the floor up',
        '',
        'Each outline: centre x, z / half width x total depth / power (2 = ellipse, 3 = soft box, 5 = box, ~ = irregular).',
        '',
        '| Height | Full width | Outlines, biggest first |',
        '|---:|---:|---|',
    ]
    for s in R['slices']:
        L.append(
            f'| {s["y"]:.3f}{st(s["y"])} | {s["width"]:.3f} | '
            + '; '.join(
                f'{o["x"]:+.3f}, {o["z"]:+.3f} / {o["half_width"]:.3f} x {o["depth"]:.3f} / {"~" if o["concave"] else o["power"]}'
                for o in s['outlines']
            )
            + ' |'
        )
    L += [
        '',
        '## Triangles and colours by height',
        '',
        '| From | Triangles | Colours by visible area |',
        '|---:|---:|---|',
    ] + [
        f'| {b["lo"]:.1f} | {b["triangles"]:,} | ' + ', '.join(f'{c} {s:.0%}' for c, s in b['colors']) + ' |'
        for b in R['by_height']
    ]
    L += [
        '',
        '## Materials',
        '',
        '| Material | Surface | Roughness | Metal | Glow | Colours by visible area |',
        '|---|---:|---:|---:|---:|---|',
    ]
    for m in R['materials']:
        metal = f'{m["metal"]:.0%}' + (' (mostly grey: probably not a metal map)' if m['metal_grey'] > 0.5 else '')
        L.append(
            f'| {m["name"]} | {m["area"]:.0%} | {m["roughness"]} | {metal} | {m["glow"]:.0%} | '
            + ', '.join(f'{c} {s:.0%}' for c, s in m['colors'])
            + ' |'
        )
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model')
    ap.add_argument('-o', '--out', default='report')
    ap.add_argument('--height', type=float, help='total height in studs for the converted values')
    ap.add_argument('--up', choices=['x', 'y', 'z', '-z'], default='y', help='axis that points up in the file')
    ap.add_argument('--turn', type=float, default=0, help='degrees around the vertical axis')
    ap.add_argument('--only', help='part of a mesh or material name')
    ap.add_argument('--profile', help='x,y,z:x,y,z in shares of the height')
    ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--piece', type=int)
    ap.add_argument('--no-pictures', action='store_true')
    o = ap.parse_args()
    D = load(o.model, o.up, o.turn, o.only)
    if o.profile:
        a, b = ([float(q) for q in e.split(',')] for e in o.profile.split(':'))
        rows, k = profile(D, a, b, o.n, o.piece), o.height or 1
        if not rows:
            sys.exit('nothing is cut by these planes; check the line against the slices in report.md')
        up = abs(unit(np.subtract(b, a))[1]) > 0.98
        print(
            f'# {"loft stations: (height" if up else "limb profile: (share"}, half_width, front, back, power), lengths in {"studs" if o.height else "shares of the height"}'
        )
        for t, w, f, r, p, x in rows:
            print(
                f'    ({(a[1] + (b[1] - a[1]) * t) * k if up else t:.3f}, {w * k:.3f}, {f * k:.3f}, {r * k:.3f}, {p:.1f}),'
                + (f'  # centre is {x * k:+.3f} beside the line' if abs(x) > 0.004 else '')
            )
        sys.exit()
    os.makedirs(o.out, exist_ok=True)
    R = measure(D)
    json.dump(R, open(os.path.join(o.out, 'report.json'), 'w', encoding='utf-8'), indent=1)
    write(R, os.path.join(o.out, 'report.md'), o.height)
    print(f'{o.out}/report.md: {R["triangles"]} triangles, {R["piece_count"]} pieces, {R["bones"]} bones')
    if not o.no_pictures:
        tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'preview_glb.py')
        for f, extra in dict(
            color=['--views', '0,40,90,180'],
            clay=['--mode', 'clay', '--views', '0,40'],
            wire=['--mode', 'wire', '--views', '0,40'],
            parts=['--mode', 'parts', '--views', '0,180'],
        ).items():
            more = [f'--up={o.up}', f'--turn={o.turn}'] + (['--only', o.only] if o.only else [])
            subprocess.run(
                [sys.executable, '-B', tool, o.model, '-o', os.path.join(o.out, f'{f}.png'), *more, *extra], check=False
            )
