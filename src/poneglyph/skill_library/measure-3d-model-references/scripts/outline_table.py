#!/usr/bin/env python3
"""outline_table - the outline of your model and of a reference as numbers, height by height.

python -B outline_table.py own.glb ref.glb --own-span 0:0.864 --ref-span 0:0.868 --level 1.10

Both models are put into one frame first (see overlay.py). For every height it prints, own, reference and own minus reference:
  middle   half width of the piece that holds the middle line: trunk, neck, head, or both legs up to the gap between them
  outer    half width of everything at that height: arms, hair, a wide coat
  front    foremost point seen from the side
  back     rearmost point seen from the side
Use it first, before any detail: a shoulder that sits too low or a belly that stands too far forward moves everything attached
to it, and no amount of work on the face hides it. Differences are in units of the span (1 = soles to chin in the example).

--own-only / --ref-only  part of a mesh name, to measure the body without hair or the skin without clothes
"""

import argparse

import numpy as np

from overlay import align, load, turn, view


def table(M, win, W, step):
    H = int(W * (win[3] - win[2]) / (win[1] - win[0]))
    px = W / (win[1] - win[0])
    zf = ~np.isnan(view(*M, turn(0), win, W, H)[0])
    zs = ~np.isnan(view(*M, turn(90), win, W, H)[0])
    xs = win[0] + (np.arange(W) + 0.5) / px
    out = {}
    for y in np.arange(win[2] + 0.02, win[3] - 0.019, step):
        i = int((win[3] - y) * px)
        r, c = zf[i - 1 : i + 2].any(0), W // 2
        if not r[c - 2 : c + 3].any():
            mid = np.nan
        else:
            j = k = c
            while j < W - 1 and r[j : j + 4].any():  # the run that holds the middle
                j += 1
            while k > 0 and r[k - 3 : k + 1].any():
                k -= 1
            mid = (xs[j] - xs[k]) / 2
        e, s = np.where(r)[0], np.where(zs[i - 1 : i + 2].any(0))[0]
        out[round(float(y), 3)] = (
            mid,
            (xs[e[-1]] - xs[e[0]]) / 2 if len(e) else np.nan,
            -xs[s[0]] if len(s) else np.nan,  # seen from the model's left side the front is at the left of the picture
            -xs[s[-1]] if len(s) else np.nan,
        )
    return out


def main():
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    A.add_argument('own'), A.add_argument('ref')
    A.add_argument('--own-span', default='0:1'), A.add_argument('--ref-span', default='0:1')
    A.add_argument('--level', type=float, help='height at which both fronts are made equal')
    A.add_argument('--own-only'), A.add_argument('--ref-only')
    (
        A.add_argument('--range', default='0:1.2', help='heights from:to'),
        A.add_argument('--step', type=float, default=0.02),
    )
    a = A.parse_args()
    pair = lambda s: tuple(float(v) for v in s.split(':'))
    r0, r1 = pair(a.range)
    win = (-0.75, 0.75, r0 - 0.02, r1 + 0.02)
    T = [
        table(align(load(p, o), pair(s), a.level), win, 1500, a.step)
        for p, o, s in ((a.own, a.own_only, a.own_span), (a.ref, a.ref_only, a.ref_span))
    ]
    print(
        'height |  middle: own   ref   diff |   outer: own   ref   diff |   front: own   ref   diff |    back: own   ref   diff'
    )
    worst = []
    for y in sorted(T[0], reverse=True):
        p, q = T[0][y], T[1][y]
        print(f'{y:6.2f} | ' + ' | '.join(f'       {p[k]:6.3f} {q[k]:6.3f} {p[k] - q[k]:+6.3f}' for k in range(4)))
        worst += [
            (abs(p[k] - q[k]), y, ('middle', 'outer', 'front', 'back')[k], p[k] - q[k])
            for k in range(4)
            if np.isfinite(p[k] - q[k])
        ]
    print(
        'largest differences: '
        + ';  '.join(f'{n} at height {y:.2f}: {d:+.3f}' for _, y, n, d in sorted(worst, reverse=True)[:6])
    )


if __name__ == '__main__':
    main()
