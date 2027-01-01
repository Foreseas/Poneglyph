#!/usr/bin/env python3
"""overlay - lays your model over a reference: same camera, same scale, so every difference has a place and a size.

python -B overlay.py own.glb ref.glb out.png                                   whole figures, feet and top aligned
python -B overlay.py own.glb ref.glb head.png --own-span 0.868:1 --ref-span 0.868:1 --level 0.66 --window=-0.36:0.36,-0.04:0.70
python -B overlay.py own.glb ref.glb nose.png ... --window=-0.14:0.14,0.28:0.58 --rows mix,lines,diff --views 0,60,90

Rows (choose with --rows):
own, ref  both as plain grey clay, for the general impression
mix       both half transparent, own warm, reference cold, with their outlines (own red, reference blue)
lines     level lines of the depth like on a map. Where the lines bend differently the FORM differs; where they bend alike
          but lie apart only the position differs
diff      red = own surface too far in front, blue = too far back, white = the same
The text output lists the largest differences as x, y, z, amount and radius in units of the span, ready to be corrected one by one.

--own-span, --ref-span  shares of the height of each file that become 0 and 1, e.g. chin and top of the head
--level y               the front of both models is made equal at this height (a calm place such as the forehead)
"""

import argparse

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from meshkit import *
from meshkit import read_model


def load(path, only=None):
    _, parts, _ = read_model(path)
    parts = [p for p in parts if not only or only.lower() in p['name'].lower()]
    o = np.cumsum([0] + [len(p['V']) for p in parts])
    return np.vstack([p['V'] for p in parts]).astype(float), np.vstack([p['F'] + k for p, k in zip(parts, o)])


def align(M, span=(0.0, 1.0), level=None):
    """Put a model into the common frame: span of its height -> 0..1, middle -> x = 0, front at height `level` -> z = 0.4."""
    V, F = M
    lo, h = V[:, 1].min(), np.ptp(V[:, 1])
    k = (span[1] - span[0]) * h
    V = np.c_[V[:, 0] - (V[:, 0].min() + V[:, 0].max()) / 2, V[:, 1] - lo - span[0] * h, V[:, 2]] / k
    if level is None:
        V[:, 2] -= (V[:, 2].min() + V[:, 2].max()) / 2
    else:
        A = V[F]
        near = (np.abs(A[..., 0]).min(1) < 0.03) & (np.abs(A[..., 1] - level).min(1) < 0.03)
        V[:, 2] += 0.4 - A[near][..., 2].max()
    return V, F


def turn(yaw, pitch=0.0):
    a, p = np.radians(yaw), np.radians(pitch)
    X = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    return X @ np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])


def view(V, F, R, win, W, H):
    """Depth (nan = nothing there) and clay shading of a mesh seen along -z of R."""
    Q = V @ R.T
    s = W / (win[1] - win[0])
    P = np.stack([(Q[:, 0] - win[0]) * s, H - (Q[:, 1] - win[2]) * s, -Q[:, 2]], 1)
    _, tb, b1, b2 = rasterize(P, F, W, H)
    hit = np.nonzero(tb >= 0)[0]
    f, B = F[tb[hit]], np.stack([1 - b1[hit] - b2[hit], b1[hit], b2[hit]], 1)
    n = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]])
    N = np.zeros_like(Q)
    w = weld(Q)
    for k in range(3):
        np.add.at(N, w[F[:, k]], n)
    N = unit(N[w])
    m = unit(np.einsum('nk,nkj->nj', B, N[f]))
    z, sh = np.full(W * H, np.nan), np.zeros(W * H)
    z[hit] = np.einsum('nk,nk->n', B, Q[f, 2])
    sh[hit] = (
        0.30
        + 0.16 * m[:, 1]
        + 0.62 * np.clip(m @ unit([-0.5, 0.75, 0.75]), 0, 1)
        + 0.18 * np.clip(m @ unit([0.8, 0.15, 0.5]), 0, 1)
    )
    return z.reshape(H, W), sh.reshape(H, W).clip(0, 1)


def weld(V, e=1e-5):
    _, i, r = np.unique(np.round(V / e).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return i[r.ravel()]


def thick(m, r=1):
    o = m.copy()
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            o |= np.roll(np.roll(m, dx, 1), dy, 0)
    return o


def edges(z, step):
    """Outline and inner steps of a depth picture."""
    q = np.where(np.isnan(z), -9, z)
    return (np.abs(np.diff(q, axis=1, prepend=q[:, :1])) > step) | (np.abs(np.diff(q, axis=0, prepend=q[:1])) > step)


def levels(z, step):
    q = np.floor(np.where(np.isnan(z), -9, z) / step)
    return ((np.diff(q, axis=1, prepend=q[:, :1]) != 0) | (np.diff(q, axis=0, prepend=q[:1]) != 0)) & ~np.isnan(z)


def heat(d, top):
    t = np.clip(np.nan_to_num(d) / top, -1, 1)[..., None]
    red, blue = np.array([205, 30, 30.0]), np.array([25, 70, 215.0])
    return np.where(t > 0, 250 + (red - 250) * t, 250 + (blue - 250) * -t)


def blur(d, r):
    """Mean over a window, holes left out."""
    ok = ~np.isnan(d)
    a, b = np.where(ok, d, 0), ok.astype(float)
    for ax in (0, 1):
        k = np.ones(2 * r + 1)
        a, b = (np.apply_along_axis(np.convolve, ax, q, k, 'same') for q in (a, b))
    return np.where(ok, a / np.maximum(b, 1e-9), np.nan)


def spots(d, X, count=8, least=0.004):
    """The largest differences, one per place: x, y, z on the reference, amount, radius."""
    d = d.copy()
    out = []
    H, W = d.shape
    gy, gx = np.mgrid[:H, :W]
    for _ in range(count):
        i = np.nanargmax(np.abs(d))
        y, x = divmod(i, W)
        v = d[y, x]
        if abs(v) < least:
            break
        r = 3
        while r < W // 4:
            ring = np.abs(np.hypot(gx - x, gy - y) - r) < 1
            m = np.nanmean(d[ring]) if (~np.isnan(d[ring])).any() else 0
            if m * np.sign(v) < abs(v) * 0.5:
                break
            r += 2
        out.append((X[y, x], v, r))
        d[np.hypot(gx - x, gy - y) < 1.8 * r + 4] = np.nan
        if np.isnan(d).all():
            break
    return out


def overlay(
    own,
    ref,
    out,
    views=(0, 40, 90),
    win=(-0.36, 0.36, -0.04, 0.70),
    top=0.04,
    step=0.02,
    size=720,
    rows=('mix', 'lines', 'diff'),
    report=True,
):
    W, H = size, int(size * (win[3] - win[2]) / (win[1] - win[0]))
    sheet = Image.new('RGB', (W * len(views), H * len(rows)), '#ffffff')
    try:
        font = ImageFont.truetype('arial.ttf', 17)
    except OSError:
        font = ImageFont.load_default()
    for c, yaw in enumerate(views):
        R = turn(yaw)
        (zo, so), (zr, sr) = view(*own, R, win, W, H), view(*ref, R, win, W, H)
        ho, hr = ~np.isnan(zo), ~np.isnan(zr)
        both = ho & hr
        d = np.where(both, zo - zr, np.nan)
        P = {}
        for name, h, s in (('own', ho, so), ('ref', hr, sr)):
            m = np.full((H, W, 3), 228.0)
            m[h] = s[h][:, None] * 225
            P[name] = m, 'own' if name == 'own' else 'reference'
        a, b = so[..., None] * np.array([255, 178, 120.0]), sr[..., None] * np.array([120, 185, 255.0])
        m = np.full((H, W, 3), 250.0)
        m[ho] = a[ho] * 0.55 + 250 * 0.45
        m[hr & ~ho] = b[hr & ~ho] * 0.55 + 250 * 0.45
        m[both] = (a[both] + b[both]) / 2
        w_ = int(size >= 600)
        lo, lr = thick(edges(zo, top * 0.75), w_), thick(edges(zr, top * 0.75), w_)
        m[lr], m[lo], m[lo & lr] = (20, 60, 210), (215, 25, 25), (90, 20, 120)
        P['mix'] = m, 'own red, reference blue'
        m = np.full((H, W, 3), 250.0)
        m[both] = 236
        m[levels(zr, step) | edges(zr, 2.5 * step)] = (30, 80, 220)
        m[levels(zo, step) | edges(zo, 2.5 * step)] = (220, 35, 35)
        P['lines'] = m, f'level lines every {step}'
        m = heat(d, top)
        m[~both] = 214
        m[edges(zr, top * 0.75)] = 60
        P['diff'] = m, f'red = own in front, blue = behind, full = {top}'
        g = ImageDraw.Draw(sheet)
        for r, k in enumerate(rows):
            sheet.paste(Image.fromarray(P[k][0].clip(0, 255).astype(np.uint8)), (c * W, r * H))
            g.text((c * W + 8, r * H + 6), f'yaw {yaw:g}: {P[k][1]}', fill='#222222', font=font)
        if report and both.any():
            s = (win[1] - win[0]) / W
            gy, gx = np.mgrid[:H, :W]
            X = np.stack([win[0] + (gx + 0.5) * s, win[3] - (gy + 0.5) * s, zr], -1) @ R
            q = blur(np.where(np.abs(d) < 3 * top, d, np.nan), 4)
            print(f'yaw {yaw:g}: mean difference {np.nanmean(np.abs(q)):.4f}; largest: x, y, z  amount  radius')
            for p, v, r in spots(q, X, least=0.1 * top):
                print('   ', ' '.join(f'{t:6.3f}' for t in p), f' {v:+.4f}  {r * s:.3f}')
    sheet.save(out)
    print(out, sheet.size)


if __name__ == '__main__':
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    A.add_argument('own'), A.add_argument('ref'), A.add_argument('out')
    A.add_argument('--own-span', default='0:1', help='shares of the height that become 0 and 1')
    A.add_argument('--ref-span', default='0:1')
    A.add_argument('--level', type=float, help='height (0..1 of the span) at which both fronts are made equal')
    A.add_argument('--own-only', help='part of a mesh name'), A.add_argument('--ref-only', help='part of a mesh name')
    A.add_argument('--views', default='0,40,90', help='degrees around the vertical axis')
    A.add_argument(
        '--window', default='-0.55:0.55,-0.03:1.03', help='x0:x1,y0:y1 to look at; write --window=-0.2:0.2,...'
    )
    A.add_argument('--rows', default='own,ref,mix,lines,diff')
    A.add_argument('--range', type=float, default=0.04, help='difference that gets full colour')
    A.add_argument('--step', type=float, default=0.02, help='distance of the level lines')
    A.add_argument('--size', type=int, default=720)
    q = A.parse_args()
    two = lambda t: tuple(float(v) for v in t.split(':'))
    x, y = (two(p) for p in q.window.split(','))
    own, ref = (
        align(load(q.own, q.own_only), two(q.own_span), q.level),
        align(load(q.ref, q.ref_only), two(q.ref_span), q.level),
    )
    if q.level is None:  # no fixed place given: the middle between front and back decides
        f, b = (
            np.nanmedian(view(*own, turn(a), (*x, *y), 240, 240)[0] - view(*ref, turn(a), (*x, *y), 240, 240)[0])
            for a in (0, 180)
        )
        own[0][:, 2] -= (f - b) / 2
    overlay(
        own, ref, q.out, [float(v) for v in q.views.split(',')], (*x, *y), q.range, q.step, q.size, q.rows.split(',')
    )
