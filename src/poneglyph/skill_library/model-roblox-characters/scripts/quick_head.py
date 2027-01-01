#!/usr/bin/env python3
"""quick_head - builds only the head of a figure, in about half a minute, for work on face form and face paint.

python -B quick_head.py lab                                              neutral head with hair -> lab.glb, lab.json
python -B quick_head.py lab "dict(jaw=0.95, nose=1.1, lips=1.0)" bald    face settings as for Character(face=...), no hair
python -B quick_head.py lab "dict()" "dict(tone='#c08262', stubble=0.0)" second dict: settings of Character.skin(...)

A whole figure takes minutes, a head half a minute: change ONE thing, build, measure against the reference, repeat. When the
head is right, put the same settings into the figure. lab.json holds the frame of the head (chin height, head height) for
the measuring tools: always read it from there, a remembered number goes stale with the next change of the proportions.
"""

import json
import sys
import time

from character import *

t0 = time.time()
name = sys.argv[1] if len(sys.argv) > 1 else 'lab'
dicts = [eval(a) for a in sys.argv[2:] if a.startswith('dict(')]
face, look_ = (dicts + [{}, {}])[:2]
H = 5.7
J = skeleton(H)
face, shape = split_face(face)
fig = figure(J, head_=head(**face))
h, ho = fig.h, fig.head
f = surface(fig, np.array([-0.46, -0.30, -0.52]) * h + ho, np.array([0.46, 1.04, 0.56]) * h + ho, 0.0095 * h)
f = join(split(f, f.V[:, 1] - ho[1] + 0.27 * h)[1])  # cut below the neck
f = polish(refine(f, fig, 0.0032 * h, bend=9), 5)


def weight(P):
    """where the reduced mesh keeps its triangles: eyes, nose, mouth line, ears; fewer on the scalp"""
    q = (P - ho) / h
    b = lambda p, r: np.exp(-0.5 * (((np.abs(q) - p) / r) ** 2).sum(1))
    front = q[:, 2] > 0.1
    w = (
        1.62
        + 2.4 * b([0.09, 0.40, 0.42], [0.10, 0.16, 0.13]) * front
        + 2.2 * b([0.05, 0.215, 0.42], [0.06, 0.030, 0.08]) * front
    )
    w += (
        3.0 * b([0.05, 0.237, 0.40], [0.08, 0.012, 0.08]) * front
        + 2.0 * b([0.04, 0.350, 0.42], [0.04, 0.020, 0.05]) * front
    )
    return w + 1.2 * b([0.32, 0.43, 0.05], [0.06, 0.12, 0.10]) - 0.45 * ramp(q[:, 1], 0.62, 0.72)


low = reduce(f, 6000, weight)
low.crease[:] = 180
M = Model(name)
ROOTS = roots(30, 76)
look = dict(hair=1.0, fade=0.3, stubble=0.3, brows=0.35, parts=ROOTS)
look.update(look_)
M.add('Head', unwrap(low.painted(skin_paint(fig, Detail(f), **look))), material='head')
r = EYE_R * EYE_SIZE * h
for k in (1, -1):
    e = (EYE * [k, 1, 1]) * h + ho
    M.add('Eyes', eyeball(r, e).painted(eye_paint(e, r), density=2.5, ao=0.25), material='head')
C = Character.__new__(Character)  # only its helpers for brows and hair are used
C.fig, C.M, C.only, C.H = fig, M, {}, H
C.brows()
if 'bald' not in sys.argv:
    behind = lambda p: p[2] > np.interp(p[1], *HAIRLINE) - 0.02
    C.hair(
        locks(
            fig,
            parted(0.05, 0.40, 0.52, 0.56),
            where=ROOTS,
            r=0.0125,
            cuffs=0,
            gravity=1.0,
            sides=5,
            rows=17,
            bump=0.12,
            skip=behind,
            wild=0.05,
            seed=4,
            rise=0.05,
            band='#2a2624',
        )
    )
M.bake(sizes=dict(head=1536), ao=0.25, ss=1, dirs=20)
if shape:
    reshape(M, fig, shape)
M.save(name + '.glb', maps=False)
json.dump(dict(chin=float(ho[1]), head_height=float(h), front=float(ho[2]), middle=0.0), open(name + '.json', 'w'))
print(f'{time.time() - t0:.0f} s  {name}.glb  chin at y {ho[1]:.4f}, head height {h:.4f} studs')
