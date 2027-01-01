"""planet - broken planet with a sound cube inside, rides and villages on its crust.
Shapes are built in planet radii (radius = 1, +Y up, front = +Z) and saved in studs.

python -B example_broken_planet.py [geo] [full] [new | new:<stage> ...]"""

import itertools
import pickle
import time

from garment import *
from looks import *
from sculpt import _frame

t0 = time.time()
args = sys.argv[1:]
R = 75.0  # studs


def tick(s):
    print(f'{time.time() - t0:6.1f} s', s, flush=True)


def stage(name, make):
    os.makedirs('cache', exist_ok=True)
    p = f'cache/planet_{name}.pkl'
    if os.path.exists(p) and 'new:' + name not in args and 'new' not in args:
        return pickle.load(open(p, 'rb'))
    r = make()
    pickle.dump(r, open(p, 'wb'))
    tick(name)
    return r


# ------------------------------------------------------------------ directions


def way(yaw, pitch):
    """Direction: yaw 0 = front, 90 = the planet's left (+X), pitch up."""
    a, b = math.radians(yaw), math.radians(pitch)
    return np.array([math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b)])


def arc_dist(D, a, b, n=20):
    """Angle in degrees between directions D and the shortest arc a-b, and the share 0..1 along it."""
    w = math.acos(np.clip(a @ b, -1, 1))
    t = np.linspace(0, 1, n)[:, None]
    Q = ((np.sin((1 - t) * w) * a + np.sin(t * w) * b) / math.sin(w)).astype(F32)
    c = D @ Q.T
    k = c.argmax(1)
    return np.degrees(np.arccos(np.clip(c[np.arange(len(D)), k], -1, 1))), k / (n - 1)


def polar(P):
    r = np.sqrt((P * P).sum(1)) + F32(1e-6)
    return r, P / r[:, None]


# ------------------------------------------------------------------ the crust: plates that fit together like a puzzle

FRONT = way(6, 30)
SEEDS = [  # direction, how far out, sideways drift, tilt in degrees around (axis), scale
    # small pieces in front of the core
    (way(4, 30), 0.62, (0.05, 0.16, 0.0), 38, 0.86),
    (way(-20, 46), 0.42, (-0.12, 0.12, 0.0), -24, 0.94),
    (way(26, 50), 0.46, (0.12, 0.12, 0.0), 30, 0.94),
    (way(-26, 16), 0.30, (-0.20, -0.02, 0.0), 26, 0.92),
    (way(33, 18), 0.27, (0.20, -0.02, 0.0), -30, 0.92),
    (way(2, 4), 0.32, (-0.04, -0.22, 0.0), -34, 0.90),
    # plates
    (way(-10, 78), 0.20, (0.0, 0.0, 0.0), -15, 1.0),
    (way(-62, 34), 0.16, (0.0, 0.0, 0.0), 13, 1.0),
    (way(72, 36), 0.17, (0.0, 0.0, 0.0), -13, 1.0),
    (way(-52, -20), 0.12, (0.0, 0.0, 0.0), -10, 1.0),
    (way(48, -24), 0.15, (0.0, 0.0, 0.0), 11, 1.0),
    (way(-2, -46), 0.11, (0.0, 0.0, 0.0), 8, 1.0),
    (way(-118, 8), 0.06, (0.0, 0.0, 0.0), 6, 1.0),
    (way(118, -2), 0.09, (0.0, 0.0, 0.0), -8, 1.0),
    (way(178, 42), 0.08, (0.0, 0.0, 0.0), 8, 1.0),
    (way(172, -18), 0.15, (0.0, 0.0, 0.0), -11, 1.0),
    (way(-140, -46), 0.12, (0.0, 0.0, 0.0), 10, 1.0),
    (way(92, -62), 0.15, (0.0, 0.0, 0.0), -10, 1.0),
]
C = np.array([q[0] for q in SEEDS])


def warp(D):
    """Borders wander in big bays and break in blocks."""
    q = np.stack([noise(D, 2.1, 2, s) - 0.5 for s in (1, 2, 3)], 1) * F32(0.40)
    b = np.stack([noise(D, 7.0, 1, s) for s in (4, 5, 6)], 1)
    b = (np.floor(b * 5) + np.clip((b * 5 % 1 - 0.5) * 2.5 + 0.5, 0, 1)) / 5
    W = D + q + (b - 0.5) * F32(0.075)
    return W / np.sqrt((W * W).sum(1))[:, None]


def border(D, i):
    """Angle in degrees to the edge of plate i, > 0 inside."""
    W = warp(D)
    d = np.full(len(D), 180.0, F32)
    for j in range(len(C)):
        if j != i:
            n = (C[i] - C[j]).astype(F32)
            d = np.minimum(d, np.degrees(np.arcsin(np.clip(W @ (n / np.linalg.norm(n)), -1, 1))))
    return d


_CH = np.random.default_rng(5).random((32, 32, 32, 3)).astype(F32) * F32(0.9)


def chisel(P, cell):
    """Knapped stone: hollow facets with sharp ridges between them, 0 .. about 1."""
    q = np.asarray(P, F32) / F32(cell) + F32(100.37)
    g = np.floor(q)
    f, g = q - g, g.astype(np.int32)
    best = np.full(len(q), 9.0, F32)
    for d in itertools.product((-1, 0, 1), repeat=3):
        k = (g + d) & 31
        v = _CH[k[:, 0], k[:, 1], k[:, 2]] + np.asarray(d, F32) - f
        best = np.minimum(best, (v * v).sum(1))
    return best


LAYER = np.array([0.77, 0.838, 0.895, 0.930, 0.972, 1.04])  # heights of the rock layers
JUT = np.array([0.2, -0.9, 0.7, -0.5, 0.5])  # how far each one stands out, in degrees


def layers(r, D):
    """Height in the rock with the layers slightly tilted and wavy -> height, number of the layer, share 0..1 inside it."""
    h = r - 0.045 * (noise(D, 1.6, 2, 14) - 0.5) - 0.012 * (noise(D, 7, 1, 15) - 0.5)
    k = np.clip(np.searchsorted(LAYER, h) - 1, 0, len(JUT) - 1)
    return h, k, np.clip((h - LAYER[k]) / (LAYER[k + 1] - LAYER[k]), 0, 1)


def rock(P, r, D, small=1.0):
    """What is missing from the wall of a plate, in degrees: layers, big and small facets. small = 0: plain shape for the light mesh."""
    h, k, f = layers(r, D)
    nxt = JUT[np.minimum(k + 1, len(JUT) - 1)]
    out = (JUT[k] + (nxt - JUT[k]) * ramp(f, 0.62, 1.0)) * (0.4 + 1.2 * noise(D, 3.0, 1, 16)) * (0.45 + 0.55 * small)
    slope_ = 3.2 * ramp(h, 0.80, 1.0) + 1.2 * ramp(h, 0.985, 1.02)  # cliffs lean back, so they are seen from outside
    return (0.6 + slope_ - out + 4.2 * chisel(P, 0.19) + (1.5 * chisel(P, 0.075) if small else 0.45)).astype(F32)


CRATERS = [  # direction, radius, depth
    (way(-50, -24), 0.21, 0.034), (way(122, -6), 0.20, 0.032), (way(-124, 12), 0.18, 0.030), (way(80, 40), 0.14, 0.024),
    (way(-66, 40), 0.15, 0.025), (way(-104, -10), 0.10, 0.018), (way(48, -26), 0.15, 0.025), (way(170, -24), 0.15, 0.024),
    (way(-172, 50), 0.15, 0.024), (way(-8, -46), 0.16, 0.026), (way(166, 34), 0.075, 0.013), (way(62, 28), 0.07, 0.012),
    (way(-52, 27), 0.06, 0.010), (way(-140, -50), 0.13, 0.021), (way(100, -60), 0.12, 0.020), (way(6, 80), 0.12, 0.020),
]  # fmt: skip


def height(D):
    """Relief of the ground at directions D."""
    h = 0.034 * (noise(D, 1.7, 3, 7) - 0.5) + 0.012 * (noise(D, 6.5, 3, 8) - 0.5)
    for c, w, a in CRATERS:
        t = np.arccos(np.clip(D @ F32(c), -1, 1)) / w * (1 + 0.16 * (noise(D, 6, 2, 9) - 0.5))
        h += a * (np.where(t < 1, 1.0 * t**3 - 0.80, 0) + np.where(t >= 1, 0.20 * np.exp(-(((t - 1) / 0.30) ** 2)), 0))
    return h.astype(F32)


def plate(i, P, small=1.0):
    """Plate number i of the crust at its place in the whole planet."""
    P = np.asarray(P, F32)
    r, D = polar(P)
    rough = 0.10 * (noise(P, 2.6, 2, 12) - 0.5)
    e = border(D, i)
    d = smax(r - (1 + height(D)), (0.775 + rough) - r, 0.035)
    near = e < 9
    e[near] -= rock(P[near], r[near], D[near], small) * F32(1 if SEEDS[i][4] == 1 else 0.6)
    inner = (r < 0.86) & (r > 0.70)
    d[inner] = smax(d[inner], (0.775 + rough[inner] + 0.035 * chisel(P[inner], 0.17)) - r[inner], 0.02)
    return smax(d, -e * F32(math.pi / 180) * r * F32(0.75), 0.014).astype(F32)


def pose(i):
    """Turn, scale and shift that bring plate i from the whole planet to where it floats: x -> (x - m) @ A + b."""
    c, far, drift, deg, k = SEEDS[i]
    m = c * 0.90
    axis = unit(np.cross(c, unit(FRONT + 0.05)) + 0.35 * np.cross(c, [0.3, 1, 0.2]) + (0.25 * c if k < 1 else 0))
    return m, rot(axis, deg).T * k, m + c * far + np.asarray(drift)


def moved(i, V):
    m, A, b = pose(i)
    return (V - m) @ A + b


def plates():
    """Every plate twice: with all details for the maps, and as a calm shape from which the light mesh is made."""
    out = []
    g = sphere_dirs(6000)
    for i, c in enumerate(C):
        D = g[border(g.astype(F32), i) > -2]
        X = np.vstack([D * 0.70, D * 1.05])
        lo, hi = X.min(0) - 0.05, X.max(0) + 0.05
        out.append(
            (
                solid(surface(lambda P: plate(i, P), lo, hi, 0.0135)),
                solid(surface(lambda P: plate(i, P, 0), lo, hi, 0.017)),
            )
        )
    return out


# ------------------------------------------------------------------ the sound cube

CUBE = 0.290  # half edge
CONE = CUBE * 0.735  # radius of the loudspeakers
TILT = rot(unit([1, 0.25, 0.2]), 16) @ rot('y', 24)
SIX = np.vstack([np.eye(3), -np.eye(3)])


def case(P):
    d = sd_box(P, (0, 0, 0), (CUBE,) * 3, 0.062)
    a = np.abs(P)
    for k in range(3):
        u, v = (k + 1) % 3, (k + 2) % 3
        rr = np.hypot(P[:, u], P[:, v])
        d = smax(d, -np.maximum(rr - CONE * 1.06, CUBE * 0.62 - a[:, k]), 0.008)  # hole for the loudspeaker
        frame = np.maximum(a[:, u], a[:, v])
        d = d + 0.007 * ramp(np.abs(frame - CUBE * 0.80), 0.006, 0.002) * (rr > CONE * 1.12) * (a[:, k] > CUBE * 0.93)
    return d


def loudspeaker():
    p = [
        (1.13, -0.30),
        (1.14, 0.045),
        (1.08, 0.085),
        (0.985, 0.060),
        (0.965, 0.010),
        (0.89, 0.070),
        (0.80, -0.01),
        (0.58, -0.130),
        (0.36, -0.235),
        (0.33, -0.155),
        (0.18, -0.080),
    ]
    return lathe([(a * CONE, b * CONE) for a, b in p][::-1], 24)


# ------------------------------------------------------------------ paint

SOIL, SAND, BASALT, MEADOW, MOSS, WATER, SHORE, ROAD = (
    '#a85a43',
    '#dba06c',
    '#5d3340',
    '#3c7f78',
    '#86b98f',
    '#155a78',
    '#f0d9ab',
    '#ecd7b0',
)
STRATA = ['#6f3440', '#b5664b', '#8a4048', '#d99a6a', '#7a3a44']  # one colour per rock layer, from the inside out
LAKES = [0, 3, 6, 9, 13]  # these craters hold water
MAGMA, HOT = '#ff6a1c', '#ffd27a'


def crater_t(D, i):
    c, w, _ = CRATERS[i]
    return np.arccos(np.clip(D @ F32(c), -1, 1)) / w * (1 + 0.16 * (noise(D, 6, 2, 9) - 0.5))


def cells(P, cell, seed=0):
    """Distance to the nearest border between random cells, 0 on the border: cracked mud, paving, magma veins."""
    q = np.asarray(P, F32) / F32(cell) + F32(57.13 + seed * 9.7)
    g = np.floor(q)
    f, g = q - g, g.astype(np.int32)
    a, b = np.full(len(q), 9.0, F32), np.full(len(q), 9.0, F32)
    for d in itertools.product((-1, 0, 1), repeat=3):
        k = (g + d) & 31
        v = _CH[k[:, 0], k[:, 1], k[:, 2]] + np.asarray(d, F32) - f
        e = np.sqrt((v * v).sum(1))
        b = np.where(e < a, a, np.minimum(b, e))
        a = np.minimum(a, e)
    return b - a


def land(c, D, roads):
    """Colours of the ground: soil, sand, meadows, water in some craters, roads and town lights."""
    n1, n2, n3, n4 = noise(D, 2.2, 3, 41), noise(D, 5.5, 3, 42), noise(D, 22, 3, 43), noise(D, 80, 2, 44)
    q = mixc(np.broadcast_to(rgb(SOIL), (c.n, 3)), SAND, ramp(n1 + 0.35 * (n3 - 0.5), 0.46, 0.66))
    q = mixc(q, BASALT, 0.75 * ramp(n2 + 0.30 * (n3 - 0.5), 0.58, 0.74))
    green = ramp(noise(D, 1.9, 3, 45) + 0.30 * (n2 - 0.5) + 0.16 * (n3 - 0.5), 0.53, 0.60)
    grass = mixc(np.broadcast_to(rgb(MEADOW), (c.n, 3)), MOSS, ramp(n3 + 0.4 * (n4 - 0.5), 0.35, 0.75))
    q = mixc(q, grass, green * 0.92)
    q = mixc(q, SAND, 0.35 * ramp(c.bend, 0.0, 0.06))
    rough = np.full(c.n, 0.92)
    bump = (n3 - 0.5) * 0.0022 + (n4 - 0.5) * 0.0016 + green * (noise(D, 170, 1, 46) - 0.5) * 0.0022
    glow = np.zeros(c.n)
    for i in range(len(CRATERS)):
        t = crater_t(D, i)
        w = CRATERS[i][1]
        if i in LAKES:
            sea = ramp(t, 0.735, 0.715)
            q = mixc(q, SHORE, ramp(t, 0.86, 0.80) * 0.9)
            deep = mixc(np.broadcast_to(rgb('#3fb0b0'), (c.n, 3)), WATER, ramp(t, 0.70, 0.45))
            foam = np.exp(-(((t - 0.70 + 0.03 * (n4 - 0.5)) / 0.010) ** 2))
            q = mixc(q, mixc(deep, '#eafaf2', 0.6 * foam), sea)
            rough = rough * (1 - sea) + 0.12 * sea
            bump = bump * (1 - sea) + sea * 0.0016 * (noise(D, 120, 2, 47) - 0.5)
        else:
            q = mixc(q, BASALT, 0.55 * ramp(t, 0.95, 0.55))
            q = mixc(q, SAND, 0.55 * np.exp(-(((t - 1.02) / 0.09) ** 2)) * (0.6 + 0.8 * n3))
    for a, b, wide in roads:
        d, t = arc_dist(
            unit(D + (np.stack([noise(D, 4, 2, s) - 0.5 for s in (51, 52, 53)], 1)) * 0.10).astype(F32), a, b, 40
        )
        d = d * math.pi / 180  # radii
        m = ramp(d, wide * 1.15, wide * 0.95)
        q = mixc(q, BASALT, 0.55 * ramp(d, wide * 2.0, wide * 1.2) * (1 - m))
        q = mixc(q, ROAD, m * (0.75 + 0.3 * n4))
        q = mixc(q, '#8f6a4f', m * 0.55 * ramp(np.abs(d - wide * 0.45), wide * 0.14, wide * 0.05))  # wheel tracks
        bump = bump * (1 - 0.7 * m) - 0.0012 * m
    return q, rough, bump, glow


def plate_paint(i, fine, roads):
    """Paint for plate i while it still lies in the whole planet, so ground, layers and roads run on across the cracks."""

    def paint(c):
        c.detail(fine)
        P = c.P.astype(F32)
        r, D = polar(P)
        up = (c.N * D).sum(1)
        e = border(D, i) * F32(math.pi / 180)
        top = ramp(r - (1 + height(D)), -0.030, -0.012) * ramp(up, 0.15, 0.45)
        inside = ramp(-up, 0.35, 0.65) * ramp(r, 0.90, 0.86)
        # the cliff
        h, k, f = layers(r, D)
        S = np.array([rgb(q) for q in STRATA])
        nxt = np.minimum(k + 1, len(S) - 1)
        q = S[k] * (1 - ramp(f, 0.86, 0.96))[:, None] + S[nxt] * ramp(f, 0.86, 0.96)[:, None]
        thin = noise(np.c_[h * 95, D[:, 0] * 2 + D[:, 2] * 1.3, D[:, 1] * 2], 1.0, 2, 61)
        n1, n2 = noise(P, 9, 3, 62), noise(P, 34, 3, 63)
        q = q * (0.72 + 0.34 * thin + 0.26 * (n1 - 0.5) + 0.20 * (n2 - 0.5))[:, None]
        q = q * (0.80 + 0.30 * ramp(up, -0.5, 0.7))[:, None]
        streak = noise(D, 45, 2, 64)
        q = mixc(q, '#3a1c2b', 0.30 * ramp(streak, 0.60, 0.85))
        bump = 0.0050 * (thin - 0.5) + 0.0050 * (n2 - 0.5)
        # inner side: dark rock with glowing cracks, hotter towards the core
        w = np.stack([noise(P, 7, 2, s) - 0.5 for s in (71, 72, 73)], 1) * 0.07
        v = np.minimum(cells(P + w, 0.150), 0.05 + 2.2 * cells(P - w, 0.075, 3))
        hot = np.maximum(inside, ramp(r, 0.875, 0.80)) * (0.45 + 0.9 * noise(P, 3.0, 2, 74))
        vein = np.exp(-((v / 0.050) ** 2)) * ramp(hot, 0.35, 0.75)
        halo = np.exp(-((v / 0.19) ** 2)) * ramp(hot, 0.35, 0.95)
        base = mixc(
            q, np.clip(rgb('#3b2036') * (0.7 + 0.7 * n1)[:, None], 0, 1), np.maximum(inside, 0.8 * ramp(r, 0.86, 0.79))
        )
        q = mixc(base, '#a83312', 0.70 * halo)
        q = mixc(q, MAGMA, vein)
        q = mixc(q, HOT, ramp(vein, 0.70, 0.98))
        glow = np.clip(0.55 * halo * (1 - vein) + 1.0 * vein, 0, 1)
        # the ground
        g, rough, bg, _ = land(c, D, roads)
        lip = ramp(e, 0.10, 0.035) * top  # dry, crumbled soil along the edge
        g = mixc(g, '#8a4a3a', 0.65 * lip * (0.5 + n2))
        c.color = np.clip(mixc(q, g, top), 0, 1)
        c.rough = 0.95 * (1 - top) + rough * top
        c.height += bump * (1 - top) + bg * top
        c.color = np.clip(c.color * (0.86 + 0.20 * ramp(c.N[:, 1], -0.8, 0.8))[:, None], 0, 1)
        cavity(c, 0.50, 0.22, 0.10)
        c.over(glow * (1 - top), glow=1.0)

    return paint


def cube_paint(c, plain=True):
    """Dark case with worn edges, panel joints, screws, light bars."""
    a = np.abs(c.P)
    k = np.abs(c.N).argmax(1)
    u, v = (
        np.take_along_axis(a, ((k + 1) % 3)[:, None], 1)[:, 0],
        np.take_along_axis(a, ((k + 2) % 3)[:, None], 1)[:, 0],
    )
    s = CUBE
    n = c.noise(14, 3, 81)
    c.fill('#2a2d38', rough=0.55, metal=0.0, vary=0.05, freq=5)
    rr = np.hypot(u, v)
    frame = np.maximum(u, v)
    deep = np.take_along_axis(a, k[:, None], 1)[:, 0]
    edge = np.sort(a, 1)[:, 1]
    c.over(ramp(edge, s * 0.90, s * 0.97) * (0.55 + 0.6 * n), '#c7a15a', 0.32, 0.9)  # brass edges, rubbed
    c.over(ramp(np.abs(frame - s * 0.80), 0.008, 0.003) * (rr > CONE * 1.12), '#0d0e13', 0.8, 0.0)
    corner = (u > s * 0.62) * (v > s * 0.62) * (frame < s * 0.78)
    c.over(corner * ramp(np.hypot(u - s * 0.70, v - s * 0.70), 0.0125, 0.0105), '#d8b46a', 0.3, 1.0, 0.004)
    c.over(
        corner * ramp(np.abs((u - v) * 0.7), 0.0030, 0.0015) * (np.hypot(u - s * 0.70, v - s * 0.70) < 0.009),
        '#3b2c12',
        height=-0.003,
    )
    bar = (
        ramp(np.abs(frame - s * 0.865), 0.0075, 0.0055) * ramp(np.minimum(u, v), s * 0.56, s * 0.545) * (deep > s * 0.9)
    )
    seg = ramp(np.abs(((np.minimum(u, v) / (s * 0.07)) % 1) - 0.5), 0.46, 0.40)
    c.over(bar, '#120a08', 0.4)
    c.over(bar * seg, glow='#ff9a3c')
    scratch = noise(c.P @ rot((1, 1, 0.3), 40) * [4, 60, 60], 1.0, 2, 82)
    c.over(0.25 * ramp(scratch, 0.72, 0.85), '#6d7288')
    c.color = np.clip(c.color * (0.80 + 0.35 * ramp(c.N[:, 1], -0.6, 0.9))[:, None], 0, 1)


def speaker_paint(c):
    r = np.hypot(c.x, c.z) / CONE
    c.fill('#1d1f27', rough=0.7, vary=0.04)
    c.over(ramp(r, 0.99, 1.01), '#b98f4c', 0.30, 1.0)
    bolt = np.abs(((c.a / 45) % 1) - 0.5) * 2 * math.pi / 8 * r
    c.over(ramp(np.hypot(bolt, r - 1.055), 0.024, 0.018), '#4a3517', 0.4, 1.0, 0.0015)
    c.over(c.band(r, 0.945, 0.985, 0.006), glow='#ff8a2e')
    cone = ramp(r, 0.80, 0.785) * ramp(r, 0.35, 0.365)
    c.over(cone, '#3d3a44', 0.85)
    c.over(cone * (0.5 + 0.5 * np.sin(r * 95)) * 0.35, '#17161c', height=0.0008 * np.sin(r * 95))
    c.over(cone * ramp(r, 0.55, 0.36) * 0.55, '#c4521c')
    c.over(ramp(r, 0.350, 0.340), '#c79a50', 0.22, 1.0)
    c.color = np.clip(c.color * (0.78 + 0.35 * ramp(c.N[:, 1], -0.2, 1.0))[:, None], 0, 1)


# ------------------------------------------------------------------ small things, sizes in studs

CREAM, RED, NAVY, GOLD, TEAL, PLUM, DARK = '#f3e6c8', '#c4423a', '#2b3a67', '#dfa53a', '#2f8f8a', '#6b3350', '#22222c'


def sunny(c, lo=0.72, hi=1.10):
    """Painted light from above: keeps small things readable from far away."""
    c.color = np.clip(c.color * (lo + (hi - lo) * ramp(c.N[:, 1], -0.5, 0.9))[:, None], 0, 1)


def flat(color, rough=0.6, metal=0.0, glow=0):
    def paint(c):
        c.fill(color, rough=rough, metal=metal, vary=0.05, freq=1.5)
        sunny(c)
        if glow:
            c.over(1.0, glow=float(glow))

    return paint


def tent(r=2.6, h=5.2, a=CREAM, b=RED, n=8, sides=10):
    def paint(c):
        c.fill(a, rough=0.7, vary=0.05, freq=1.0)
        s_ = np.sin(np.radians(c.a) * n)
        c.over(ramp(s_, -0.10, 0.10), b)
        c.over(ramp(np.abs(s_), 0.16, 0.02) * 0.5, '#5a3a34')
        y = c.y / h
        c.over(ramp(np.abs(y - 0.40), 0.030, 0.018), GOLD, 0.4)
        c.color = np.clip(
            c.color
            * (0.66 + 0.40 * ramp(y, -0.05, 0.30) * (y < 0.38) + 0.36 * ramp(y, 0.42, 0.85) * (y >= 0.38))[:, None],
            0,
            1,
        )
        door = (c.N[:, 2] > 0.55) * ramp(np.abs(c.x) + 0.35 * c.y, r * 0.42, r * 0.36) * (y < 0.36)
        c.over(door, '#3a1a14')
        c.over(door * ramp(y, 0.30, 0.02) * 0.9, glow='#ffb24a')

    p = [
        (r, -1.0),
        (r, h * 0.38),
        (r * 1.10, h * 0.37),
        (r * 0.98, h * 0.45),
        (r * 0.52, h * 0.64),
        (r * 0.18, h * 0.86),
        (0.05, h),
    ]
    m = lathe(p, sides).painted(paint, crease=35)
    return (
        m
        + tube([(0, h * 0.95, 0), (0, h * 1.22, 0)], 0.06, 3, 2).painted(flat(GOLD))
        + box((0.9, 0.5, 0.05), 0, 1, (0.48, h * 1.17, 0)).painted(flat(b))
    )


def booth(a=CREAM, b=TEAL):
    def paint(c):
        c.fill(b, rough=0.7, vary=0.06, freq=1.0)
        top = ramp(c.y, 1.55, 1.65)
        c.over(top, a)
        c.over(top * ramp(np.sin(c.x * 6.5), -0.1, 0.1), RED)
        win = (np.abs(c.x) < 0.75) * (c.y > 0.62) * (c.y < 1.45) * (c.N[:, 2] > 0.6)
        c.over(win, glow='#ffc264')
        c.over(win * ramp(np.abs(c.x % 0.5 - 0.25), 0.02, 0.05) * 0.0, DARK)
        c.over((np.abs(c.y - 0.55) < 0.06) * (c.N[:, 2] > 0.6), GOLD)
        sunny(c)

    m = box((2.0, 2.6, 1.5), 0, 1, (0, 0.30, 0)).painted(paint)
    roof = Mesh(
        [
            (-1.25, 1.50, 1.25),
            (1.25, 1.50, 1.25),
            (1.1, 2.35, -0.1),
            (-1.1, 2.35, -0.1),
            (-1.2, 1.5, -0.95),
            (1.2, 1.5, -0.95),
        ],
        [(0, 1, 2), (0, 2, 3), (3, 2, 5), (3, 5, 4), (0, 3, 4), (1, 5, 2), (0, 4, 5), (0, 5, 1)],
        np.array([(-1.25, 0), (1.25, 0), (1.1, 1.5), (-1.1, 1.5), (-1.2, 3), (1.2, 3)]),
    )
    return m + roof.painted(paint, crease=20)


def dome_house(r=1.35, a='#e9d3b0', roof=PLUM):
    def paint(c):
        c.fill(a, rough=0.8, vary=0.08, freq=1.2)
        c.over(ramp(c.y, r * 0.86, r * 0.90), roof)
        c.over(ramp(np.abs(c.y - r * 0.86), 0.09, 0.05), GOLD)
        q = np.abs(((c.a / 60 + 0.5) % 1) - 0.5) * 60 / 57.3 * r
        w = ramp(np.hypot(q, (c.y - r * 0.50) * 0.8), 0.24, 0.19)
        c.over(ramp(np.hypot(q, (c.y - r * 0.50) * 0.8), 0.33, 0.28), '#7a5540')
        c.over(w, glow='#ffc264')
        sunny(c, 0.66, 1.12)

    return lathe([(r, -0.9), (r * 1.10, r * 0.84), (r * 0.72, r * 1.42), (0, r * 2.05)], 7).painted(paint, crease=30)


def tree(k=1.0, seed=0, a='#3f7f5c', b='#8dbb6a', trunk='#5d3a2c'):
    def paint(c):
        c.fill(a, rough=0.9, vary=0.2, freq=2.5)
        n = noise(c.P + seed * 7, 2.4, 3, 91)
        c.over(ramp(c.N[:, 1] + 0.9 * (n - 0.5), 0.05, 0.75), b)
        c.over(ramp(n, 0.42, 0.25) * 0.5, '#1f4a40')
        c.color = np.clip(c.color * (0.70 + 0.40 * ramp(c.y, 0.8 * k, 3.0 * k))[:, None], 0, 1)

    m = lathe([(0, 0.70 * k), (1.10 * k, 1.35 * k), (0.72 * k, 2.55 * k), (0, 3.0 * k)], 6)
    m.V[:, 0] += 0.10 * k * np.sin(m.V[:, 1] * 3 + seed)
    return m.painted(paint, crease=80) + tube([(0, -0.8, 0), (0, 1.0 * k, 0)], 0.17 * k, 3, 2, caps='flat').painted(
        flat(trunk, 0.9)
    )


def lamp():
    return tube([(0, -0.6, 0), (0, 2.6, 0)], 0.07, 3, 2, caps='flat').painted(flat(DARK, 0.5)) + ball(
        0.30, 5, 3, (0, 2.75, 0)
    ).painted(flat('#ffd98a', 0.4, 0, 1))


def tower(h=13.0, a=CREAM, b=RED, roof=NAVY):
    def paint(c):
        y = c.y / h
        c.fill(a, rough=0.5, vary=0.05, freq=0.8)
        c.over(ramp(np.sin(c.y * 1.25 + np.radians(c.a)), -0.06, 0.06) * (y > 0.11) * (y < 0.74), b)
        c.over(ramp(y, 0.105, 0.10), '#7d5b52', 0.8)
        c.over((y > 0.740) * (y < 0.775), GOLD, 0.35)
        room = (y > 0.79) * (y < 0.875)
        c.over(room, DARK)
        c.over(room * ramp(np.abs(((c.a / 45) % 1) - 0.5), 0.40, 0.34), glow='#ffcf73')
        c.over(ramp(y, 0.875, 0.88), roof, 0.35)
        q = np.abs(((c.a / 90 + 0.5) % 1) - 0.5) * 90 / 57.3
        for t in (0.24, 0.40, 0.56):
            c.over(ramp(np.maximum(q * 0.9, np.abs(c.y - t * h) * 0.8), 0.27, 0.22), glow='#ffc264')
        c.color = np.clip(c.color * (0.78 + 0.26 * ramp(y, 0.0, 0.3))[:, None], 0, 1)

    p = [
        (1.75, -1.5),
        (1.75, 0.09 * h),
        (1.25, 0.11 * h),
        (0.80, 0.735 * h),
        (1.35, 0.745 * h),
        (1.35, 0.785 * h),
        (0.80, 0.790 * h),
        (0.80, 0.875 * h),
        (1.10, 0.88 * h),
        (0.30, 0.98 * h),
        (0.06, 1.10 * h),
        (0.03, 1.22 * h),
    ]
    return lathe(p, 10).painted(paint, crease=30)


def wheel(r=6.0, seats=10):
    c0 = np.array([0, r + 1.6, 0])
    ring = lambda k, z, q: tube(
        [c0 + (k * math.cos(a), k * math.sin(a), z) for a in np.radians(np.arange(0, 360, 360 / q))],
        0.13,
        3,
        closed=True,
        up=(0, 0, 1),
        smooth=False,
    )

    def lights(c):
        c.fill(CREAM, rough=0.4)
        a = np.degrees(np.arctan2(c.y - c0[1], c.x))
        c.over(ramp(np.abs(((a / 12) % 1) - 0.5), 0.30, 0.22), glow='#ffbf5a')

    m = (ring(r, 0.45, 20) + ring(r, -0.45, 20)).painted(lights)
    m = m + lathe([(0.55, -0.9), (0.55, 0.9)], 8).turn('x', 90).move(*c0).painted(flat(GOLD, 0.35))
    for i in range(seats):
        a = 2 * math.pi * i / seats
        e = c0 + (math.cos(a) * r, math.sin(a) * r, 0)
        if i % 2 == 0:
            m = m + tube([c0, e], 0.12, 3, 2, caps='flat').painted(flat(CREAM, 0.4))
        m = m + lathe([(0.45, -0.95), (0.66, -0.45), (0, 0.10)], 5).move(*e).painted(
            flat([RED, TEAL, GOLD, NAVY, PLUM][i % 5], 0.5)
        )
    for z in (1.0, -1.0):
        for x in (-1, 1):
            m = m + tube([c0 + (0, 0, z), (x * r * 0.62, -1.0, z * 2.0)], 0.20, 4, 2).painted(flat(NAVY, 0.5))
    return m


def dish(r=2.6):
    def bowl(c):
        c.fill('#d9dde3', rough=0.45, metal=0.0, vary=0.04)
        c.over(ramp(np.abs(((c.a / 30) % 1) - 0.5), 0.46, 0.49) * 0.6, '#7f8794')
        sunny(c)

    b = lathe(
        [(0.35, -0.55), (r * 0.65, 0.10), (r, 0.95), (r * 0.97, 1.00), (r * 0.60, 0.30), (0.05, 0.02)], 12
    ).painted(bowl, crease=40)
    b = (
        b
        + tube([(0, 0, 0), (0, 1.9, 0)], 0.07, 3, 2).painted(flat(DARK))
        + ball(0.22, 6, 4, (0, 1.95, 0)).painted(flat('#ff6a4a', 0.4, 0, 1))
    )
    return b.turn('x', 42).move(0, 3.1, 0) + lathe([(0.75, -1.0), (0.45, 2.7), (0.1, 3.0)], 6).painted(
        flat('#8f97a5', 0.6)
    )


def show():
    """Small open-air stage: floor, arch with lamps, glowing screen, loudspeakers, benches."""
    m = box((7.0, 1.4, 4.4), 0, 1, (0, 0.10, 0)).painted(flat(PLUM, 0.6))

    def wall(c):
        c.fill('#1c1a2c', rough=0.4)
        a = np.arctan2(c.y - 1.3, c.x)
        rr = np.hypot(c.x, c.y - 1.3)
        c.over((np.sin(a * 14) > 0) * (c.N[:, 2] > 0.5), '#7a2f5a')
        c.over(ramp(np.abs(rr - 1.55), 0.16, 0.08) * (c.N[:, 2] > 0.5), glow='#ffb24a')
        c.over(ramp(rr, 0.80, 0.70) * (c.N[:, 2] > 0.5), glow='#ffe2a0')

    m = m + box((5.6, 3.6, 0.25), 0, 1, (0, 2.6, -1.6)).painted(wall)
    arch = [(math.cos(a) * 3.5, 0.6 + math.sin(a) * 4.6, z) for z in (1.2,) for a in np.linspace(0, math.pi, 9)]
    m = (
        m
        + tube(arch, 0.24, 4, 9, smooth=False).painted(flat(GOLD, 0.35))
        + tube([(x, y, -1.5) for x, y, _ in arch], 0.20, 4, 9, smooth=False).painted(flat(GOLD, 0.35))
    )
    for x in (-3.0, 3.0):
        for i in range(2):
            m = m + box((1.1, 1.15, 0.9), 0, 1, (x * 1.32, 0.45 + i * 1.2, 0.9)).painted(
                lambda c, x=x, i=i: c.fill(DARK).over(
                    ramp(np.hypot(c.x - x * 1.32, c.y - 0.45 - i * 1.2), 0.42, 0.38) * (c.N[:, 2] > 0.5), '#c78a3a'
                )
            )
    for i in range(4):
        m = (
            m
            + box((5.4 + i, 0.28, 0.4), 0, 1, (0, 0.32, 4.2 + i * 1.3)).painted(flat('#c99a5f', 0.8))
            + box((4.6 + i, 1.0, 0.2), 0, 1, (0, -0.25, 4.2 + i * 1.3)).painted(flat('#6b4632', 0.9))
        )
    return m


def village(items, turn_=0):
    """Items [(mesh, x, z, turn, scale)] on a curved patch of the planet, as one mesh. y = 0 is the ground in the middle."""
    m = None
    for q, x, z, deg, k in items:
        u = np.array([x, math.sqrt(R * R - x * x - z * z), z])
        q = q.copy().scale(k).turn('y', deg)
        m = q.place(u - [0, R, 0], u / R, (0, 0, 1)) + m
    return m


def villages():
    g = np.random.default_rng(4)
    trees = [tree(1.0, 0), tree(1.25, 1, '#4b7a4a', '#b9b85c'), tree(0.9, 2, '#b0533c', '#e6975a')]
    T = lambda x, z, k=1.0: (trees[int(g.integers(3))], x, z, g.uniform(0, 360), k * g.uniform(0.8, 1.15))
    lamp_, booth_ = lamp(), booth()
    fair = [
        (tent(3.4, 6.6), 0, 0, 0, 1),
        (tent(1.7, 3.4, CREAM, TEAL, 6, 8), 5.4, 1.6, -20, 1),
        (tent(1.7, 3.4, CREAM, NAVY, 6, 8), -5.2, 2.4, 25, 1),
    ]
    fair += (
        [(booth_, 3.4, 5.6, 200, 1), (booth_, -2.8, 6.4, 170, 1), (booth_, 0.6, 7.2, 180, 1)]
        + [(lamp_, x, z, 0, 1) for x, z in ((2.6, 3.4), (-2.6, 3.6), (0, 4.6))]
        + [T(5.0, -3.4), T(-4.6, -3.6), T(-6.8, -0.6)]
    )
    houses = [dome_house(), dome_house(1.15, '#d9b88f', TEAL), dome_house(1.55, '#efe0c2', RED)]
    town = [
        (houses[i % 3], math.cos(a) * d, math.sin(a) * d, math.degrees(-a) + 90, 1)
        for i, (a, d) in enumerate(
            [(0.2, 3.2), (1.3, 3.6), (2.3, 3.0), (3.4, 3.6), (4.4, 3.2), (5.4, 3.7), (0.8, 6.2), (3.9, 6.0)]
        )
    ]
    town += [(lamp_, 0, 0, 0, 1.3)] + [T(6.2, 0.6), T(-5.6, 3.4), T(-1.0, -6.4), T(2.6, -6.0)]
    camp = [
        (tent(1.3, 2.7, '#e6c48e', PLUM, 4, 6), math.cos(a) * 3.0, math.sin(a) * 3.0, math.degrees(-a) + 90, 1)
        for a in (0.3, 1.5, 2.8, 4.0, 5.2)
    ]
    camp += [(ball((0.55, 0.8, 0.55), 6, 4, (0, 0.5, 0)).painted(flat('#ff9a3c', 0.5, 0, 1)), 0, 0, 0, 1)] + [
        T(5.4, 0.8),
        T(-4.6, 2.8),
    ]
    grove = [
        T(math.cos(a) * d, math.sin(a) * d, 1.15)
        for a, d in [(0.1, 1.0), (1.2, 3.2), (2.0, 5.2), (2.9, 2.6), (3.7, 4.4), (4.6, 2.2), (5.3, 4.6), (6.0, 6.0)]
    ]
    out = dict(Fair=fair, Town=town, Camp=camp, Grove=grove)
    return {k: village(v) for k, v in out.items()} | dict(Tower=tower(), Wheel=wheel(), Dish=dish(), Show=show())


# ------------------------------------------------------------------ clouds, debris, coaster


def cloud(seed):
    """Heap of balls with crisp valleys, flat below; about 1 unit long."""
    g = np.random.default_rng(seed)
    B = []
    for x in np.linspace(-0.36, 0.36, 5):
        r = 0.20 * (1 - 1.1 * abs(x)) + g.uniform(-0.01, 0.03)
        B.append((x + g.uniform(-0.03, 0.03), r * 0.42, g.uniform(-0.05, 0.05), r))
        for _ in range(2):
            a = g.uniform(-0.9, 0.9)
            B.append(
                (x + g.uniform(-0.08, 0.08), r * g.uniform(0.7, 1.0), math.sin(a) * r * 0.9, r * g.uniform(0.45, 0.65))
            )
    s_ = Sculpt(k=0.018)
    for x, y, z, r in B:
        s_.ball((x, y, z), r)
    f = lambda P: smax(s_(P), -0.045 - P[:, 1], 0.05)
    fine = surface(f, (-0.75, -0.2, -0.5), (0.75, 0.6, 0.5), 0.014)

    def paint(c):
        c.detail(d)
        n = c.noise(7, 3, 95)
        k = c.N @ unit([0.25, 0.85, 0.45])
        c.fill('#f7e7da', rough=0.95, vary=0.02)
        c.color = mixc(c.color, '#c58fa6', ramp(k + 0.25 * (n - 0.5), 0.20, -0.55) * 0.9)
        c.color = mixc(c.color, '#fff8ec', ramp(k, 0.55, 0.95) * 0.8)
        c.color = mixc(c.color, '#a06c8f', 0.55 * np.clip(-c.bend / 0.10, 0, 1))

    d = Detail(fine)
    q = reduce(fine, 210)
    q.crease[:] = 180
    return unwrap(q.painted(paint))


def cast(V, F, o, d):
    """First hit of rays o + t d with the triangles -> t (inf = none) and face number."""
    a, e1, e2 = V[F[:, 0]], V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]
    T, I = np.full(len(o), np.inf), np.full(len(o), -1)
    for i in range(len(o)):
        p = np.cross(d[i], e2)
        k = (e1 * p).sum(1)
        k = np.where(np.abs(k) < 1e-12, 1e-12, k)
        s_ = o[i] - a
        u = (s_ * p).sum(1) / k
        q = np.cross(s_, e1)
        v = (q @ d[i]) / k
        t = (e2 * q).sum(1) / k
        t = np.where((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5), t, np.inf)
        I[i] = t.argmin()
        T[i] = t[I[i]]
    return T, I


def track(points, V, F, color=RED, n=112, seed=0):
    """Closed coaster track: rails, spine, ties, posts down to the ground. Returns mesh and at(q) -> place, up, forward."""
    Q = np.array([way(a, b) * h for a, b, h in points])
    P = curve(Q, n, True)
    T_ = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    step = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).mean()
    bend_ = (np.roll(P, -1, 0) + np.roll(P, 1, 0) - 2 * P) / step**2
    for _ in range(3):
        bend_ = (np.roll(bend_, 1, 0) + 2 * bend_ + np.roll(bend_, -1, 0)) / 4
    U = unit(unit(P) + 0.42 * bend_)
    U = unit(U - T_ * (U * T_).sum(1)[:, None])
    S_ = np.cross(U, T_)
    w = 0.85 / R
    rail = lambda o: tube(P + S_ * o, 0.17 / R, 3, closed=True, up=U, smooth=False)
    m = (rail(w) + rail(-w)).painted(flat(CREAM, 0.35, 0.0)) + tube(
        P - U * 0.75 / R, 0.30 / R, 4, closed=True, up=U, smooth=False
    ).painted(flat(color, 0.4))
    tie = Mesh(
        [(-1, 0, -0.16), (1, 0, -0.16), (0, -0.9, 0), (-1, 0, 0.16), (1, 0, 0.16)],
        [(0, 3, 4), (0, 4, 1), (0, 1, 2), (3, 2, 4), (0, 2, 3), (1, 4, 2)],
        np.array([(-1, 0), (1, 0), (0, 1), (-1, 0.3), (1, 0.3)]),
    ).painted(flat(NAVY, 0.6), crease=20)
    for i in range(n):
        m = m + tie.copy().scale(1 / R).place(P[i], U[i], T_[i])
    t, k = cast(V, F, P - U * 1.2 / R, -unit(P))
    for i in range(0, n, 2):
        if (
            t[i] < 0.42
            and (unit(P[i]) @ unit(np.cross(V[F[k[i], 1]] - V[F[k[i], 0]], V[F[k[i], 2]] - V[F[k[i], 0]]))) > 0.35
        ):
            a = P[i] - U[i] * 0.9 / R
            b = P[i] - U[i] * 1.2 / R - unit(P[i]) * (t[i] + 0.02)
            m = m + tube([a, b], [0.17 / R, 0.24 / R], 3, 2).painted(flat(NAVY, 0.5))

    def at(studs):
        """Place, up, forward after so many studs along the track."""
        i, f = divmod(studs / R / step, 1)
        i = int(i) % n
        return tuple(A[i] * (1 - f) + A[(i + 1) % n] * f for A in (P, U, T_))

    return m, at


def car(front=False):
    def paint(c):
        c.fill(GOLD if front else TEAL, rough=0.3)
        c.over((c.y > 0.55) * (c.N[:, 1] > 0.5), DARK)
        c.over(ramp(np.abs(c.y - 0.30), 0.10, 0.06), CREAM)
        sunny(c)

    return box((1.5, 0.95, 2.4), 0.22, 1, (0, 0.62, 0)).painted(paint, crease=30)


LOOPS = [  # yaw, pitch, distance from the centre in radii
    [
        (0, -4, 1.36),
        (-26, 10, 1.30),
        (-50, 18, 1.38),
        (-74, 6, 1.24),
        (-96, -14, 1.20),
        (-122, -20, 1.34),
        (-148, -8, 1.52),
        (-172, 10, 1.34),
        (164, 22, 1.22),
        (138, 18, 1.30),
        (112, 26, 1.50),
        (92, 12, 1.32),
        (70, 0, 1.22),
        (48, 6, 1.42),
        (24, -2, 1.46),
    ],
    [
        (20, 80, 1.42),
        (-10, 58, 1.36),
        (-14, 36, 1.12),
        (4, 12, 0.92),
        (12, -14, 1.16),
        (8, -38, 1.34),
        (-4, -62, 1.28),
        (-60, -84, 1.36),
        (178, -64, 1.42),
        (190, -40, 1.24),
        (204, -10, 1.36),
        (196, 18, 1.50),
        (178, 44, 1.26),
        (120, 66, 1.40),
    ],
]
ROADS = []

if __name__ == '__main__':
    full = 'full' in args
    B = stage('platesfine', plates)
    tick(f'plates {sum(q.tris for q, _ in B)}')
    K = stage('cubefine', lambda: surface(case, (-0.31,) * 3, (0.31,) * 3, 0.0075))

    def lighter():
        share = np.array([q.tris for _, q in B]) ** 0.8
        share = share / share.sum() * 14500
        out = []
        for i, ((_, q), n) in enumerate(zip(B, share)):

            def rim(P):  # crater edges and the lip of the cliff keep more triangles
                r, D = polar(P.astype(F32))
                t = np.min([np.abs(crater_t(D, k) - 0.9) for k in range(len(CRATERS))], 0)
                return (
                    1 + 0.9 * (r > 0.93) * ramp(t, 0.35, 0.1) + 0.5 * (r > 0.95) * ramp(np.abs(border(D, i) - 4), 3, 0)
                )

            out.append(reduce(q, int(n), rim))
        return out

    L = stage('plateslight', lighter)
    KL = stage('cubelight', lambda: reduce(K, 1300))
    M = Model('planet')
    if 'props' not in args:
        for i, q in enumerate(L):
            q = q.copy()
            q.crease[:] = 180
            q = unwrap(q.painted(plate_paint(i, Detail(B[i][0]), ROADS)))
            q.V = moved(i, q.V)
            M.add(f'Plate_{i + 1:02d}', q, material='rock', origin=pose(i)[2])
    box_ = unwrap(KL.painted(cube_paint, crease=60))
    one = loudspeaker().painted(speaker_paint, crease=40)
    for q in [box_] + [one.copy().place(ax * CUBE, ax, np.roll(ax, 1)) for ax in SIX]:
        q.V = q.V @ TILT.T
        M.add('SoundCube', q, material='cube')

    # the ground as it lies now, for everything that stands on it
    V = np.vstack([moved(i, q.V) for i, q in enumerate(L)])
    F = np.vstack([q.F + o for q, o in zip(L, np.cumsum([0] + [len(q.V) for q in L]))])
    lib = villages()
    for k, q in lib.items():
        M.add(k, q.scale(1 / R), material='props', placed=False)
    for i in range(3):
        M.add(f'Cloud{i + 1}', cloud(i + 3), material='props', placed=False)

    g = np.random.default_rng(12)
    D = sphere_dirs(2600)[g.permutation(2600)].astype(F32)
    edge = np.stack([border(D, i) for i in range(len(C))])
    who, margin = edge.argmax(0), edge.max(0)
    level = 1 + height(D)
    lake = np.min([np.where(crater_t(D, i) < 1.25, 0, 1) for i in range(len(CRATERS))], 0)
    used = []

    def free(j, r, need=1.0):
        """Is a round spot of radius r (radii) around direction j on firm, even ground and still empty?"""
        if margin[j] < math.degrees(r) * need + 2.0 or not lake[j]:
            return False
        if any(math.acos(np.clip(D[j] @ q, -1, 1)) < r + s_ + 0.01 for q, s_ in used):
            return False
        a = np.linspace(0, 2 * math.pi, 7)[:-1]
        e = _frame(D[j])
        ring = unit(D[j] + r * 0.8 * (np.cos(a)[:, None] * e[0] + np.sin(a)[:, None] * e[2])).astype(F32)
        h = np.r_[1 + height(ring), level[j]]
        return np.ptp(h) < 0.030

    def put(kind, count, r, scale=(1, 1), sink=0.004, need=1.0):
        n = 0
        for j in range(len(D)):
            if n == count:
                break
            if not free(j, r, need):
                continue
            used.append((D[j].astype(float), r))
            i = int(who[j])
            m, A, b = pose(i)
            u = unit(D[j] @ A)
            e = _frame(D[j])
            a = g.uniform(0, 2 * math.pi)
            M.copy_of(
                f'{kind}_{n + 1}',
                kind,
                (D[j] * (level[j] - sink) - m) @ A + b,
                u,
                (e[0] * math.cos(a) + e[2] * math.sin(a)) @ A,
                g.uniform(*scale) * SEEDS[i][4],
            )
            n += 1
        print(kind, n, 'of', count)

    put('Fair', 7, 0.130, (1.2, 1.4))
    put('Show', 3, 0.120, (1.35, 1.35))
    put('Town', 9, 0.120, (1.2, 1.4))
    put('Wheel', 4, 0.085, (1.3, 1.5))
    put('Tower', 9, 0.040, (1.0, 1.5), 0.012, 0.6)
    put('Dish', 5, 0.055, (1.2, 1.6))
    put('Camp', 7, 0.090, (1.2, 1.4))
    put('Grove', 18, 0.090, (1.1, 1.35))
    # clouds hang on the broken edges
    n = 0
    spots = []
    for j in np.nonzero((margin > 0.3) & (margin < 3.2))[0]:
        if n == 34:
            break
        i = int(who[j])
        m, A, b = pose(i)
        x = (D[j] * (level[j] + 0.012) - m) @ A + b
        if any(np.linalg.norm(x - q) < 0.28 for q in spots):
            continue
        spots.append(x)
        u = unit(D[j] @ A)
        e = _frame(D[j])
        q = D[j] + 0.02 * (
            np.cos(np.linspace(0, 6.28, 13))[:-1, None] * e[0] + np.sin(np.linspace(0, 6.28, 13))[:-1, None] * e[2]
        )
        away = (q.T * border(unit(q).astype(F32), i)).sum(1) - q.sum(0) * border(
            unit(q).astype(F32), i
        ).mean()  # from the edge inwards
        f = np.cross(D[j], away)
        M.copy_of(
            f'Cloud_{n + 1}', f'Cloud{int(g.integers(3)) + 1}', x, u, np.cross(u, unit(f @ A)), g.uniform(0.22, 0.36)
        )
        n += 1
    print('clouds', n)
    for i, pts in enumerate(LOOPS):
        t, at = track(pts, V, F, (RED, TEAL)[i])
        for j in range(3):
            for k in range(4):
                p, u, f = at(j * 190 + 25 + k * 2.75)
                M.copy_of(f'Car_{i + 1}{j + 1}{k + 1}', 'CarFront' if k == 3 else 'Car', p, u, f, 1.0)
        M.add(f'Coaster_{i + 1}', t, material='props')
        print('coaster', t.tris)
    M.add('Car', car().scale(1 / R), material='props', placed=False)
    M.add('CarFront', car(True).scale(1 / R), material='props', placed=False)
    print({k: p['mesh'].tris for k, p in M.parts.items()}, M.tris)
    if 'geo' not in args:
        M.bake(sizes=dict(rock=2048 if full else 1024, props=1024, cube=1024), ao=0.55, ss=1, dirs=32 if full else 14)
        tick(M.report)
    M.resize(R)
    M.save('broken_planet.glb', maps=full)
    tick('saved')
