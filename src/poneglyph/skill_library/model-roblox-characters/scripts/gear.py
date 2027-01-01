"""gear - jewellery and small parts that lie on the body: necklaces, cuffs, beads, rings, buckles."""

from garment import *
from looks import *


def _out(fn, p, e=0.004):
    g = np.stack([fn((p + e * k).astype(F32)) - fn((p - e * k).astype(F32)) for k in np.eye(3)], 1).astype(float)
    return unit(g)


def rope(fn, a, b, length, r, n=48, steps=260, seed=0, start=(0, -0.3, 0.35)):
    """Cord between two points that hangs down and lies on the body (fn = distance). Returns n points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 1, n)[:, None]
    P = a + (b - a) * t + np.asarray(start, float) * np.sin(np.pi * t) * length * 0.4
    old, L = P.copy(), length / (n - 1)
    for i in range(steps):
        v = (P - old) * 0.90
        old = P.copy()
        P = P + v
        P[1:-1, 1] -= 0.0012
        for _ in range(24):
            for k in (0, 1):
                d = P[k + 1 :: 2] - P[k:-1:2][: len(P[k + 1 :: 2])]
                l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                c = d * (1 - L / l) * 0.5
                P[k:-1:2][: len(d)] += c
                P[k + 1 :: 2] -= c
            P[0], P[-1] = a, b
        w = fn(P.astype(F32)).astype(float) - r
        i = w < 0
        if i.any():
            P[i] -= _out(fn, P[i]) * w[i, None]
            old[i] += (P[i] - old[i]) * 0.5
    return P


def necklace(fn, nape, length, r, n=72, steps=220, weight=0.0):
    """Closed cord that hangs around the neck. nape = point behind the neck, weight = pull of a pendant (0.004: clear V)."""
    a = np.asarray(nape, float)
    t = np.linspace(0, 2 * np.pi, n)
    R = length / (2 * np.pi)
    P = np.c_[1.05 * R * np.sin(t), a[1] + 0.10 * R - 0.5 * R * (1 - np.cos(t)) / 2, a[2] + R * (1 - np.cos(t))]
    P[0] = P[-1] = a
    old, L = P.copy(), length / (n - 1)
    pull = 0.0012 + weight * np.exp(-(((np.arange(n) - (n - 1) / 2) / 2.0) ** 2))
    for i in range(steps):
        v = (P - old) * 0.88
        old = P.copy()
        P = P + v
        P[1:-1, 1] -= pull[1:-1]
        for _ in range(30):
            for k in (0, 1):
                d = P[k + 1 :: 2] - P[k:-1:2][: len(P[k + 1 :: 2])]
                l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                c = d * (1 - L / l) * 0.5
                P[k:-1:2][: len(d)] += c
                P[k + 1 :: 2] -= c
            P[0] = P[-1] = a
        w = fn(P.astype(F32)).astype(float) - r
        j = w < 0
        if j.any():
            P[j] -= _out(fn, P[j]) * w[j, None]
            old[j] += (P[j] - old[j]) * 0.6
    P[:, 0] = (P[:, 0] - P[::-1, 0]) / 2  # both sides alike
    P[:, 1:] = (P[:, 1:] + P[::-1, 1:]) / 2
    return P


def link(c, along, up, L, w, r, sides=4, rows=8):
    """One oval chain link."""
    x, y = unit(along), unit(np.asarray(up, float) - unit(along) * (unit(along) @ np.asarray(up, float)))
    a = np.radians(np.arange(rows) * 360 / rows + 180 / rows)
    q = (
        c
        + np.outer(np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.7 * (L / 2 - r), x)
        + np.outer(np.sin(a) * (w / 2 - r), y)
    )
    return tube(q, r, sides=sides, rows=rows, closed=True, smooth=False)


def chain(P, fn, pitch, w, r, paint, **k):
    """Chain links along the points P, every second one turned upright."""
    x = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    n = int(x[-1] / pitch)
    s = (np.arange(n) + 0.5) * x[-1] / n
    C = np.stack([np.interp(s, x, P[:, i]) for i in range(3)], 1)
    T = unit(np.gradient(C, axis=0))
    N = _out(fn, C)
    out = []
    for i in range(n):
        side = np.cross(T[i], N[i])
        up = side if i % 2 == 0 else N[i] * 0.8 + side * 0.6
        out.append(link(C[i], T[i], up, pitch * 1.75, w, r, **k))
    return sum(out[1:], out[0]).painted(paint, crease=70, ao=0.7)


def cuff(fn, ring, t0, t1, thick, sides=16, rows=((0, 0), (0.04, 1), (0.5, 1.0), (0.96, 1), (1, 0)), lift=0.004):
    """Band around a limb that follows its outline. ring = Ring axis, t0..t1 along it, rows = (along, height) of its profile."""
    a = np.radians(np.linspace(-180, 180, sides + 1))
    G = []
    c0 = lambda t: np.array([np.interp(t, ring.T, ring.p[:, k]) for k in range(3)])
    s = np.linspace(0, 0.8, 320)
    for u, h in rows:
        c = c0(t0 + (t1 - t0) * u)
        q = []
        for w in a:
            d = ring.f * math.cos(w) + ring.l * math.sin(w)
            v = fn((c + d * s[:, None]).astype(F32))
            q.append(c + d * (s[np.argmax(v > 0)] + lift + thick * h))
        G.append(q)
    G = np.array(G)
    r = np.linalg.norm(G[:, :-1] - G[:, :-1].mean(1, keepdims=True), axis=2).mean()
    uv = np.stack(
        np.broadcast_arrays(
            np.degrees(a)[None] * np.pi / 180 * r,
            np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))][:, None],
        ),
        -1,
    )
    m = _grid(G, uv, np.stack(np.broadcast_arrays(np.linspace(0, 1, len(G))[:, None], np.degrees(a)[None]), -1))
    n = m.face_normals()
    out = m.V[m.F].mean(1) - c0((t0 + t1) / 2)
    if ((n * out).sum(1)).mean() < 0:
        m.F = m.F[:, ::-1]
    return m


from meshkit import _grid


def finger_ring(fig, finger, joint, at, thick, wide, side=1, sides=9):
    """Ring on a finger: finger 0 index .. 3 little, joint 1..3, at = 0..1 along that bone."""
    pts, rad = fig.hand.fingers[finger]
    p = pts[joint] + (pts[joint + 1] - pts[joint]) * at
    r = (rad[joint] + (rad[joint + 1] - rad[joint]) * at) * fig.L * 1.03
    c = fig.wrist + (p * fig.L) @ fig.R
    d = unit((pts[joint + 1] - pts[joint]) @ fig.R)
    w = wide / 2
    m = lathe([(r, -w), (r + thick, -w * 0.8), (r + thick, w * 0.8), (r, w), (r * 0.97, 0)], sides)
    m = lathe([(r * 0.98, -w), (r + thick * 0.8, -w), (r + thick, 0), (r + thick * 0.8, w), (r * 0.98, w)], sides)
    m = m.place(c, d, fig.R[2])
    return m if side > 0 else m.mirror()


def buckle(c, up, n, w, h, r=0.011):
    """Frame, bar and prong. c = middle, up and n = directions, w x h = outer size."""
    up, n = unit(up), unit(n)
    x = np.cross(up, n)
    a = np.radians(np.arange(16) * 22.5 + 11.25)
    sq = lambda v: np.sign(v) * np.abs(v) ** 0.35
    q = c + np.outer(sq(np.cos(a)) * (w / 2 - r), x) + np.outer(sq(np.sin(a)) * (h / 2 - r), up)
    m = tube(q, r, sides=6, rows=16, closed=True, smooth=False)
    m = m + tube([c - up * h * 0.46 - x * w * 0.14, c + up * h * 0.46 - x * w * 0.14], r * 0.8, sides=5, rows=2)
    return m + tube(
        [c - x * w * 0.16 + n * r * 0.9, c + x * w * 0.12 + n * r * 1.5, c + x * (w * 0.47) + n * r * 1.1],
        r * 0.72,
        sides=5,
        rows=5,
    )


def leather_paint(color='#4a2f20', wear='#a9794e', thread='#d8b98a', ring=None, t0=0.0, t1=1.0, edge=0.012):
    def paint(c):
        c.fill(color, rough=0.58, vary=0.12, freq=6)
        n, g = c.noise(30, 3, 61), c.noise(110, 1, 62)
        c.color = c.color * (0.88 + 0.22 * n)[:, None]
        c.height += (g - 0.5) * 0.0016
        L = abs(t1 - t0)
        d = np.minimum(c.t, 1 - c.t) * L
        c.color = mixc(c.color, wear, ramp(d, edge, 0.0) * ramp(n, 0.35, 0.65) * 0.7)
        a = np.radians(c.a) * 0.13
        s = ramp(np.abs(d - 1.9 * edge), 0.0035, 0.0015)
        c.over(s * 0.4, '#120a06')
        c.over(s * ramp(np.abs(((a / 0.020) % 1) - 0.5), 0.40, 0.30), thread, height=0.002)

    return paint


def bead_paint(colors, n, seed=0):
    def paint(c):
        i = np.floor(c.t * n).astype(int) % n
        P = np.stack([rgb(q) for q in colors])
        rng = np.random.default_rng(seed)
        c.fill('#ffffff', rough=0.35, vary=0.0)
        c.color = P[rng.integers(0, len(colors), n)][i] * (0.85 + 0.3 * c.noise(60, 2, 71))[:, None]
        f = np.abs((c.t * n) % 1 - 0.5) * 2
        c.color = c.color * (1 - 0.75 * ramp(f, 0.80, 1.0))[:, None]

    return paint
