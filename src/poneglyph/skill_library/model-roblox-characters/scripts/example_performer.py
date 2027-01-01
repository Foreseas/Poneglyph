"""example_performer: tank top, tattooed arms, cargo trousers, twisted locks, two necklaces, rings."""

import art
from character import *

C = Character(
    'performer',
    heads=7.5,
    face=dict(
        jaw=1.04,
        nose=1.08,
        lips=1.02,
        cheek=1.25,
        wide=1.03,
        long=0.03,
        eyes_apart=0.008,
        eye_tilt=-0.004,
        nose_long=0.012,
        bridge=0.010,
        mouth_wide=-0.006,
        chin_wide=0.012,
        forehead=0.010,
    ),
)
J, H, fig = C.J, C.H, C.fig
C.shoes()
C.trousers(straps=(0.262, 0.232), pockets=('front', 'back', 'cargo', 'pouch'), wide=-0.003, paint=dict(base='#3f4a5c'))
C.top('tank', paint=dict(base='#ded9cc'))

# ---- skin with line art that is wrapped around the arms by angle and length
arm = Ring([J['LeftUpperArm'], J['LeftLowerArm'], J['LeftHand']])
left, right, front = art.sleeve_left(), art.sleeve_right(), art.chest()


def tattoos(c, color='#23181a', strength=0.80):
    P = c.P
    t, a, r = arm(np.c_[np.abs(P[:, 0]), P[:, 1:]])
    on = ramp(np.abs(P[:, 0]), 0.098 * H, 0.112 * H) * (r < 0.055 * H) * (t > -0.12)
    u, v = ((a - 90) / 360 + 0.5) % 1, t / 0.95 + 0.02
    s = np.where(P[:, 0] > 0, art.sample(left, u, v), art.sample(right, 1 - u, v)) * on
    s = np.maximum(
        s, art.sample(front, P[:, 0] / 0.62 + 0.5, (0.812 * H - P[:, 1]) / 0.62) * (c.N[:, 2] > 0.15) * (P[:, 2] > 0)
    )
    c.color = mixc(c.color, color, s * strength)
    c.rough = c.rough + 0.05 * s


ROOTS = roots(30, 76)
C.skin(draw=tattoos, eyes='#3b4a2c', hair=1.0, fade=0.3, stubble=0.25, brows=0.35, parts=ROOTS)
C.brows()
behind = lambda p: p[2] > np.interp(p[1], *HAIRLINE) - 0.02  # no braid grows in front of the painted hairline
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

# ---- jewellery
long_, short = C.necklace(0.435, 0.021, 0.004), C.necklace(0.375, 0.017, 0.0015)
C.links(short).cord(long_)
c, n = C.hang_at(long_, below=0.10)
silver = metal_paint('#b9b6ae', '#55524c', 0.32)
C.add('Planet', ball(0.056, 14, 9).move(*c).painted(metal_paint('#4b4a4c', '#1c1b1c', 0.40), crease=180), 'UpperTorso')
up = unit(np.array([0.30, 1.0, 0]) + n * 0.55)
x = unit(np.cross(up, n))
y, a = np.cross(x, up), np.radians(np.arange(0, 360, 20))
C.add(
    'Orbit',
    tube(
        c + 0.100 * (np.outer(np.cos(a), x) + np.outer(np.sin(a), y)),
        0.017,
        sides=5,
        rows=18,
        flat=0.32,
        up=up,
        closed=True,
    ).painted(silver, crease=70),
    'UpperTorso',
)
C.add(
    'Eyelet',
    link(c + [0, 0.068, 0], (0, 1, 0), x, 0.056, 0.038, 0.008, rows=8).painted(silver, crease=70),
    'UpperTorso',
)
C.ring(2, 1).ring(1, -1, color='#6d6a66').studs()

# ---- loose ends of the lower band on the right leg, laid on the cloth
v = C.T.fine.V
for dz, L, lean in ((0.010, 0.34, 0.05), (-0.045, 0.27, -0.10)):
    q = []
    for t in np.linspace(0, 1, 6):
        yy, zz = C.T.straps[1] * H - L * t, -0.004 * H + dz + lean * t
        near = (np.abs(v[:, 1] - yy) < 0.03) & (np.abs(v[:, 2] - zz) < 0.05) & (v[:, 0] < 0)
        q.append([v[near, 0].min() - 0.016 - 0.020 * math.sin(math.pi * t), yy, zz])
    C.add(
        f'Strap{L}',
        tube(np.array(q), 0.024, sides=4, rows=7, flat=0.24, up=(0, 0, 1)).painted(
            leather_paint('#2b2a28', '#4a4844'), crease=50
        ),
        'RightLowerLeg',
    )
C.finish()
