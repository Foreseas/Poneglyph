"""hair - twisted locks: every lock starts on the scalp, is combed, falls and is pushed out of the head."""

from looks import *
from meshkit import _pchip


def hang(f, p, go, length, r, seg=0.05, gravity=0.42, pull=(0, 0, 0), sink=0.02, lift=0.75, clear=0.92):
    """Points of a strand that starts at p on the surface f(P) = 0, sets off along `go`, bends down and never enters the surface."""

    def grad(p):
        e = 0.1 * seg
        return unit(np.array([f(p + e * k)[0] - f(p - e * k)[0] for k in np.eye(3)]))

    n = grad(p)
    q, pull = [p - n * sink, p + n * r * lift], np.asarray(pull, float)
    for j in range(max(3, int(round(length / seg)))):
        go = unit(go + np.array([0, -gravity * (0.6 + j * 0.25), 0]) + pull)
        x = q[-1] + go * seg
        for _ in range(3):
            w = f(x)[0] - r * clear
            if w < 0:
                x = x - grad(x) * w
        go = unit(x - q[-1])
        q.append(x)
    return np.array(q)


MID = np.array([0, 0.62, -0.03])  # middle of the skull, roots are directions seen from here


def roots(count, spread):
    """Evenly spread directions on the upper part of the head (spread = angle from straight up)."""
    k = np.arange(count) + 0.5
    p = np.arccos(1 - k / count * (1 - math.cos(math.radians(spread))))
    a = np.radians(k * 137.508)
    return np.c_[np.sin(p) * np.sin(a), np.cos(p), np.sin(p) * np.cos(a)]


def locks(
    fn,
    comb,
    count=56,
    spread=70,
    seg=0.050,
    r=0.0275,
    seed=2,
    cuffs=5,
    gravity=0.42,
    sides=5,
    rows=8,
    skip=None,
    bump=0.0,
    metal='#c8963e',
    wild=0.13,
    where=None,
    rise=0.55,
    band=None,
    flat=1.0,
    paint=None,
):
    """fn = figure. comb(d) -> (direction to comb a lock that grows at direction d, length), all in head heights.
    skip(p) -> True leaves out a root at p. bump = the radius goes up and down from row to row, so the outline shows a braid.
    rise = how far a root stands up, band = colour of a small wrap near every tip. where = own root directions instead of the even spread.
    flat below 1 + paint(i) -> paint function turns the twists into strands of loose hair. Returns a list of (name, mesh) in studs."""
    ho, h = fn.head, fn.h
    rng = np.random.default_rng(seed)
    f = lambda P: fn((np.atleast_2d(P) * h + ho).astype(F32)).astype(float) / h

    def grad(p):
        return unit(np.array([f(p + 0.004 * k)[0] - f(p - 0.004 * k)[0] for k in np.eye(3)]))

    out, cuff = [], []
    D = roots(count, spread) if where is None else np.asarray(where, float)
    order = rng.permutation(len(D))
    for i, d in enumerate(D):
        t = np.linspace(0.15, 0.8, 400)
        v = f(MID + d * t[:, None])
        p = MID + d * t[np.argmax(v > 0)]
        if skip and skip(p):
            continue
        n = grad(p)
        dirc, length = comb(d)
        length *= rng.uniform(0.86, 1.14)
        rad = r * rng.uniform(0.90, 1.12)
        go = unit(n * rise + np.asarray(dirc) + rng.normal(0, wild, 3))
        q = hang(f, p, go, length, rad, seg, gravity, np.asarray(dirc) * 0.12)
        L = np.linalg.norm(np.diff(q, axis=0), axis=1).sum() * h
        g = lambda t, rad=rad: (
            rad
            * h
            * (0.80 + 0.35 * min(t * 5, 1) - 0.42 * max(t - 0.55, 0) / 0.45)
            * (1 + 0.05 * math.sin(t * 40) * (bump == 0) + bump * math.cos(math.pi * t * (rows - 1)))
            * (1 - (0.72 if band is None else 0.35) * max((t - 0.86) / 0.14, 0) ** 1.5)
        )
        m = (
            tube(q * h + ho, g, sides=sides, rows=rows, flat=flat, up=tuple(n))
            if flat != 1
            else tube(q * h + ho, g, sides=sides, rows=rows)
        )
        out.append(
            (
                'Hair',
                m.painted(
                    paint(i) if paint else lock_paint(L, 11 / 1.0 * 1.0 / 0.76 * 1.0, seed=i % 5),
                    density=1.0,
                    crease=180,
                    ao=0.8,
                ),
            )
        )
        if band is not None:
            C = curve(q * h + ho, 40)
            T = unit(C[36] - C[34])
            R, w = g(35 / 40) * 1.10, 0.019 * h
            cuff.append(
                (
                    'Hair',
                    lathe([(R * 0.80, -w), (R * 1.10, -w * 0.5), (R * 1.10, w * 0.5), (R * 0.80, w)], 6)
                    .place(C[35], T)
                    .painted(lambda c: c.fill(band, rough=0.6, vary=0.05), density=0.8, crease=180),
                )
            )
        if order[i] < cuffs:
            C = curve(q * h + ho, 40)
            a = int(40 * rng.uniform(0.62, 0.80))
            T = unit(C[a + 1] - C[a - 1])
            R = g(a / 40) * 1.16
            w = 0.024 * h
            ring = lathe(
                [(R * 0.96, -w), (R * 1.06, -w * 0.7), (R * 1.0, 0), (R * 1.06, w * 0.7), (R * 0.96, w)], 10
            ).place(C[a], T)
            cuff.append(('Hair', ring.painted(metal_paint(metal, seed=i % 3), density=1.0, crease=60)))
    return out + cuff


def swept(side=1.0, length=0.20):
    """Everything combed to the front and to one side, shorter at the back. A length above 0.22 hangs over the eyes."""

    def comb(d):
        x, y, z = d
        front = 0.5 + 0.5 * z
        v = np.array([side * 0.45 + x * 0.8, 0.0, 0.30 + 0.65 * z])
        return unit(v) * 0.70, length * (0.85 + 0.30 * front + 0.25 * max(side * x, 0))

    return comb


def parted(x0=0.05, front=0.34, side=0.44, back=0.50):
    """Long thin braids that fall to both sides of a parting at x0 and straight down at the back."""

    def comb(d):
        x, y, z = d
        m = 1.0 if x > x0 else -1.0
        f, b = ramp(z, 0.10, 0.60), ramp(z, -0.10, -0.60)
        v = np.array([m * (0.90 - 0.45 * f - 0.60 * b), -0.10, 0.55 * f - 0.80 * b])
        return unit(v) * 0.75, side + (front - side) * f + (back - side) * b

    return comb


def strands(
    fn,
    comb,
    count=120,
    spread=86,
    r=0.062,
    flat=0.36,
    base='#3b2417',
    light='#7a5236',
    tip=None,
    gravity=0.55,
    rise=0.06,
    rows=7,
    wild=0.02,
    seed=3,
    skip=None,
):
    """Loose hair as wide flat strands that overlap like roof tiles. Combine with skin_paint(hair=1, fade=0) in the same colour,
    so that gaps show hair and not skin. comb = bob(), parted(), swept() or your own. Below about 110 strands the scalp
    shows between them; 120 strands are about 10,000 triangles, and a head may have 20,000 in all."""
    p = lambda i: strand_paint(base, light, tip, seed=i % 6)
    return locks(
        fn,
        comb,
        count=count,
        spread=spread,
        r=r,
        flat=flat,
        sides=6,
        rows=rows,
        cuffs=0,
        gravity=gravity,
        rise=rise,
        wild=wild,
        seed=seed,
        skip=skip,
        paint=p,
    )


def bob(x0=0.06, length=0.52, fringe=0.20):
    """Falls straight down on all sides of a parting at x0, shorter over the forehead. A fringe above 0.22 covers the eyes."""

    def comb(d):
        x, y, z = d
        m = 1.0 if x > x0 else -1.0
        f = ramp(z, 0.35, 0.80)
        v = np.array([m * (0.95 - 0.35 * f), -0.05, 0.75 * z])
        return unit(v) * 0.80, (length + 0.28 * y) * (1 - f) + fringe * f

    return comb


def tied(
    fn,
    at=(0, 0.66, -0.43),
    tail=0.75,
    count=30,
    base='#3b2417',
    light='#7a5236',
    tip=None,
    band='#2b2b30',
    seed=5,
    thick=0.060,
    gravity=0.30,
):
    """Ponytail: hair combed tight to the point `at` (head heights), a band, and a tail of thick tapered strands.

    The strands start as fine points inside the scalp along the hairline and in two rows behind it, so no cut ends show."""
    ho, h = fn.head, fn.h
    f = lambda P: fn((np.atleast_2d(P) * h + ho).astype(F32)).astype(float) / h
    at, rng, out = np.asarray(at, float), np.random.default_rng(seed), []
    ray = np.linspace(0.15, 0.8, 300)
    line = _pchip(
        np.array([0, 0.16, 0.32, 0.48, 0.66, 0.82, 1.0]),
        np.array(
            [
                (0.0, 0.836, 0.335),
                (0.10, 0.828, 0.315),
                (0.19, 0.780, 0.255),
                (0.255, 0.690, 0.175),
                (0.290, 0.580, 0.105),
                (0.288, 0.470, -0.105),
                (0.215, 0.330, -0.205),
            ]
        ),
        np.linspace(0, 1, 200),
    )
    k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    n = max(count // 3, 5)
    starts = []
    for row, back in enumerate((0.0, 0.26, 0.50)):  # hairline, then two rows further back that cover the first ones
        for u in (np.arange(n) + (0.5 if row % 2 else 0.0)) / n:
            p = np.array([np.interp(u, k / k[-1], line[:, j]) for j in range(3)])
            for m in (1, -1):
                if p[0] < 0.01 and m < 0:
                    continue
                starts.append((row, (p * (1 - back) + at * back) * [m, 1, 1]))
    for i, (row, p) in enumerate(starts):
        d = unit(p - MID)
        p = MID + d * (ray[np.argmax(f(MID + d * ray[:, None]) > 0)])
        q = []
        for u in np.linspace(0, 1, 11) ** 1.25:  # along the skull to the band
            x = p * (1 - u) + at * u
            lift = (0.010 + 0.007 * row) * min(u * 5, 1) - 0.016 * (u == 0)
            for _ in range(4):
                g = unit(np.array([f(x + 0.004 * e)[0] - f(x - 0.004 * e)[0] for e in np.eye(3)]))
                w = f(x)[0] - lift
                x = x - g * w * (1 if w < 0 or u < 0.7 else np.interp(u, [0.7, 1], [0.8, 0.0]))
            q.append(x)
        nrm = unit(q[4] - MID)
        g = lambda t: thick * h * np.interp(t, [0, 0.10, 0.30, 0.70, 1], [0.10, 0.62, 1.0, 0.85, 0.42])
        out.append(
            (
                'Hair',
                tube(np.array(q) * h + ho, g, sides=6, rows=9, flat=0.26, up=tuple(nrm)).painted(
                    strand_paint(base, light, None, i % 6), density=0.9, crease=180
                ),
            )
        )
    back = unit((at - MID) * [1, 0.6, 1])
    out.append(
        (
            'Hair',
            lathe(
                [(0.048 * h, -0.034 * h), (0.070 * h, -0.016 * h), (0.070 * h, 0.012 * h), (0.050 * h, 0.028 * h)], 12
            )
            .place((at + back * 0.012) * h + ho, back)
            .painted(lambda c: c.fill(band, rough=0.7), density=0.9, crease=50),
        )
    )
    side = unit(np.cross(back, [0, 1, 0]))
    up = np.cross(side, back)
    for i, a in enumerate(np.r_[0, np.linspace(0, 2 * np.pi, 9)[:-1]]):
        o = (side * math.cos(a) + up * math.sin(a)) * (0 if i == 0 else 1.0)
        p = at + back * 0.004 + o * 0.022
        go = unit(back + o * 0.34 + rng.normal(0, 0.03, 3))
        q = [p]
        L = tail * rng.uniform(0.88, 1.06)
        for j in range(12):
            go = unit(go + np.array([0, -gravity * (0.6 + 0.10 * j), 0]) - o * 0.045)
            x = q[-1] + go * L / 12
            w = f(x)[0] - 0.05
            q.append(x - (unit(x - MID) * w if w < 0 else 0))
        g = lambda t: 0.066 * h * np.interp(t, [0, 0.10, 0.35, 0.65, 0.88, 1], [0.50, 0.90, 1.20, 1.10, 0.62, 0.12])
        out.append(
            (
                'Hair',
                tube(np.array(q) * h + ho, g, sides=6, rows=11, flat=0.60, up=tuple(o if i else up)).painted(
                    strand_paint(base, light, tip, i), density=0.9, crease=180
                ),
            )
        )
    return out
