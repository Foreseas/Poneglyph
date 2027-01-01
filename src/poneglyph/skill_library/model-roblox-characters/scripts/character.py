#!/usr/bin/env python3
"""character - puts a whole figure together: sculpted skin, simulated clothes, hair, jewellery, paint, bake, R15 rig.

    C = Character('mechanic', build=dict(muscle=0.5), face=dict(jaw=0.95))
    C.trousers(paint=dict(base='#4b5a6b'))
    C.top(kind='hoodie', paint=dict(base='#c2703a'))
    C.shoes(main='#d8d4c8')
    C.skin(tone='#c98f6e')
    C.brows('#3b2417')
    C.hair(strands(C.fig, bob()))
    C.finish()

Every slow step is kept on disk under a key made of its settings, so a second run only builds what changed.
Command line: draft (default, 1024 maps) | full (2048 maps) | geo (no textures, for clay pictures) | new (build all again)
"""

import hashlib
import pickle
import time

from footwear import *
from gear import *
from gear import _out
from hair import *
from outfit import *
from rig import *

CODE = ('anatomy.py', 'cloth.py', 'garment.py', 'outfit.py', 'footwear.py', 'sculpt.py')


def reshape(M, fig, shape):
    """Gives a finished, baked model another face: moves every part with anatomy.face_shape and turns the normals with it.
    Paint and textures need nothing, they are bound to the mesh."""
    h, ho = fig.h, np.asarray(fig.head, float)
    f = lambda P: face_shape((P - ho) / h, **shape) * h + ho
    e = 1e-3 * h
    norm = lambda n: n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
    for p in M.parts.values():
        m = p['mesh']
        V = f(m.V)
        J = np.stack([(f(m.V + e * ax) - V) / e for ax in np.eye(3)], 2)  # J[v, i, j] = d new_i / d old_j
        Ji = np.linalg.inv(J)
        if p.get('N') is not None:
            p['N'] = norm(np.einsum('...ji,...j->...i', Ji[m.F], p['N']))
        if m.vn is not None:
            m.vn = norm(np.einsum('...ji,...j->...i', Ji, m.vn))
        m.V = V


class Character:
    """name = also the file name. H = height in studs, heads = height / head height (7.5 hero, 6.5 cartoon, 5 cute).

    frame -> skeleton(), build -> body(), face -> head() and face_shape(): see anatomy.py. detail = factor for all triangle budgets."""

    def __init__(s, name, H=5.7, heads=7.5, frame=None, build=None, face=None, detail=1.0, out='.', args=None):
        s.t0, s.name, s.H, s.detail = time.time(), name, H, detail
        s.args = sys.argv[1:] if args is None else args
        s.out = out
        os.makedirs(os.path.join(out, 'cache'), exist_ok=True)
        build, frame = dict(build or {}), dict(frame or {})
        if 'shoulders' in build:
            frame.setdefault('shoulder', 0.105 * build['shoulders'])
        face, s.shape = split_face(face)
        s.key = repr((H, heads, sorted(frame.items()), sorted(build.items()), sorted(face.items())))
        s.J = skeleton(H, heads, **frame)
        B = body(s.J, **build)
        s.fig = figure(s.J, B, head(**face))
        s.naked = lambda P: B(P / F32(H)) * F32(H)
        s.over = s.naked  # distance to everything worn so far, the next layer lies on it
        s.M = Model(name)
        s.only, s.cover, s.T, s.S, s.shoe, s.looks = {}, [], None, None, None, None

    # ---- helpers
    def tick(s, what):
        print(f'{time.time() - s.t0:6.1f} s  {what}', flush=True)

    def stage(s, name, make, *key):
        here = os.path.dirname(os.path.abspath(__file__))
        code = b''.join(open(os.path.join(here, f), 'rb').read() for f in CODE)
        k = hashlib.md5(repr((s.key, key)).encode() + code).hexdigest()[:10]
        p = os.path.join(s.out, 'cache', f'{s.name}_{name}_{k}.pkl')
        if os.path.exists(p) and 'new' not in s.args:
            return pickle.load(open(p, 'rb'))
        r = make()
        pickle.dump(r, open(p, 'wb'))
        s.tick(name)
        return r

    def add(s, name, mesh, bone, material='body', shades=False):
        """Any mesh of your own (finished and painted). bone = the body part it moves with."""
        s.M.add(name, mesh, material=material, shades=shades)
        s.only[name] = bone
        return s

    def light(s, name, fine, tris, weight=None):
        r = s.stage(
            name,
            lambda: reduce(fine, int(tris * s.detail), weight),
            tris,
            s.detail,
            len(fine.F),
            float(np.abs(fine.V).sum()),
        )
        r.crease[:] = 180
        return r

    # ---- clothes, from the inside out: shoes, trousers, top
    def shoes(s, tris=1350, height=0.64, **paint):
        """High-top sneakers. Colours: main, over, suede, strap_, sole, rubber, lace."""
        shoe = Shoe(height=height, loop=False)
        M, o, L = place(s.J)

        def fine():
            f = shoe.mesh()
            return (f.V * L) @ M.T + o, f.F

        f = Mesh(*s.stage('shoe', fine, height))
        s.shoe = shoe, M, o, L
        m = s.light('shoelight', join(split(f, f.V[:, 1] - 0.100 * s.H)[0]), tris)
        y = ramp(m.V[:, 1] / s.H, 0.062, 0.078)[
            :, None
        ]  # the shaft steps back so that it never looks out above the hem
        mid = np.median(m.V[m.V[:, 1] > 0.080 * s.H], 0)
        if s.T is not None and s.T.hem < 0.12:
            m.V[:, [0, 2]] += (mid[[0, 2]] - m.V[:, [0, 2]]) * 0.14 * y
        m = unwrap(m.painted(shoe_paint(shoe, M, o, L, Detail(f), **paint)))
        s.add('ShoeL', m, 'LeftFoot', shades=True).add('ShoeR', m.mirror(), 'RightFoot', shades=True)
        return s

    def dressed(s, P):
        """Body and shoes together, so that a hem falls over the shoe."""
        d = s.naked(P)
        i = P[:, 1] < 0.17 * s.H
        if i.any():
            shoe = Shoe(loop=False) if s.shoe is None else s.shoe[0]
            M, o, L = place(s.J)
            q = P[i] * F32([1, 1, 1])
            q[:, 0] = np.abs(q[:, 0])
            d[i] = np.minimum(d[i], shoe(((q - F32(o)) @ F32(M)) / F32(L)) * F32(L))
        return d

    def garment(s, name, g, paint, tris, bones, weight=None):
        """Reduce, hem, paint: for Trousers, Top or a garment class of your own that has .fine, .covers(P) and .outer(bf)."""
        m = s.light(name + 'light', g.fine, tris, weight)
        m = rim(m, 0.024, 0.09)
        m.crease[:] = 180
        s.add(name, unwrap(m.painted(paint(g, Detail(g.fine)))), bones, shades=True)
        s.cover.append(g.covers)
        return s

    def trousers(s, tris=7000, paint=None, **cut):
        """cut -> outfit.Trousers (pockets, straps, wide, hem, layers), paint -> looks.trousers_paint."""
        cut.setdefault('layers', True)
        s.T = T = s.stage('trousers', lambda: _bare(Trousers(s.J, s.dressed, **cut)), sorted(cut.items()))
        legs = ['LowerTorso'] + [a + b for a in ('Left', 'Right') for b in ('UpperLeg', 'LowerLeg')]
        s.garment(
            'Trousers',
            T,
            lambda g, d: trousers_paint(g, d, **(paint or {})),
            tris,
            legs,
            lambda P: np.where(P[:, 1] < 0.36 * s.H, 1.2, 1.0),
        )
        s.over = T.outer(s.over)
        return s

    KINDS = dict(
        tee=dict(sleeve=0.32, bands=False, loose=0.009, hem=0.505),
        sweater=dict(sleeve=0.97, bands=True, loose=0.010),
        hoodie=dict(sleeve=0.97, bands=True, loose=0.013, hood=True, pocket='kangaroo'),
        jacket=dict(sleeve=0.97, bands=True, loose=0.013, gap=0.024),
        tank=dict(sleeve=0, bands=False, loose=0.005, hem=0.520),
    )

    def top(s, kind='tee', tris=6500, paint=None, **cut):
        """kind: tee, sweater, hoodie, jacket, tank. cut -> outfit.Top changes single values, paint -> looks.top_paint."""
        cut = {**s.KINDS[kind], **cut}
        s.S = S = s.stage(
            'top', lambda: _bare(Top(s.J, s.over, **cut)), sorted(cut.items()), repr(s.cover and sorted(s.only))
        )
        arms = [a + b for a in ('Left', 'Right') for b in ('UpperArm', 'LowerArm')]
        s.garment('Top', S, lambda g, d: top_paint(g, d, **(paint or {})), tris, ['LowerTorso', 'UpperTorso'] + arms)
        if S.hood:
            H = s.H
            f = Mesh(
                *s.stage(
                    'hood',
                    lambda: (lambda m: (m.V, m.F))(
                        surface(
                            S.hood_fn(), np.array([-0.12, 0.74, -0.16]) * H, np.array([0.12, 0.93, 0.09]) * H, 0.020
                        )
                    ),
                    S.neck,
                )
            )
            m = s.light('hoodlight', f, 900)
            q = {k: v for k, v in (paint or {}).items() if k in ('base', 'lining')}
            s.add('Hood', unwrap(m.painted(hood_paint(S, Detail(f), **q))), 'UpperTorso', shades=True)
            for k in (1, -1):  # draw strings
                x = np.array([k * 0.016, S.neck - 0.030, 0.0]) * H
                z = np.linspace(0.12, 0.02, 200) * H
                P = []
                for u in np.linspace(0, 1, 6):
                    y = x[1] - u * 0.075 * H * (1.0 if k > 0 else 0.86)
                    d = (
                        s.over(np.c_[np.full(200, x[0] * (1 + 0.5 * u)), np.full(200, y), z].astype(F32))
                        - (0.016 + S.loose) * H * 0.62
                    )
                    P.append([x[0] * (1 + 0.5 * u), y, z[np.argmax(d < 0)] + 0.013])
                s.add(
                    'Strings',
                    tube(np.array(P), 0.0155, sides=5, rows=9).painted(
                        lambda c: c.fill('#e4dfd2', rough=0.8), crease=180
                    ),
                    'UpperTorso',
                )
        s.over = S.outer(s.over)
        return s

    # ---- skin, face, hair
    def skin(s, tris=12600, draw=None, eyes='#3a2114', groove=0.26, **look):
        """look -> looks.skin_paint: tone, glow, warm, deep, lips_, stubble, hair (scalp painted), brow, fade, parts.
        draw(c) = tattoos, scars, face paint on the body. Skin below clothes is left out, so call this after the clothes."""
        s.looks = dict(tris=tris, draw=draw, eyes=eyes, look=dict(groove=groove, **look))
        return s

    def _skin(s):
        H, J, fig, M = s.H, s.J, s.fig, s.M
        o = s.looks or dict(tris=12600, draw=None, eyes='#3a2114', look={})
        f = Mesh(*s.stage('skin', lambda: (lambda m: (m.V, m.F))(skin(fig))))
        shown = f
        for c in s.cover + ([lambda P: 0.085 * H - P[:, 1]] if s.shoe else []):
            shown = split(shown, c(shown.V))[0]
        shown = join(shown)

        def weight(P):
            q = (P - fig.head) / fig.h
            w = np.where(q[:, 1] > -0.15, 1.62, 0.92)
            b = lambda p, r: np.exp(-0.5 * (((np.abs(q) - p) / r) ** 2).sum(1))
            front = q[:, 2] > 0.1
            w += (
                2.4 * b([0.09, 0.40, 0.42], [0.10, 0.16, 0.13]) * front
                + 2.2 * b([0.05, 0.215, 0.42], [0.06, 0.030, 0.08]) * front
                + 3.0
                * b([0.05, 0.237, 0.40], [0.08, 0.012, 0.08])
                * front  # the line of the mouth needs small triangles, or it shows as a jagged crease
                + 2.0 * b([0.04, 0.350, 0.42], [0.04, 0.020, 0.05]) * front  # and so does the base of the nose
            )
            w += 1.2 * b([0.32, 0.43, 0.05], [0.06, 0.12, 0.10]) - 0.45 * ramp(q[:, 1], 0.62, 0.72)
            hh = (np.c_[np.abs(P[:, 0]), P[:, 1:]] - fig.wrist) @ fig.R[1] / fig.L
            return np.where((np.abs(P[:, 0]) > 0.2 * H) & (hh > 0), 1.9, w)

        area = lambda m: (weight(m.V[m.F].mean(1)) * np.linalg.norm(m.face_normals(), axis=1)).sum()
        share = np.clip(
            0.30 + 0.70 * area(shown) / area(split(f, 0.584 * s.H - f.V[:, 1])[0]), 0.4, 1.0
        )  # 1 = bare torso
        s.tick(f'skin share {share:.2f}')
        l = s.light('skinlight', shown, o['tris'] * share, weight)
        l.vn = l.normals(True)  # taken before the cut, so that no line shows where head and body meet
        s.neck = neck = lambda P: P[:, 1] - fig.head[1] + 0.05 * fig.h + 0.36 * (P[:, 2] - fig.head[2])
        lb, lh = split(l, neck)
        m = 0.12 * fig.h
        db, dh = Detail(join(split(f, neck(f.V) - m)[0])), Detail(join(split(f, neck(f.V) + m)[1]))
        look = o['look']
        q = (
            lh.V[lh.F].mean(1) - fig.head
        ) / fig.h  # contact shading stays out of mouth and nose: baked there it paints a dark stroke into the face
        lh.ao[(q[:, 2] > 0.2) & (np.abs(q[:, 0]) < 0.2) & (q[:, 1] > 0.1) & (q[:, 1] < 0.42)] = 0.15
        M.add('Head', unwrap(lh.painted(skin_paint(fig, dh, **look))), material='head')
        if len(lb.F):
            M.add(
                'Body',
                unwrap(lb.painted(skin_paint(fig, db, extra=o['draw'], **{**look, 'groove': 0.16}))),
                material='body',
            )
        r = EYE_R * EYE_SIZE * fig.h
        for k in (1, -1):
            e = (EYE * [k, 1, 1]) * fig.h + fig.head
            M.add(
                'Eyes',
                eyeball(r, e).painted(eye_paint(e, r, o['eyes']), density=2.5, ao=0.25),
                material='head',
            )
        s.only.update(Head=['UpperTorso', 'Head'], Eyes='Head')
        s.only['Body'] = ['LowerTorso', 'UpperTorso', 'Head'] + [
            a + b for a in ('Left', 'Right') for b in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot')
        ]
        s.tick(f'skin {lh.tris} + {lb.tris}')

    def on_face(s, x, y, off=0.0):
        """Points on the front of the head at x, y (head heights, chin 0, crown 1), off = how far in front of it. Studs."""
        fig, z = s.fig, np.linspace(0.56, 0.0, 560)
        out = []
        for u, v, o in np.broadcast(np.asarray(x, float), np.asarray(y, float), off):
            d = fig((np.c_[np.full(560, u), np.full(560, v), z] * fig.h + fig.head).astype(F32))
            out.append([u, v, z[np.argmax(d < 0)] + o])
        return np.array(out) * fig.h + fig.head

    def brows(s, color='#0f0a09', thick=0.0182, arch=1.0):
        """One smooth flat strip each, shape from the table BROW. Clean shapes read better from afar than single hairs."""
        bx, by, bw = np.array(BROW).T
        x = np.linspace(bx[0], bx[-1], 15)
        C = curve(s.on_face(x, 0.606 + (np.interp(x, bx, by) - 0.606) * arch, 0.0060), 20)
        w = np.interp(
            (C[:, 0] - s.fig.head[0]) / s.fig.h, bx, bw
        )  # width by place, not by length: the outer end wraps around the head
        m = tube(C, list(thick * s.fig.h * w), sides=8, rows=20, flat=0.62, up=(0.25, 0.15, 1), smooth=False).painted(
            lambda c: c.fill(color, rough=0.95, vary=0.02), density=0.8, crease=180
        )
        return s.add('Brows', m, 'Head', 'head').add('Brows2', m.mirror(), 'Head', 'head')

    def hair(s, pieces):
        """pieces = result of locks(), strands() or tied()."""
        for n, m in pieces:
            s.add(f'Hair{len(s.M.parts)}', m, 'Head', 'head')
        return s

    def studs(s, r=0.011, color='#b9b6ae'):
        for k in (1, -1):
            fig = s.fig
            e = np.c_[k * np.arange(0.36, 0.24, -0.002), np.full(60, 0.370), np.full(60, -0.036)] * fig.h + fig.head
            e = e[np.argmax(fig(e.astype(F32)) < 0)] + [k * 0.003, 0, 0]
            s.add(
                f'Stud{k}',
                ball(r, 8, 6).move(*e).painted(metal_paint(color, '#55524c', 0.30), crease=180),
                'Head',
                'head',
            )
        return s

    # ---- things around the neck and on the hands
    def necklace(s, length=0.375, r=0.017, weight=0.0015, nape=0.862):
        """Path of a necklace that hangs on everything worn so far (studs). length and nape in shares of H."""
        H = s.H
        z = np.linspace(-0.2, 0.0, 400) * H
        back = z[np.argmax(s.over(np.c_[0 * z, 0 * z + nape * H, z].astype(F32)) < r)] - 0.4 * r
        return s.stage(
            'necklace',
            lambda: necklace(s.over, (0, nape * H, back), length * H, r, weight=weight),
            length,
            r,
            weight,
            nape,
            sorted(s.only),
        )

    def cord(s, P, r=0.0185, color='#211d1b'):
        return s.add(
            f'Cord{len(s.M.parts)}',
            tube(P, r, sides=6, rows=46).painted(leather_paint(color, '#3a3430'), crease=180),
            'UpperTorso',
        )

    def links(s, P, pitch=0.046, w=0.040, r=0.008, color='#b9b6ae'):
        return s.add(
            f'Links{len(s.M.parts)}', chain(P, s.over, pitch, w, r, metal_paint(color, '#55524c', 0.32)), 'UpperTorso'
        )

    def hang_at(s, P, below=0.10, clear=0.06):
        """Place for a pendant at the lowest point of a necklace: middle, direction out of the chest."""
        i = P[:, 1].argmin()
        c = P[i] - [0, below, 0]
        n = _out(s.over, c[None])[0]
        return c + n * max(clear - float(s.over(c[None].astype(F32))[0]), 0), n

    def ring(s, finger=2, side=1, at=0.55, thick=0.012, wide=0.046, color='#b9b6ae'):
        """finger 0 index .. 3 little, side 1 = left hand."""
        m = finger_ring(s.fig, finger, 1, at, thick, wide, side).painted(metal_paint(color, '#55524c', 0.30), crease=50)
        return s.add(f'Ring{len(s.M.parts)}', m, 'LeftHand' if side > 0 else 'RightHand')

    # ---- the end
    def finish(s, sizes=None):
        s._skin()
        full, H = 'full' in s.args, s.H
        n = 2048 if full else 1024
        s.tick(f'{s.M.tris} triangles')
        if 'geo' not in s.args:
            s.M.bake(sizes=sizes or dict(head=n, body=n), ao=0.25, ss=1, dirs=32 if full else 16)
            s.tick(s.M.report)
        if s.shape:
            reshape(s.M, s.fig, s.shape)
        crotch = 0.455
        if s.T is not None:
            low = s.T.fine.V[np.abs(s.T.fine.V[:, 0]) < 0.02][:, 1]
            crotch = low[low > 0.40 * H].min() / H - 0.004
        R = r15(s.M, Fields(s.J, s.neck, crotch), s.only)
        p = os.path.join(s.out, s.name + '.glb')
        R.save(p, maps=full)
        s.tick(f'saved {p}: ' + ', '.join(f"{k} {q['mesh'].tris}" for k, q in R.parts.items()))
        return R


def _bare(g):
    """Garment without the parts that cannot be written to disk."""
    for k in list(vars(g)):
        if callable(getattr(g, k)) and not isinstance(getattr(g, k), (Ring, Border)):
            delattr(g, k)
    return g
