#!/usr/bin/env python3
"""Check a GLB/glTF against Roblox limits before it is uploaded. numpy + Pillow only.

python check_glb.py model.glb --target prop       any static or scripted object
python check_glb.py model.glb --target npc        rigged character used only inside one experience
python check_glb.py model.glb --target avatar     body that is meant for the avatar system or the Marketplace
Exit code 1 means at least one FAIL. Limits: Roblox Creator Docs, checked 2026-12-31.
"""

import argparse, json, re, sys
import numpy as np
from meshkit import R15, open_edges, read_model, visibility

MESH_TRIS = 20000  # hard limit for one mesh
BODY = {
    'Head': (['Head'], 4000),
    'Torso': (['UpperTorso', 'LowerTorso'], 1750),
    'LeftArm': (['LeftUpperArm', 'LeftLowerArm', 'LeftHand'], 1248),
    'RightArm': (['RightUpperArm', 'RightLowerArm', 'RightHand'], 1248),
    'LeftLeg': (['LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot'], 1248),
    'RightLeg': (['RightUpperLeg', 'RightLowerLeg', 'RightFoot'], 1248),
}
PARTS = [p for v, _ in BODY.values() for p in v]
RIPPED = re.compile(r'^(M|MI|MF|SK|SM|S|T|BP|FX|Fortnite|Valorant)_[A-Z]\w+_\w+|mixamorig|ValveBiped', re.I)


def check(path, target='prop', quick=False):
    rep, bad = [], lambda lvl, what, fix='': rep.append((lvl, what, fix))
    js, parts, ims = read_model(path)
    walls = [p for p in parts if p['name'].startswith('Collider_')]
    parts = [p for p in parts if not p['name'].startswith('Collider_')]
    if not parts:
        bad('FAIL', 'no triangles found')
        return rep, {}
    V = np.vstack([p['V'] for p in parts])
    size = np.ptp(V, axis=0)
    total = sum(len(p['F']) for p in parts)
    uniq = {(p['mesh'], p['prim']): len(p['F']) for p in parts}
    info = dict(
        meshes=len(uniq),
        nodes=len(parts),
        triangles=total,
        unique_triangles=sum(uniq.values()),
        size=[round(float(x), 2) for x in size],
        textures=[f'{i.size[0]}x{i.size[1]}' for i in ims],
        materials=len(js.get('materials', [])),
        bones=len(js['skins'][0]['joints']) if js.get('skins') else 0,
        colliders=len(walls),
    )
    names = [p['name'] for p in parts]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        bad(
            'WARN',
            f'same name used more than once: {", ".join(dup[:5])}',
            'unique names make repairs after import possible',
        )
    Fa = np.vstack([r['F'] + o for r, o in zip(parts, np.cumsum([0] + [len(r['V']) for r in parts]))])
    C = V[Fa].mean(1)
    cuts = 0
    rims = (
        {
            id(p): {tuple(k) for k in np.round(p['V'][np.unique(open_edges(p['V'], p['F']))] * 2e3).astype(int)}
            for p in parts
        }
        if target != 'prop'
        else {}
    )

    def rim_of(P, own):
        """Points that also lie on the rim of another part."""
        k = np.round(P * 2e3).astype(int)
        others = set().union(*[v for i, v in rims.items() if i != id(own)])
        step = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
        return np.array([any((x + a, y + b, z + c) in others for a, b, c in step) for x, y, z in k], bool)

    for p in parts:
        n = len(p['F'])
        if n > MESH_TRIS:
            bad(
                'FAIL',
                f'{p["name"]}: {n} triangles, limit is {MESH_TRIS} per mesh',
                'split into chunks or use fewer rings / larger cells',
            )
        A = p['V'][p['F']]
        ar = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1)
        z = int((ar < 1e-9 * np.ptp(p['V'], axis=0).max() ** 2).sum())
        if z:
            bad('WARN', f'{p["name"]}: {z} triangles without area')
        vol = np.einsum('ij,ij->i', A[:, 0], np.cross(A[:, 1], A[:, 2])).sum() / 6
        e = open_edges(p['V'], p['F'])
        if len(e) == 0 and vol < 0:
            bad('FAIL', f'{p["name"]}: faces point inward', 'flip the winding')
        if len(e) and target != 'prop':  # rims at a joint cut: the neighbour has the same points, nothing gapes
            own_rim, e = len(e), e[~(rim_of(p['V'][e[:, 0]], p) & rim_of(p['V'][e[:, 1]], p))]
            cuts += own_rim - len(e)
        if len(e):
            q = p['V'][e].mean(1)
            low = q[:, 1] < V[:, 1].min() + 0.01 * np.ptp(V[:, 1])  # a rim that stands on the ground is no hole
            if low.all():
                continue
            q = q[~low]
            q = q[np.linspace(0, len(q) - 1, min(len(q), 300)).astype(int)]
            m = 0.15 * np.ptp(p['V'], axis=0).max()
            near = ((C > p['V'].min(0) - m) & (C < p['V'].max(0) + m)).all(1)
            seen = (
                0
                if quick
                else float(
                    (
                        visibility(
                            V[Fa[near]].reshape(-1, 3), np.arange(near.sum() * 3).reshape(-1, 3), q, None, 20, 256
                        )
                        > 0.05
                    ).mean()
                )
            )
            bad(
                'FAIL' if target == 'avatar' else 'WARN',
                f'{p["name"]}: {len(e)} open edges, {seen:.0%} of them visible from outside',
                'close the hole or bury the rim inside another part',
            )
        if p['UV'] is None:
            bad('WARN', f'{p["name"]}: no UVs, so no texture can be shown')
        elif p['UV'].min() < -1e-3 or p['UV'].max() > 1.001:
            bad(
                'FAIL',
                f'{p["name"]}: UVs leave the 0..1 square ({p["UV"].min():.2f} to {p["UV"].max():.2f})',
                'repack; the Roblox texture rules ask for UVs inside 0..1',
            )
        if p.get('W') is not None:
            w = p['W']
            if abs(w.sum(1) - 1).max() > 0.02:
                bad('FAIL', f'{p["name"]}: skin weights do not add up to 1')
            if w.shape[1] > 4:
                bad('FAIL', f'{p["name"]}: more than 4 bones per vertex')
            root = [
                i
                for i, j in enumerate(js['skins'][p['skin']]['joints'])
                if js['nodes'][j].get('name') in ('Root', 'HumanoidRootNode')
            ]
            if root and (w * np.isin(p['J'], root)).max() > 0.01:
                bad('FAIL', f'{p["name"]}: weights on the Root bone')
    for i, im in enumerate(ims):
        w, h = im.size
        if max(w, h) > 4096:
            bad('FAIL', f'texture {i}: {w}x{h}, limit is 4096')
        elif max(w, h) > 2048:
            bad(
                'FAIL' if target == 'avatar' else 'WARN',
                f'texture {i}: {w}x{h}; Marketplace limit is 2048, 1024 is recommended for a whole character',
            )
        a = np.asarray(im.convert('RGB').resize((64, 64)), float)
        if a.std() < 1.0:
            bad('INFO', f'texture {i} is one flat colour', 'do not upload it as a map; a plain property does the same')
    pic = lambda ref: np.asarray(ims[js['textures'][ref['index']]['source']].convert('RGB').resize((256, 256)), float)
    for m in js.get('materials', []):
        base, glow = m.get('pbrMetallicRoughness', {}).get('baseColorTexture'), m.get('emissiveTexture')
        if base and glow:
            lit = pic(glow).max(-1) > 128
            if lit.any() and np.median(pic(base).max(-1)[lit]) < 90:
                bad(
                    'WARN',
                    f'material {m.get("name")}: glowing spots are dark in the colour map',
                    'Roblox multiplies glow with the colour map: paint the glow colour there too',
                )
        q = m.get('pbrMetallicRoughness', {}).get('metallicRoughnessTexture')
        if q:
            a = np.asarray(ims[js['textures'][q['index']]['source']].convert('RGB'), float)[..., 2]
            mid = float(((a > 60) & (a < 195)).mean())
            if mid > 0.5:
                bad(
                    'WARN',
                    f'material {m.get("name")}: metalness is grey almost everywhere ({mid:.0%})',
                    'probably another map in the wrong channel; metal should be black or white',
                )
    if target != 'prop':
        if cuts:
            info['joint_cut_edges'] = f'{cuts} (rims shared by two neighbouring parts, they are fine)'
        clean = {re.sub(r'(_Geo|_Node|_Mesh)$', '', n, flags=re.I): n for n in names}
        miss = [p for p in PARTS if p not in clean]
        if miss:
            bad('FAIL', f'missing body parts: {", ".join(miss)}', 'R15 needs exactly these 15 names')
        plain = [n for n in names if n in PARTS]
        if plain:
            bad(
                'WARN',
                f'{len(plain)} meshes without the _Geo ending ({", ".join(plain[:3])}, ...)',
                'Roblox asks for Head_Geo, LeftHand_Geo and so on',
            )
        cnt = lambda ps: sum(
            len(p['F']) for p in parts if re.sub(r'(_Geo|_Node|_Mesh)$', '', p['name'], flags=re.I) in ps
        )
        for k, (ps, lim) in BODY.items():
            n = cnt(ps)
            info[f'tris_{k}'] = n
            if n > lim:
                bad(
                    'FAIL' if target == 'avatar' else 'INFO',
                    f'{k}: {n} triangles, avatar limit is {lim}',
                    '' if target == 'npc' else 'reduce, or move clothes and hair into accessories (up to 4000 each)',
                )
        extra = [n for n in names if re.sub(r'(_Geo|_Node|_Mesh)$', '', n, flags=re.I) not in PARTS]
        if extra and target == 'avatar':
            bad(
                'FAIL',
                f'extra meshes in the body: {", ".join(extra[:6])}',
                'hair, hats and loose clothes must be separate accessories',
            )
        if js.get('skins'):
            jn = [js['nodes'][j].get('name') for j in js['skins'][0]['joints']]
            lack = [b for b in R15 if b not in jn]
            if lack:
                bad('FAIL', f'bones missing: {", ".join(lack[:6])}')
            for j in js['skins'][0]['joints']:
                nd = js['nodes'][j]
                if any(abs(x) > 1e-4 for x in nd.get('rotation', (0, 0, 0, 1))[:3]) or any(
                    abs(x - 1) > 1e-4 for x in nd.get('scale', (1, 1, 1))
                ):
                    bad('WARN', f'bone {nd.get("name")} is rotated or scaled', 'freeze transforms')
                    break
        else:
            bad('INFO', 'no skeleton: rig it in Studio with Avatar Setup')
        h = float(size[1])
        if not 4.0 <= h <= 10.0:
            bad(
                'FAIL' if target == 'avatar' else 'WARN',
                f'height is {h:.2f} units; avatars are 4 to 10 studs, usually 5.3 to 6.5',
                '1 unit should be 1 stud',
            )
        if target == 'avatar':
            for ax, lim in ((0, 8), (2, 4)):
                if size[ax] > lim:
                    bad('FAIL', f'{"width" if ax == 0 else "depth"} {size[ax]:.1f} is above {lim} studs')
        foot = [p for p in parts if 'Foot' in p['name']]
        if foot:
            f = np.vstack([p['V'] for p in foot])
            leg = np.vstack([p['V'] for p in parts if 'LowerLeg' in p['name']] or [f])
            if f[:, 2].max() - leg[:, 2].mean() < leg[:, 2].mean() - f[:, 2].min():
                bad('WARN', 'toes seem to point to -Z', 'in a glTF file the front is +Z')
        L = [p['V'][:, 0].mean() for p in parts if p['name'].startswith('LeftHand')]
        if L and L[0] < 0:
            bad('FAIL', 'LeftHand is on -X; the character\'s left is +X in a glTF file', 'swap the names or mirror')
    else:
        for p in parts:
            if np.ptp(p['V'], axis=0).max() > 2048:
                bad('FAIL', f'{p["name"]}: longer than 2048 studs, the limit for one part', 'split it')
        if size.max() < 0.2:
            bad('WARN', f'only {size.max():.3f} units large; 1 unit should be 1 stud')
        if total > 100000:
            bad('WARN', f'{total} triangles in one scene', 'reuse small props instead of unique meshes')
    odd = sorted({n for n in names + [m.get('name', '') for m in js.get('materials', [])] if n and RIPPED.match(n)})
    src = js.get('asset', {}).get('extras', {})
    if odd:
        bad(
            'WARN',
            f'names look like files taken from another game: {", ".join(odd[:4])}',
            'do not upload; use the file only to measure proportions',
        )
    if isinstance(src, dict) and src.get('license'):
        bad(
            'INFO',
            f'source file says: {src.get("license")}, {src.get("author", "")}',
            'the uploader can only license what they own',
        )
    return rep, info


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('model')
    a.add_argument('--target', choices=['prop', 'npc', 'avatar'], default='prop')
    a.add_argument('--json', action='store_true')
    a.add_argument('--quick', action='store_true', help='skip the visibility test for holes')
    q = a.parse_args()
    rep, info = check(q.model, q.target, q.quick)
    fails = sum(r[0] == 'FAIL' for r in rep)
    if q.json:
        print(json.dumps(dict(info=info, findings=[dict(level=l, what=w, fix=f) for l, w, f in rep]), indent=1))
    else:
        for k, v in info.items():
            print(f'{k:18s} {v}')
        for l, w, f in sorted(rep, key=lambda r: ('FAIL', 'WARN', 'INFO').index(r[0])):
            print(f'{l:4s} {w}' + (f'  ->  {f}' if f else ''))
        print('RESULT', f'{fails} problems must be fixed' if fails else 'ready for import', f'(target: {q.target})')
    sys.exit(1 if fails else 0)
