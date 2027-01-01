"""gate - giant inflatable head whose open mouth is a walk-through gate. Unit = height of the head, ground 0, front +Z.

python -B example_inflatable_gate.py [geo] [full] [new | new:<stage> ...]"""

import pickle
import time

from cloth import *
from garment import *
from hair import *
from looks import *
from meshkit import _grid, _grid_uv

t0 = time.time()
args = sys.argv[1:]
E = np.array([0.130, 0.506, 0.212])  # middle of the eyeball
ER = 0.070
U = 6.0  # the cloth solver is tuned for things about 6 units high
BACK = -0.115


def tick(s):
    print(f'{time.time() - t0:6.1f} s', s, flush=True)


def stage(name, make):
    os.makedirs('cache', exist_ok=True)
    p = f'cache/gate_{name}.pkl'
    if os.path.exists(p) and 'new:' + name not in args and 'new' not in args:
        return pickle.load(open(p, 'rb'))
    r = make()
    pickle.dump(r, open(p, 'wb'))
    tick(name)
    return r


def mouth(P, grow=0.0):
    """Distance to the open mouth: an ellipse whose lower end is in the ground."""
    x, y = P[:, 0] / F32(0.148 + grow), (P[:, 1] - F32(0.098)) / F32(0.170 + grow)
    a = np.sqrt(x * x + y * y) + F32(1e-6)
    x, y = x / F32(0.148 + grow), y / F32(0.170 + grow)
    return a * (a - 1) / (np.sqrt(x * x + y * y) + F32(1e-6))


def ribs(z, step=0.052):
    return np.abs(np.sin(np.pi * z / step)) ** 0.8


def turn(P):
    """Angle around the head in degrees: 0 = nose, 90 = ear, 180 = back."""
    return np.degrees(np.arctan2(np.abs(P[:, 0]), P[:, 2] + 0.02))


def hairline(P):
    """> 0 in the hair."""
    return P[:, 1] - np.interp(
        turn(P),
        [0, 25, 45, 58, 68, 78, 88, 100, 112, 125],
        [0.735, 0.742, 0.728, 0.690, 0.630, 0.585, 0.590, 0.610, 0.480, 0.340],
    )


def beardline(P):
    """> 0 in the beard."""
    a = turn(P)
    return (
        np.interp(
            a,
            [0, 22, 34, 46, 58, 68, 78, 88, 100, 112, 125],
            [0.250, 0.262, 0.255, 0.226, 0.232, 0.285, 0.390, 0.590, 0.610, 0.480, 0.340],
        )
        - P[:, 1]
    )


def form():
    s = Sculpt(mirror=True, k=0.05)
    s.slices(
        [  # height, half width, front, back, middle z, power front, power back
            (-0.080, 0.326, 0.236, 0.300, 0, 2.7, 3.0),
            (0.030, 0.340, 0.250, 0.300, 0, 2.6, 3.0),
            (0.120, 0.340, 0.256, 0.300, 0, 2.45, 3.0),
            (0.220, 0.332, 0.258, 0.300, 0, 2.35, 3.0),
            (0.330, 0.328, 0.257, 0.300, 0, 2.25, 3.0),
            (0.430, 0.329, 0.252, 0.300, 0, 2.25, 3.0),
            (0.520, 0.331, 0.256, 0.300, 0, 2.25, 3.0),
            (0.610, 0.334, 0.274, 0.300, 0, 2.25, 3.0),
            (0.700, 0.324, 0.274, 0.300, 0, 2.20, 3.0),
            (0.790, 0.290, 0.250, 0.290, 0, 2.10, 2.8),
            (0.860, 0.235, 0.200, 0.260, 0, 2.05, 2.6),
            (0.910, 0.150, 0.130, 0.180, 0, 2.0, 2.4),
            (0.935, 0.060, 0.060, 0.080, 0, 2.0, 2.2),
        ],
        soft=0.016,
    )
    s.ball((0, 0.740, -0.010), (0.275, 0.262, 0.245), k=0.09)  # crown
    s.plane((0, 0.5, -0.215), (0, 0, -1), k=0.075)  # flat back
    s.push((0.200, 0.392, 0.205), (0.075, 0.060, 0.080), 0.026)  # cheek
    s.push(
        (0.200, 0.300, 0.215), (0.030, 0.075, 0.060), -0.012, axis=(0.45, 1, 0)
    )  # fold from the nose to the corner of the mouth
    s.push((0.130, 0.612, 0.262), (0.090, 0.024, 0.060), 0.020)  # brow
    s.push((0, 0.590, 0.270), (0.026, 0.050, 0.050), -0.006)
    s.ball(E + [0, 0.012, 0.085], (0.092, 0.066, 0.055), k=0.05, op='-')  # hollow of the eye
    s.chain(
        [(0, 0.565, 0.244), (0, 0.505, 0.254), (0, 0.450, 0.280), (0, 0.405, 0.306)],
        [0.030, 0.032, 0.041, 0.052],
        k=0.045,
        n=9,
    )
    s.ball((0, 0.380, 0.312), (0.067, 0.050, 0.058), k=0.045)
    s.ball((0.072, 0.368, 0.278), (0.042, 0.038, 0.050), axis=(0.10, 1, 0.10), k=0.016)
    s.ball((0.039, 0.324, 0.318), (0.022, 0.014, 0.029), axis=(0.25, 1, 0), k=0.012, op='-')
    ear(s, 1.12, (0.338, 0.455, -0.045))
    s.push((0, 0.338, 0.300), (0.014, 0.018, 0.03), -0.006)

    def tunnel(P):
        z = P[:, 2]
        g = -0.012 + 0.012 * (1 - ribs(z) * ramp(z, 0.16, 0.12)) + 0.012 * ramp(z, 0.14, 0.24)
        return mouth(P) - g.astype(F32)

    s.shape(tunnel, (0, 0.1, 0), 0.6, k=0.030, op='-')
    a = np.radians([-52, -30, -5, 20, 45, 65, 80, 90])
    R = np.array([0.044, 0.044, 0.038, 0.034, 0.037, 0.043, 0.046, 0.043])
    q = np.c_[
        np.cos(a) * (0.148 + R * 0.55),
        0.098 + np.sin(a) * (0.170 + R * 0.55),
        np.interp(np.degrees(a), [-52, -5, 45, 90], [0.232, 0.236, 0.262, 0.288]),
    ]
    q[-1, 0] = 0
    s.chain(q, R, k=0.018, n=26)
    return s


def lid_parts(w):
    """Distances to the eyeball, the upper and the lower lid; w = places seen from the middle of the eyeball."""
    a, b = F32(unit([-0.12, 1.0, 0.18])), F32(unit([0.10, 1.0, -0.25]))
    r = np.sqrt((w * w).sum(1))
    return (
        r - F32(ER),
        smax(r - F32(ER + 0.013), F32(0.030) - w @ a, 0.012),
        smax(r - F32(ER + 0.009), w @ b + F32(0.052), 0.012),
    )


def lids(s):
    """Head with eyeballs and lids as chambers of their own."""

    def fn(P):
        d = s(P)
        q = P * F32([1, 1, 1])
        q[:, 0] = np.abs(q[:, 0])
        i = np.abs(q - F32(E)).max(1) < 0.13
        if i.any():
            r, up, lo = lid_parts(q[i] - F32(E))
            d[i] = smin(smin(np.minimum(d[i], r), up, 0.010), lo, 0.012)
        return d.astype(F32)

    return fn


def seams(P):
    """Distance to the nearest seam between two sheets of the skin. The sheets bulge, the seams hold them down."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    a, h, b = turn(P), hairline(P), beardline(P)
    front = z > BACK
    d = np.minimum(np.abs(z - BACK), np.where(front, np.minimum(np.abs(h), np.abs(b)), 1))
    r = np.hypot(x, z + 0.02)
    fan = lambda step, r: np.abs((a / step + 0.5) % 1 - 0.5) * step * np.pi / 180 * r
    d = np.minimum(d, np.where(front & (h > 0), fan(30, r), 1))
    d = np.minimum(d, np.where(front & (b > 0), fan(14, np.maximum(r, 0.2)), 1))
    return np.minimum(d, np.where(front, 1, np.where(x < 0.27, np.abs((x / 0.105 + 0.5) % 1 - 0.5) * 0.105, 1)))


def firm(P):
    """Parts that keep the modelled shape: lips and throat, eyes, nose, ears."""
    q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
    far = lambda c, r: np.linalg.norm((q - c) / r, axis=1)
    k = ramp(mouth(P) - 0.075 * ramp(P[:, 2], 0.0, 0.15), 0.030, 0.012)
    k = np.maximum(k, ramp(far(E, 0.112), 1.45, 0.85))
    k = np.maximum(k, ramp(far([0, 0.40, 0.31], [0.13, 0.12, 0.13]), 1.45, 0.85))
    k = np.maximum(k, ramp(far([0.36, 0.455, -0.045], [0.075, 0.17, 0.12]), 1.25, 0.95))
    return np.maximum(k, ramp(P[:, 1], 0.012, 0.0))


def inflate(f, cell=0.0165, fine=2):
    m = surface(f, (-0.46, -0.04, -0.26), (0.46, 1.04, 0.42), cell)
    m = tidy_edges(join(split(m, m.V[:, 1])[1]), 0.4 * cell)
    m.V = m.V * U
    G = Field(
        lambda P: f(P / F32(U)) * F32(U), np.array([-0.47, -0.03, -0.27]) * U, np.array([0.47, 1.05, 0.43]) * U, 0.045
    )
    to = lambda P: P / U

    def more(P):
        k = ramp(seams(to(P)), 0.002, 0.012) * (1 - firm(to(P))) ** 2
        return np.c_[1 + 0.055 * k, 1 + 0.055 * k]

    cinch = lambda P: np.where((seams(to(P)) < 0.0045) & (firm(to(P)) < 0.5), 0.020, 9.0)
    air = lambda P: 0.0016 * ramp(seams(to(P)), 0.003, 0.014) * (1 - firm(to(P)))
    c = Cloth(m, G, more, lambda P: firm(to(P)), stiff=0.30, seed=3, ripple=0.010, thick=0.012)
    c.run(50, 10, gravity=0.0002, cinch=cinch, blow=air)
    for i in range(fine):
        c.finer().run((30, 10)[i], 8, gravity=0.0002, cinch=cinch, blow=air, damp=(0.95, 0.85)[i])
    r = c.mesh(1)
    r.V = r.V / U
    for _ in range(3):  # the modelled parts come back exactly
        k = firm(r.V)
        i = k > 0.02
        g, d = slope(f, r.V[i], 0.002)
        r.V[i] -= (k[i] * np.clip(d, -0.006, 0.006) / np.maximum((g * g).sum(1), 0.2))[:, None] * g
    print('stretch', c.stretch(), r.tris)
    return r, c.X0 / U


def twisted(path, r, turns, sides=8, rows=22, depth=0.26, two=2):
    """Cord of two strands: the outline itself turns, so the silhouette shows it. The groove always lies on an edge."""
    C = curve(np.asarray(path, float), rows)
    t = np.linspace(0, 1, rows)
    R = np.array([r(q) for q in t]) if callable(r) else np.interp(t, np.linspace(0, 1, np.size(r)), np.atleast_1d(r))
    T = unit(np.gradient(C, axis=0))
    N = np.empty_like(C)
    g = np.eye(3)[np.abs(T[0]).argmin()]
    N[0] = unit(g - T[0] * (g @ T[0]))
    for i in range(1, rows):
        N[i] = unit(N[i - 1] - T[i] * (N[i - 1] @ T[i]))
    B = np.cross(T, N)
    a = np.linspace(-180, 180, sides + 1)
    th = np.radians(a)
    k = 1 - depth * np.abs(np.cos(th * two / 2)) ** 3  # groove at a = 0 and 180
    G = []
    for i in range(rows):
        w = th + 2 * np.pi * turns * t[i]
        G.append(C[i] + (R[i] * k * np.cos(w))[:, None] * N[i] + (R[i] * k * np.sin(w))[:, None] * B[i])
    G = (
        [np.broadcast_to(C[0] - T[0] * R[0] * 0.5, G[0].shape)]
        + G
        + [np.broadcast_to(C[-1] + T[-1] * R[-1] * 0.7, G[0].shape)]
    )
    G = np.array(G)
    return _grid(G, _grid_uv(G, a, False), np.stack(np.broadcast_arrays(np.r_[0, t, 1][:, None], a[None]), -1))


def cords(f):
    """Thick twists: angle around the head, distance from the crown in degrees, length."""
    F = lambda P: f(np.atleast_2d(P).astype(F32)).astype(float)
    out = []
    mid = np.array([0, 0.70, 0.0])
    rng = np.random.default_rng(4)
    plan = [
        (14, 30, 0.25),
        (40, 36, 0.33),
        (62, 30, 0.56),
        (86, 36, 0.62),
        (108, 30, 0.54),
        (30, 12, 0.42),
        (76, 12, 0.66),
        (128, 14, 0.62),
    ]
    for sx in (1, -1):
        for az, pol, L in plan:
            az, pol = np.radians(sx * az + rng.normal(0, 3)), np.radians(pol + rng.normal(0, 2))
            d = np.array([math.sin(pol) * math.sin(az), math.cos(pol), math.sin(pol) * math.cos(az)])
            t = np.linspace(0.1, 0.5, 300)
            p = mid + d * t[np.argmax(F(mid + d * t[:, None]) > 0)]
            o = np.array([math.sin(az), 0, math.cos(az)])
            out.append(
                hang(
                    F,
                    p,
                    unit(d * 0.6 + o * 0.8),
                    L * rng.uniform(0.94, 1.06),
                    0.042,
                    seg=0.045,
                    gravity=0.36,
                    pull=o * 0.03,
                    sink=0.02,
                    lift=0.4,
                    clear=1.02,
                )
            )
    return out


def teeth():
    out = []
    a = np.radians(np.linspace(18, 162, 721))
    q = np.c_[np.cos(a) * 0.134, 0.098 + np.sin(a) * 0.156]
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = 8
    for i in range(n):
        k = np.searchsorted(l, (i + 0.5) / n * l[-1])
        big = 1.06 - 0.20 * abs(i - 3.5) / 3.5
        up = unit([math.cos(a[k]) * 0.8, math.sin(a[k]), 0])
        m = box((l[-1] / n * 1.06, 0.074 * big, 0.040), 0.018, 2)
        out.append(
            (i, m.place([*(q[k] - up[:2] * 0.012), 0.205 - 0.03 * abs(i - 3.5) / 3.5], up, (up[0] * 0.5, 0.05, 1)))
        )
    return out


INK, SKIN, BLUE, CREAM, ORANGE = '#1d1411', '#a0674c', '#27335a', '#efe2c4', '#d9702c'


def gate_paint(fine, skin_, S=1.0):
    """Printed sheets: every colour is a sheet of its own, sewn to the next one with a double row of stitches."""
    only_ear = Sculpt(mirror=True, k=0.05)
    ear(only_ear, 1.12, (0.338, 0.455, -0.045))

    def paint(c):
        c.detail(fine)
        P = c.rest / S
        q = np.c_[np.abs(P[:, 0]), P[:, 1:]]
        x, y, z = q.T
        a, h, b, mo = turn(P), hairline(P), beardline(P), mouth(P.astype(F32)).astype(float)
        e_ = only_ear(c.P.astype(F32) / F32(S))
        E_ = (e_ < 0.012) & (np.abs(c.x) / S > 0.336)
        front = z > BACK
        c.fill(SKIN, rough=0.44, vary=0.03, freq=1.0 / S * 6)
        n1, n2 = noise(P, 9, 3, 1), noise(P, 60, 2, 2)
        blob = lambda p, r: np.exp(-0.5 * (((q - np.asarray(p)) / np.asarray(r)) ** 2).sum(1))
        # face
        g = (
            0.35 * blob((0, 0.665, 0.27), (0.17, 0.045, 0.1))
            + 0.34 * blob((0, 0.42, 0.35), (0.035, 0.09, 0.08))
            + 0.34 * blob((0.205, 0.415, 0.25), (0.07, 0.04, 0.09))
        )
        c.color = mixc(c.color, '#dd9a72', g)
        c.color = mixc(
            c.color,
            '#b8452f',
            0.30 * blob((0, 0.365, 0.36), (0.09, 0.045, 0.07))
            + 0.24 * blob((0.225, 0.345, 0.20), (0.07, 0.05, 0.09))
            + 0.45 * blob((0.37, 0.45, -0.04), (0.05, 0.14, 0.10)),
        )
        sh = (
            0.65 * blob((0.125, 0.578, 0.25), (0.085, 0.022, 0.06))
            + 0.45 * blob((0.062, 0.52, 0.25), (0.020, 0.045, 0.05))
            + 0.40 * blob((0.115, 0.362, 0.27), (0.015, 0.035, 0.05))
        )
        c.color = mixc(c.color, '#55281b', np.clip(sh, 0, 0.75))
        c.color = mixc(c.color, '#120807', np.clip(1.4 * blob((0.039, 0.326, 0.33), (0.016, 0.009, 0.03)), 0, 0.92))
        # hair and beard: dark sheets with printed strands
        st = noise(np.c_[np.sin(np.radians(a)) * 40, np.cos(np.radians(a)) * 40, y * 5], 1.0, 2, 23)
        hair_ = (h > 0) & front & ~E_
        c.color = np.where(hair_[:, None], rgb(INK) * (0.75 + 0.9 * ramp(st, 0.35, 0.85))[:, None], c.color)
        bead = (b > 0) & front & ~E_
        c.color = np.where(bead[:, None], rgb('#211612') * (0.70 + 1.3 * ramp(st, 0.40, 0.90))[:, None], c.color)
        # moustache and brows
        yc = np.interp(x, [0, 0.03, 0.08, 0.13, 0.17, 0.20], [0.336, 0.337, 0.330, 0.308, 0.268, 0.225])
        th = np.interp(x, [0, 0.015, 0.05, 0.11, 0.16, 0.20], [0.004, 0.012, 0.020, 0.018, 0.016, 0.012])
        s2 = noise(np.c_[x * 60 + y * 20, y * 90 - x * 30, z * 10], 1.0, 2, 24)
        m = ramp(np.abs(y - yc) / th + 0.5 * (s2 - 0.5), 1.15, 0.75) * (z > 0.1) * (mo > 0.050)
        yc = np.interp(x, [0.045, 0.085, 0.130, 0.180, 0.235], [0.598, 0.622, 0.634, 0.630, 0.596])
        th = np.interp(x, [0.045, 0.085, 0.130, 0.180, 0.235], [0.0210, 0.0240, 0.0215, 0.0170, 0.0050])
        u, v = x * 0.80 + y * 0.60, -x * 0.60 + y * 0.80
        s3 = noise(np.c_[u * 14, v * 100, 0 * u], 1.0, 2, 25)
        m = np.maximum(
            m,
            ramp(np.abs(y - yc) / th + 0.55 * (s3 - 0.5), 1.12, 0.80)
            * ramp(x, 0.036, 0.052)
            * ramp(x, 0.245, 0.225)
            * (z > 0.1),
        )
        c.color = mixc(c.color, rgb('#1a100d') * (0.75 + 0.9 * ramp(s3, 0.45, 0.9))[:, None], m * (1 - bead) * 0.97)
        # back: blue sheets with a planet
        c.color = np.where((~front & ~E_)[:, None], rgb(BLUE), c.color)
        if (~front).any():
            u, v = 0.5 - P[:, 0] / 0.50, (0.95 - y) / 0.59
            im = emblem()
            on = (z < BACK - 0.012) & ~E_ & (u > 0) & (u < 1) & (v > 0) & (v < 1)
            fx, fy = u.clip(0, 1) * (im.shape[1] - 2), v.clip(0, 1) * (im.shape[0] - 2)
            i, j = fx.astype(int), fy.astype(int)
            fx, fy = (fx - i)[:, None], (fy - j)[:, None]
            px = (im[j, i] * (1 - fx) + im[j, i + 1] * fx) * (1 - fy) + (
                im[j + 1, i] * (1 - fx) + im[j + 1, i + 1] * fx
            ) * fy
            c.color = mixc(c.color, px[:, :3], px[:, 3] * on)
        # mouth
        lip = ramp(mo, 0.0660, 0.0635) * (z > 0.13)
        c.color = mixc(
            c.color,
            mixc(
                np.broadcast_to(rgb('#8c4338'), (c.n, 3)),
                '#d0806c',
                ramp(np.abs(mo - 0.030), 0.030, 0.004) * 0.60 * ramp(y, 0.0, 0.2),
            ),
            lip,
        )
        c.rough = np.where(lip > 0.5, 0.30, c.rough)
        inside = (mo < 0.012) & (z < 0.200)
        c.color = np.where(
            inside[:, None],
            mixc(np.broadcast_to(rgb('#8e2430'), (c.n, 3)), '#3a0c1a', ramp(z, 0.18, -0.22) * 0.75),
            c.color,
        )
        hem = (mo < 0.050) & (z < BACK) & ~inside
        c.color = np.where(hem[:, None], rgb(ORANGE), c.color)
        # eyes
        w = q - E
        r = np.linalg.norm(w, axis=1)
        d0, d1, d2 = lid_parts(w.astype(F32))
        lid = np.minimum(d1, d2) - d0  # > 0 on the eyeball
        eye = (lid > 0) & (r < ER + 0.006) & (skin_(P.astype(F32)) > d0 - 0.001)
        ax = unit([-0.03, -0.02, 1])
        g = np.degrees(np.arccos(np.clip((w / (r[:, None] + 1e-9)) @ ax, -1, 1)))
        t = np.arctan2(w[:, 1], w[:, 0])
        col = np.broadcast_to(rgb('#efe6d6'), (c.n, 3))
        f_ = noise(np.c_[np.cos(t) * 7, np.sin(t) * 7, g * 0.03], 2.0, 2, 3)
        col = mixc(col, rgb('#c7772a') * (0.55 + 0.9 * f_)[:, None], ramp(g, 31.5, 30))
        col = mixc(col, '#2a120a', ramp(np.abs(g - 30.0), 3.0, 1.2))
        col = mixc(col, '#0b0605', ramp(g, 15.5, 14.0))
        col = mixc(col, '#ffffff', ramp(np.linalg.norm(w[:, :2] / ER - [0.17, 0.22], axis=1), 0.085, 0.070))
        col = col * (0.42 + 0.58 * ramp(w[:, 1] / ER, 0.56, 0.12))[:, None]
        c.color = np.where(eye[:, None], col, c.color)
        c.rough = np.where(eye, 0.18, c.rough)
        c.color = mixc(
            c.color, '#2a120c', ramp(np.abs(lid + 0.0010), 0.0030, 0.0012) * (r < ER + 0.016) * (z > 0.1) * 0.90
        )  # edge of the lids
        # light painted in, folds, dirt at the ground
        up = c.fine[:, 1]
        c.color = np.clip(
            c.color * (0.80 + 0.28 * ramp(up, -0.7, 0.9))[:, None] * (0.80 + 0.24 * ramp(y, 0.0, 0.55))[:, None], 0, 1
        )
        c.color = c.color * (0.96 + 0.08 * n1)[:, None]
        ring_ = np.linalg.norm(w / 0.112, axis=1)  # where the firm eye meets the soft cheek
        c.bend = c.bend * (1 - 0.80 * np.exp(-(((ring_ - 1.15) / 0.24) ** 2)))
        cavity(c, 0.62, 0.20, 0.10)
        rip = (
            np.maximum(
                ramp(np.abs((y / 0.021) % 1 - 0.5), 0.45, 0.49),
                ramp(np.abs((a * 0.0055 / 0.021) % 1 - 0.5), 0.45, 0.49),
            )
            * ~eye
        )  # ripstop threads
        c.color = np.clip(c.color * (1 - 0.024 * rip)[:, None], 0, 1)
        c.height += rip * 0.010 * S / 36
        c.color = mixc(c.color, '#6a5a48', ramp(y + 0.03 * (n2 - 0.5), 0.045, 0.0) * 0.55)
        # seams between the sheets
        d = seams(P)
        d = np.where(E_ | (mo < 0.050) | (firm(P) > 0.9), 1, d)
        run = np.where(np.abs(h) < 0.01, a * 0.0055, np.where(np.abs(b) < 0.01, a * 0.0055, y))
        c.over(np.exp(-((d / 0.0016) ** 2)) * 0.75, '#0b0708', height=-0.004 * S / 36)
        k = ramp(np.abs(d - 0.0052), 0.0012, 0.0006)
        light = np.where((c.color.mean(1) < 0.22)[:, None], rgb('#8d7a63'), rgb('#4a2a1e'))
        c.over(k * 0.30, '#0b0708')
        c.color = mixc(c.color, light, k * ramp(np.abs(((run / 0.0085) % 1) - 0.5), 0.36, 0.28) * 0.85)
        c.rough = np.clip(c.rough + 0.10 * (n2 - 0.5), 0.12, 1)
        # light strips in the throat
        v = ramp(ribs(z), 0.30, 0.12) * inside * (z < 0.12)
        c.over(v, '#ff9a3c', glow=0.95)

    return paint


def tongue():
    """Flat inflated mat that leads through the mouth."""
    a = np.linspace(0, np.pi, 15)
    o = np.vstack(
        [
            np.c_[np.cos(a) * 0.092, 0.400 + np.sin(a) * 0.085],
            [[-0.078, 0.20], [-0.084, -0.20]],
            [[0.084, -0.20], [0.078, 0.20]],
        ]
    )
    t = Sculpt(mirror=True, k=0.012).prism(o, (0, 0.004, 0), 0.0075, r=0.007)
    t.push((0, 0.012, 0.15), (0.010, 0.010, 0.40), -0.0055)  # furrow
    t.relief(
        lambda P: F32(0.0035) * np.abs(np.sin(P[:, 2] * F32(np.pi / 0.052))) ** F32(0.7) * (P[:, 1] > 0.004),
        (0, 0.02, 0.15),
        0.42,
    )
    return t


def extras(M, s, f):
    """What an inflatable needs to stand: ropes, ballast, blower; and the mat that invites people in."""
    t = tongue()
    tf = surface(t, (-0.11, -0.02, -0.23), (0.11, 0.03, 0.50), 0.0040)
    td = Detail(tf)

    def mat(c):
        c.detail(td)
        c.fill('#b8464a', rough=0.40, vary=0.04, freq=9)
        n = noise(c.P, 70, 2, 5)
        c.color = mixc(c.color, '#7d2030', ramp(np.abs(c.x), 0.055, 0.092) * 0.6 + np.exp(-((c.x / 0.006) ** 2)) * 0.7)
        c.color = np.clip(c.color * (0.92 + 0.16 * n)[:, None], 0, 1)
        c.height += 0.0010 * ramp(noise(c.P, 160, 1, 6), 0.55, 0.8)
        cavity(c, 0.5, 0.2, 0.10)
        k = np.hypot(np.abs(c.x) - 0.066, (c.z / 0.052 % 1 - 0.5) * 0.052)
        c.over(ramp(k, 0.0062, 0.0055) * (c.N[:, 1] > 0.5), '#3a0f1a')
        c.over(ramp(k, 0.0046, 0.0036) * (c.N[:, 1] > 0.5), '#ffc067', glow=0.95)
        c.color = mixc(c.color, '#6a5a48', ramp(c.y, 0.005, 0.0) * 0.6)

    tl = reduce(tf, 620)
    tl.crease[:] = 180
    M.add('Tongue', unwrap(tl.painted(mat, density=1.6)), material='trim')
    web = lambda c: (
        c.fill('#e0a23a', rough=0.75, vary=0.08, freq=40),
        c.over(ramp(np.abs(c.t * 60 % 1 - 0.5), 0.40, 0.48) * 0.35, '#5a3410'),
    )

    def barrel(c):  # filled with water, holds the ropes
        c.fill('#d8662a', rough=0.45, vary=0.05, freq=30)
        n = noise(c.P, 90, 3, 7)
        c.over(c.band(c.y, 0.034, 0.058, 0.0012), CREAM)
        c.over(
            np.minimum(
                c.band(c.y, 0.037, 0.055, 0.001), ramp(np.abs(((c.a / 45 + c.y / 0.030) % 1) - 0.5), 0.27, 0.23)
            ),
            BLUE,
        )
        c.over(ramp(np.minimum(np.abs(c.y - 0.030), np.abs(c.y - 0.062)), 0.0030, 0.0005) * 0.6, '#5a2410')
        c.color = np.clip(c.color * (0.86 + 0.22 * n)[:, None], 0, 1)
        c.over(ramp(n, 0.62, 0.80) * ramp(c.y, 0.09, 0.0) * 0.35, '#5a4a38')
        c.color = mixc(c.color, '#5a4a38', ramp(c.y, 0.018, 0.0) * 0.65)

    F = lambda P: f(np.atleast_2d(P).astype(F32)).astype(float)
    for sx in (1, -1):
        for y, z, gx, gz in ((0.235, 0.110, 0.560, 0.270), (0.300, -0.075, 0.570, -0.360)):
            t_ = np.linspace(0.60, 0.10, 400)
            p = np.c_[t_ * sx, np.full(400, y), np.full(400, z)]
            p = p[np.argmax(F(p) < 0.010)]
            n = unit([sx, 0.10, 0.35 * np.sign(z)])
            g = np.array([sx * gx, 0.099, gz])
            M.add(
                'Rigging',
                lathe([(0.024, 0.0), (0.024, 0.003), (0.021, 0.0045), (0.0, 0.0045)], 14)
                .place(p, n)
                .painted(
                    lambda c: (
                        c.fill(INK, rough=0.7),
                        c.over(ramp(np.abs(np.hypot(*(c.P - c.P.mean(0)).T[:2]) - 0.019), 0.002, 0.001) * 0.6, CREAM),
                    ),
                    crease=60,
                ),
                material='trim',
            )
            e = p + n * 0.012
            M.add(
                'Rigging',
                tube([e, (e + g) / 2 - [0, 0.012, 0], g], 0.0042, sides=5, rows=7).painted(
                    web, crease=180, density=0.5
                ),
                material='trim',
            )
            b = lathe(
                [
                    (0.040, 0.0),
                    (0.043, 0.004),
                    (0.043, 0.026),
                    (0.040, 0.030),
                    (0.043, 0.034),
                    (0.043, 0.058),
                    (0.040, 0.062),
                    (0.043, 0.066),
                    (0.043, 0.086),
                    (0.037, 0.092),
                    (0.012, 0.093),
                ],
                16,
            )
            M.add(
                'Rigging',
                b.turn('y', 40 * sx * z * 30).move(g[0], 0, g[2]).painted(barrel, crease=50, density=1.0),
                material='trim',
            )
            M.add(
                'Rigging',
                tube(
                    g
                    + np.array([0, 0.004, 0])
                    + 0.010
                    * np.c_[np.cos(np.arange(8) * np.pi / 4), np.sin(np.arange(8) * np.pi / 4), 0 * np.arange(8)],
                    0.0026,
                    sides=4,
                    rows=8,
                    closed=True,
                ).painted(metal_paint('#9a9ca2', '#3a3a40', 0.35), crease=180),
                material='trim',
            )
    # blower: drum with a grille, corrugated duct into the back
    c0 = np.array([0.235, 0.052, -0.400])

    def drum(c):
        c.fill('#27335a', rough=0.45, vary=0.06, freq=20)
        r = np.hypot(c.y - c0[1], c.z - c0[2])
        face = np.abs(c.N[:, 0]) > 0.7
        c.over(face * ramp(r, 0.040, 0.039), '#0c0d12')
        c.over(
            face * ramp(r, 0.040, 0.039) * ramp(np.abs(r / 0.0060 % 1 - 0.5), 0.30, 0.22),
            '#8d929c',
            rough=0.35,
            metal=0.8,
            height=0.002,
        )
        c.over(face * ramp(np.abs(r - 0.043), 0.003, 0.002), ORANGE)

    M.add(
        'Blower',
        lathe([(0.044, -0.030), (0.050, -0.026), (0.050, 0.026), (0.044, 0.030)], 18)
        .turn('z', 90)
        .move(*c0)
        .painted(drum, crease=40, density=1.3),
        material='trim',
    )
    M.add(
        'Blower',
        box((0.066, 0.012, 0.110), 0.003, 1)
        .move(c0[0], 0.006, c0[2])
        .painted(lambda c: c.fill('#1a1c22', rough=0.6), crease=40),
        material='trim',
    )

    def duct(c):
        c.fill(ORANGE, rough=0.55, vary=0.06, freq=20)
        k = np.abs((c.t * 13) % 1 - 0.5) * 2
        c.color = np.clip(c.color * (0.55 + 0.5 * k)[:, None], 0, 1)
        c.height += 0.004 * k

    P = np.array(
        [c0 + [0, 0.012, 0.035], c0 + [0.0, 0.014, 0.085], c0 + [-0.004, 0.010, 0.135], c0 + [-0.006, 0.010, 0.200]]
    )
    M.add(
        'Blower',
        tube(P, lambda t: 0.031 + 0.0035 * abs(((t * 13) % 1) - 0.5) * 2, sides=10, rows=14, caps=None).painted(
            duct, crease=180
        ),
        material='trim',
    )
    for sx in (1, -1):  # studs in the ears
        q = np.c_[sx * np.linspace(0.5, 0.30, 300), np.full(300, 0.345), np.full(300, -0.028)]
        q = q[np.argmax(F(q) < 0.0)]
        M.add(
            'Teeth',
            ball(0.017, 12, 8)
            .move(*(q + [sx * 0.008, 0, 0]))
            .painted(lambda c: (c.fill('#d8a23c', rough=0.22, vary=0.05, freq=20), None)[0], crease=180),
            material='trim',
        )


_EM = []
SIZE = 36.0


def emblem():
    """Ring planet with stars, drawn once."""
    if not _EM:
        def draw(d, k):
            w = 700 * k
            C = np.array([0.5, 0.43]) * w
            r = 0.235 * w
            tilt = math.radians(-20)
            ring = lambda R, a0, a1: [
                (
                    C[0] + R * w * math.cos(t) * math.cos(tilt) - R * w * 0.27 * math.sin(t) * math.sin(tilt),
                    C[1] + R * w * math.cos(t) * math.sin(tilt) + R * w * 0.27 * math.sin(t) * math.cos(tilt),
                )
                for t in np.linspace(math.radians(a0), math.radians(a1), 90)
            ]
            for R, th, col in ((0.44, 0.034, ORANGE), (0.375, 0.020, CREAM)):
                d.line(ring(R, 180, 360), fill=col, width=int(th * w))
            d.ellipse([C[0] - r, C[1] - r, C[0] + r, C[1] + r], fill=CREAM)
            for q0, q1, col in (
                (-0.50, -0.30, '#e8a24a'),
                (-0.12, 0.06, ORANGE),
                (0.24, 0.40, '#e8a24a'),
                (0.62, 0.74, ORANGE),
            ):
                pts = [
                    (
                        C[0] + u * r * math.cos(tilt) - v * r * math.sin(tilt),
                        C[1] + u * r * math.sin(tilt) + v * r * math.cos(tilt),
                    )
                    for v, sg in ((q0, 1), (q1, -1))
                    for u in (sg * np.linspace(-1, 1, 40) * math.sqrt(1 - v * v))
                ]
                d.polygon(pts, fill=col)
            for R, th, col in ((0.44, 0.034, ORANGE), (0.375, 0.020, CREAM)):
                d.line(ring(R, 0, 180), fill=col, width=int(th * w))
            rng = np.random.default_rng(3)
            for i in range(26):
                p, s = rng.random(2) * [w, w * 1.18], w * rng.choice([0.010, 0.016, 0.030], p=[0.5, 0.35, 0.15])
                if np.linalg.norm(p - C) < 0.47 * w:
                    continue
                d.polygon(
                    [
                        (
                            p[0] + s * (1 if j % 2 == 0 else 0.25) * math.cos(j * math.pi / 4),
                            p[1] + s * (1 if j % 2 == 0 else 0.25) * math.sin(j * math.pi / 4),
                        )
                        for j in range(8)
                    ],
                    fill=CREAM,
                )

        _EM.append(np.asarray(picture(700, 826, draw), float) / 255)
    return _EM[0]


if __name__ == '__main__':
    s = form()
    f = lids(s)
    m, rest = stage('gatefine', lambda: inflate(f))
    tick(f'surface {m.tris}')
    M = Model('gate')
    eye_w = lambda P: np.exp(-0.5 * (np.linalg.norm(np.c_[np.abs(P[:, 0]), P[:, 1:]] - E, axis=1) / 0.055) ** 2)
    light = stage(
        'gatelight', lambda: reduce(m, 8500, lambda P: 1 + 0.6 * firm(P) + 1.6 * eye_w(P) - 0.3 * (P[:, 2] < BACK))
    )
    light.crease[:] = 180
    M.add('Head', unwrap(light.painted(gate_paint(Detail(m, rest=rest), s))), material='body')
    for i, q in enumerate(cords(f)):
        L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()

        def cord(c, L=L):
            c.fill(INK, rough=0.42, vary=0.05, freq=9)
            r = np.abs(np.sin(np.radians(c.a) / 1.0))
            w = noise(np.c_[np.cos(np.radians(c.a)) * 2, np.sin(np.radians(c.a)) * 2, c.t * L * 60], 2.0, 2, 30)
            c.color = np.clip(rgb('#2b1d17') * (0.35 + 0.95 * r + 0.55 * r * (w - 0.4))[:, None], 0, 1)
            c.height += 0.004 * (w - 0.5) * np.exp(-((r / 0.5) ** 2))
            c.color = np.clip(c.color * (0.75 + 0.5 * ramp(c.N[:, 1], -0.4, 0.9))[:, None], 0, 1)

        M.add(
            'Cords',
            twisted(q, [0.030, 0.041, 0.042, 0.040, 0.036, 0.027], L / 0.27, rows=19).painted(cord, crease=180),
            material='trim',
        )
        T = unit(q[-1] - q[-3])

        def cap(c):
            c.fill('#cf9a3a', rough=0.30, vary=0.04, freq=9)
            c.color = np.clip(c.color * (0.72 + 0.45 * ramp(c.N[:, 1], -0.6, 0.9))[:, None], 0, 1)
            w = noise(np.c_[np.cos(np.radians(c.a)) * 4, np.sin(np.radians(c.a)) * 4, 0 * c.t], 2.0, 2, 31) - 0.5
            c.height += 0.004 * w * np.exp(-(((c.t - 0.25) / 0.2) ** 2))
            c.over(ramp(np.abs(c.t - 0.25), 0.05, 0.02) * 0.6, '#5a3410', height=-0.002)

        M.add(
            'Cords',
            lathe(
                [(0.024, -0.030), (0.036, -0.022), (0.032, -0.010), (0.037, 0.010), (0.029, 0.030), (0.012, 0.040)], 10
            )
            .place(q[-1] - T * 0.006, T)
            .painted(cap, crease=180),
            material='trim',
        )
    for i, q in teeth():

        def tooth(c, i=i):
            gold = i == 5
            c.fill('#d8a23c' if gold else '#efe6d3', rough=0.22, vary=0.03, freq=12)
            c.color = mixc(
                c.color,
                '#8a4a1c' if gold else '#b59a78',
                ramp(c.t, 0.6, 1.0) * 0 + ramp(np.abs(c.N[:, 2]), 0.8, 0.2) * 0.5,
            )

        M.add('Teeth', q.painted(tooth, crease=180, ao=0.45), material='trim')
    extras(M, s, f)
    print({k: p['mesh'].tris for k, p in M.parts.items()})
    if 'geo' not in args:
        big = 'full' in args
        M.bake(sizes=dict(body=2048 if big else 1024, trim=1024), ao=0.55, ss=1, dirs=32 if big else 14, ground=0.0)
        tick(M.report)
    for p in M.parts.values():
        p['mesh'].V = p['mesh'].V * SIZE
    for x in (1, -1):  # walls beside the mouth, the visible sheets themselves do not collide
        M.collider((0.215 * SIZE, 0.62 * SIZE, 0.44 * SIZE), (x * 0.250 * SIZE, 0.31 * SIZE, 0.015 * SIZE))
    M.collider((0.72 * SIZE, 0.72 * SIZE, 0.44 * SIZE), (0, 0.64 * SIZE, 0.015 * SIZE))
    M.save('inflatable_gate.glb', maps='full' in args)
    tick('saved')
