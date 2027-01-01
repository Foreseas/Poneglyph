#!/usr/bin/env python3
"""depth_lines - the numbers behind the overlay: depth of your model and of a reference along lines, and cross-sections.

Both models are put into one frame first (see overlay.py): a span of the height becomes 0..1, the middle x = 0, the front at
--level becomes z = 0.4. All numbers printed are in units of that span, `diff` is own minus reference (+ = own stands out).

python -B depth_lines.py own.glb ref.glb --own-span 0.868:1 --ref-span 0.868:1 --level 0.66 --v 0,0.03,0.06,0.09 --range 0.14:0.50
    vertical lines at these x: one row per height. Read a nose, a mouth, a chin as a profile.
python -B depth_lines.py own.glb ref.glb ... --h 0.37,0.40,0.44 --range 0:0.14
    horizontal lines at these heights: one row per x. A steep step in the row is an edge (the wing of a nose): compare where it lies.
python -B depth_lines.py own.glb ref.glb ... --cut 0.05,0,-0.05
    cross-sections at these heights: half width at each depth, widest point, rearmost point. For necks, arms, legs, trunks.

--own-only / --ref-only  part of a mesh name, to measure the skin without hair, eyes or clothes
--yaw                    turn both models first (90 = from the side: the lines then run over the profile)
"""

import argparse

import numpy as np

from overlay import align, load, turn, view


def main():
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    A.add_argument('own'), A.add_argument('ref')
    A.add_argument('--own-span', default='0:1'), A.add_argument('--ref-span', default='0:1')
    A.add_argument('--level', type=float)
    A.add_argument('--own-only'), A.add_argument('--ref-only')
    A.add_argument('--v', help='x of vertical lines'), A.add_argument('--h', help='heights of horizontal lines')
    A.add_argument('--cut', help='heights of cross-sections')
    A.add_argument('--range', default='0:1', help='from:to along the lines')
    A.add_argument('--step', type=float, default=0.01)
    A.add_argument('--yaw', type=float, default=0)
    a = A.parse_args()
    pair = lambda s: tuple(float(v) for v in s.split(':'))
    M = [
        align(load(p, o), pair(s), a.level)
        for p, o, s in ((a.own, a.own_only, a.own_span), (a.ref, a.ref_only, a.ref_span))
    ]
    r0, r1 = pair(a.range)
    if a.v or a.h:
        cs = [float(v) for v in (a.v or a.h).split(',')]
        x0, x1 = (min(cs) - 0.03, max(cs) + 0.03) if a.v else (r0 - 0.03, r1 + 0.03)
        y0, y1 = (r0 - 0.03, r1 + 0.03) if a.v else (min(cs) - 0.03, max(cs) + 0.03)
        px = 1000 / max(x1 - x0, y1 - y0)
        W, H = int((x1 - x0) * px) + 1, int((y1 - y0) * px) + 1
        Z = [view(V, F, turn(a.yaw), (x0, x1, y0, y1), W, H)[0] for V, F in M]
        name = 'x' if a.v else 'y'
        print(('    y ' if a.v else '    x ') + ''.join(f'| {name}={c:<6.3f}  own    ref    diff ' for c in cs))
        steps = np.arange(r1, r0 - 1e-6, -a.step) if a.v else np.arange(r0, r1 + 1e-6, a.step)
        for t in steps:
            row = []
            for c in cs:
                x, y = (c, t) if a.v else (t, c)
                i, j = int((y1 - y) * px), int((x - x0) * px)
                v = [
                    np.nanmean(z[max(i - 1, 0) : i + 2, max(j - 1, 0) : j + 2])
                    if np.isfinite(z[max(i - 1, 0) : i + 2, max(j - 1, 0) : j + 2]).any()
                    else np.nan
                    for z in Z
                ]
                row.append(f'|           {v[0]:6.3f} {v[1]:6.3f} {v[0] - v[1]:+6.3f} ')
            print(f'{t:6.3f}' + ''.join(row))
    if a.cut:
        t = np.linspace(0, 1, 8)[None, :, None]
        P = []
        for V, F in M:  # points along the edges too, so that coarse meshes are cut as cleanly as fine ones
            V = V @ turn(a.yaw).T
            E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
            P.append(np.vstack([V, (V[E[:, 0]][:, None] * (1 - t) + V[E[:, 1]][:, None] * t).reshape(-1, 3)]))
        zmin = min(p[:, 2].min() for p in P)
        zmax = max(p[:, 2].max() for p in P)
        for y in (float(v) for v in a.cut.split(',')):
            S = [p[np.abs(p[:, 1] - y) < 0.008] for p in P]
            zs = np.arange(
                np.floor(max(s[:, 2].max(initial=zmin) for s in S) / 0.05) * 0.05,
                min(s[:, 2].min(initial=zmax) for s in S) - 0.05,
                -0.05,
            )
            R = [[np.abs(s[np.abs(s[:, 2] - z) < 0.012][:, 0]).max(initial=0) for z in zs] for s in S]
            print(f'height {y:.3f}:  depth z ' + ' '.join(f'{z:6.2f}' for z in zs))
            for n, s, r in zip(('own', 'ref'), S, R):
                print(
                    f'   {n} half width      '
                    + ' '.join(f'{v:6.3f}' if v else '     -' for v in r)
                    + (
                        f'   widest {np.abs(s[:, 0]).max():.3f}  rear {s[:, 2].min():.3f}  front {s[:, 2].max():.3f}'
                        if len(s)
                        else '   nothing at this height'
                    )
                )
            print('   diff                ' + ' '.join(f'{p - q:+6.3f}' if p and q else '      ' for p, q in zip(*R)))


if __name__ == '__main__':
    main()
