"""outfit - clothes of the test figure: cut, let them fall, sew pockets and straps on."""

from anatomy import *
from cloth import *
from garment import *


def body_grid(bf, H, y0=0.0, y1=0.66, x=0.17, cell=0.035):
    return Field(bf, np.array([-x, y0, -0.13]) * H, np.array([x, y1, 0.13]) * H, cell)


class Trousers:
    """Trousers of any kind. bf = distance to body and shoes together, so the hem falls over the shoe.

    Calm cloth: almost no extra length, folds only where a real pair has them - at the knee and above the shoe.
    Everything else is one smooth form with a few big pockets on it.

    pockets: any of front, back, cargo, pouch. straps: heights of bands around the calf, () for none. wide: extra room in
    shares of the height (0.006 = loose, -0.003 = tight). hem: 0.070 = on the shoe, 0.34 = shorts. layers: two more
    waistbands look out above the trousers (needed when the belly is bare; under a shirt use False)."""

    def __init__(
        s,
        J,
        bf,
        fast=False,
        hem=0.070,
        pockets=('front', 'back', 'cargo', 'pouch'),
        straps=(0.262, 0.232),
        wide=0.0,
        layers=True,
    ):
        H = s.H = J['H'][0]
        s.J, s.kinds, s.straps, s.hem, s.layers, s.wide = J, pockets, tuple(straps), hem, layers, wide
        top = 0.606 if layers else 0.574
        G = body_grid(bf, H)
        S = lambda y, a, b: ramp(y, a * H, b * H)
        s.belt = 0.571  # upper edge of the trousers, above it a second waistband shows

        def ease(P):
            x, y = np.abs(P[:, 0]) / H, P[:, 1]
            e = (
                0.0058
                + 0.0040 * S(y, 0.545, 0.47)
                - 0.0022 * S(y, 0.40, 0.32)
                + 0.0030 * S(y, 0.25, 0.18)
                - 0.0040 * S(y, 0.140, 0.105)
            )
            inner = ramp(x, 0.050, 0.012) * S(
                y, 0.520, 0.480
            )  # little room between the thighs, or the crotch hangs low
            return (e + wide * (1 - inner) - 0.0050 * inner) * H

        leg = Sculpt(
            mirror=True, k=0.02
        )  # below the knee the cut is a plain tube, it must not follow the step of the shoe
        k, a = J['LeftLowerLeg'] / H, J['LeftFoot'] / H
        at = lambda y: k + (a - k) * (y - k[1]) / (a[1] - k[1])
        leg.chain(
            [
                at(0.272) + [0, 0, -0.009],
                at(0.20) + [0, 0, -0.0135],
                at(0.14) + [0, 0, -0.0095],
                at(0.095) + [0, 0, -0.004],
                at(0.060),
            ],  # follows the calf, see anatomy.body
            np.array([0.0345, 0.0355, 0.0325, 0.0325, 0.0330]) + wide,
            k=0.02,
        )

        def fn(P):
            d = bf(P) - F32(ease(P))
            y = P[:, 1] / H
            i = (y < 0.28) & (hem < 0.20)
            if i.any():
                v = leg(P[i] / F32(H)) * F32(H)
                q = ramp(y[i], 0.272, 0.225).astype(F32)
                d[i] = d[i] * (1 - q) + v * q
            return d

        m = surface(fn, np.array([-0.17, 0.02, -0.14]) * H, np.array([0.17, 0.66, 0.14]) * H, 0.062)
        m = split(m, m.V[:, 1] - top * H)[0]
        rise = 0.10 if hem < 0.12 else 0.0  # higher over the instep
        m = join(split(m, m.V[:, 1] - (hem + rise * (m.V[:, 2] / H + 0.016)) * H)[1])
        bump = lambda y, c, w: np.exp(-(((y / H - c) / w) ** 2))

        def more(P):
            y = P[:, 1]
            back = ramp(P[:, 2], 0.03 * H, -0.03 * H)
            along = (
                1.004
                + 0.075 * bump(y, 0.305, 0.022) * (0.45 + 0.55 * back)
                + 0.045 * bump(y, hem + 0.038, 0.018)
                + 0.020 * bump(y, 0.47, 0.025)
            )
            return np.c_[along, np.full(len(y), 1.006)]

        band = lambda P: np.minimum.reduce([np.full(len(P), 9.0)] + [np.abs(P[:, 1] / H - v) for v in s.straps])
        hold = lambda P: np.maximum(S(P[:, 1], 0.560, 0.575), S(P[:, 1], hem + 0.012, hem + 0.002))
        cinch = lambda P: np.where(band(P) < 0.007, 0.045, 9.0)
        c = Cloth(m, G, more, hold, stiff=0.45, seed=3, ripple=0.012)
        c.run(80, 10, cinch=cinch).finer().run(40, 10, cinch=cinch)
        if not fast:
            c.finer().run(12, 8, damp=0.85, cinch=cinch)
        s.stretch = c.stretch()
        calm = lambda P: np.clip(
            0.10
            + 0.50 * bump(P[:, 1], 0.470, 0.030)
            + 0.55 * bump(P[:, 1], 0.305, 0.024)
            + 0.55 * bump(P[:, 1], hem + 0.025, 0.022),
            0,
            1,
        )
        s.sew(c.mesh(3, calm, 40))

    def sew(s, m):
        H, J = s.H, s.J
        side = lambda v: v * np.array([-1, 1, 1])
        s.leg = [
            Ring(
                [p if k else side(p) for p in (J['LeftUpperLeg'] + [0.012 * H, 0, 0], J['LeftLowerLeg'], J['LeftFoot'])]
            )
            for k in (1, 0)
        ]
        s.waist = Ring([(0, 0.52 * H, 0), (0, 0.62 * H, 0)])
        s.pockets = []
        for k, r in zip((1, -1), s.leg):  # knee: rings of cloth, strongest at the back; hem: cloth resting on the shoe
            knee = (
                (0.346, 172, 210, 0.055, 0.016, 0.030),
                (0.325, -150, 220, 0.052, 0.026, -0.035),
                (0.303, 160, 230, 0.050, 0.026, 0.030),
                (0.318, 25, 120, 0.040, 0.012, 0.030),
                (0.296, -20, 130, 0.040, 0.014, -0.030),
            )
            foot = (
                (0.146, 80, 170, 0.055, 0.012, 0.045),
                (0.128, -70, 190, 0.052, 0.020, -0.045),
                (0.108, 50, 220, 0.048, 0.024, 0.045),
                (0.090, -100, 230, 0.042, 0.020, -0.025),
            )
            folds(
                m,
                r,
                [
                    ((k * 0.075 * H, y * H, 0), k * a, b, w, h * 1.0, k * q)
                    for y, a, b, w, h, q in knee + foot
                    if y > s.hem + 0.012 and (s.hem < 0.12 or y > 0.2)
                ],
                where=lambda P, k=k: (k * P[:, 0] > 0) * 1.0,
            )
        # waist: trousers band, softer band of the layer below, rolled edge
        s.bands = (
            (s.belt - 0.0075, 0.075, 0.010, 0.012),
            (0.5865, 0.095, 0.000, 0.014),
            (0.6000, 0.055, 0.022, 0.016),
        )[: 3 if s.layers else 1]
        for y, w, l, soft in s.bands:
            strap(m, s.waist, (y - 0.52) * H, w, l, soft, keep=0.0, order=3, tilt=0.010)
        for k in (1, -1):
            if 'front' in s.kinds:
                p = Patch(m, (k * 0.060 * H, 0.524 * H, 0.02 * H), (k * 0.30, 0, 1), 0.11, turn=2 * k)
                s.pockets.append(Pocket(p, 0.345, 0.335, lift=0.036, edge=0.052, corner=0.060, fill=0.75, keep=0.10))
            if 'back' in s.kinds:
                p = Patch(m, (k * 0.048 * H, 0.524 * H, -0.05 * H), (k * 0.24, 0, -1), 0.11, turn=-2 * k)
                s.pockets.append(
                    Pocket(
                        p,
                        0.310,
                        0.330,
                        lift=0.030,
                        edge=0.046,
                        corner=0.090,
                        flap=0.100,
                        over=0.008,
                        point=0.020,
                        fill=0.6,
                        keep=0.15,
                    )
                )
            if 'cargo' in s.kinds:
                p = Patch(m, (k * 0.05 * H, 0.402 * H, 0.004 * H), (k * 0.97, 0, 0.16), 0.13, turn=-3 * k)
                s.pockets.append(
                    Pocket(
                        p,
                        0.310,
                        0.430,
                        lift=0.115,
                        edge=0.044,
                        corner=0.050,
                        flap=0.150,
                        over=0.020,
                        point=0.0,
                        pleat=0.0,
                        fill=0.30,
                        keep=0.05,
                    )
                )
        if 'pouch' in s.kinds:  # below the knee, only on one leg, held by the two bands
            p = Patch(m, (0.075 * H, 0.250 * H, -0.004 * H), (0.98, 0, 0.10), 0.10)
            s.pockets.append(
                Pocket(
                    p,
                    0.235,
                    0.265,
                    lift=0.085,
                    edge=0.034,
                    corner=0.050,
                    flap=0.095,
                    over=0.010,
                    point=0.030,
                    fill=0.35,
                    keep=0.05,
                )
            )
        for q in s.pockets:
            q.press(m)
        s.strap_at = []
        for k, r in zip((1, -1), s.leg):
            for y in s.straps:
                at = r(np.array([[k * 0.075 * H, y * H, 0]]))[0][0]
                strap(
                    m,
                    r,
                    at,
                    0.068,
                    0.018,
                    0.014,
                    where=lambda P, k=k: k * P[:, 0] > 0,
                    tilt=0.012,
                    keep=0.80 if k > 0 else 0.10,
                    order=5,
                )
                s.strap_at.append((k, at))
        s.fine = m

    def covers(s, P):
        """> 0 where skin lies hidden under this garment and can be left out."""
        y = P[:, 1] / s.H
        belt = (0.584 if s.layers else 0.556) - y
        return np.where(
            np.abs(P[:, 0]) < 0.17 * s.H, np.minimum(belt, y - (-1 if s.hem < 0.12 else s.hem + 0.02)), -1.0
        )

    def outer(s, bf):
        """Distance to the body with this garment on, for the next layer."""
        H = s.H
        return lambda P: (
            bf(P)
            - F32((0.0085 + max(s.wide, 0)) * H)
            * (ramp(P[:, 1] / H, 0.572, 0.556) * (np.abs(P[:, 0]) < 0.17 * H)).astype(F32)
        )


class Top:
    """Shirt, sweater, hoodie or open jacket: one cloth around trunk and arms.

    hem, neck: heights in shares of H. sleeve: 0 = none, 0.30 = T-shirt, 0.97 = to the wrist. loose: room in shares of H
    (0.006 = close, 0.014 = oversized). bands: ribbed cuffs and waistband that gather the cloth. gap: half width of the
    open front (0 = closed). pocket: 'kangaroo', 'chest' or None. hood: a hood lies on the shoulders."""

    def __init__(
        s,
        J,
        bf,
        fast=False,
        hem=0.515,
        neck=0.852,
        sleeve=0.97,
        loose=0.010,
        bands=True,
        gap=0.0,
        pocket=None,
        hood=False,
    ):
        H = s.H = J['H'][0]
        s.J, s.hem, s.neck, s.sleeve, s.loose, s.bands, s.gap, s.hood, s.kind = (
            J,
            hem,
            neck,
            sleeve,
            loose,
            bands,
            gap,
            hood,
            pocket,
        )
        s.arm = Ring([J['LeftUpperArm'], J['LeftLowerArm'], J['LeftHand']])
        s.L = L = s.arm.T[-1]
        lo, hi = np.array([-0.36, hem - 0.03, -0.15]) * H, np.array([0.36, 0.90, 0.15]) * H
        G = Field(bf, lo, hi, 0.040)

        def ease(P):
            t, y, x = s.along(P), P[:, 1] / H, np.abs(P[:, 0]) / H
            trunk = loose * (1 + 0.55 * ramp(y, 0.74, 0.62)) * (0.35 + 0.65 * ramp(y, 0.845, 0.78))
            if bands:  # tight at the waistband, full above it
                trunk = trunk * (0.15 + 0.85 * ramp(y, hem + 0.030, hem + 0.055))
            arm = loose * (
                0.85 + 0.35 * np.exp(-(((t - 0.52) / 0.14) ** 2)) - (0.95 if bands else 0.25) * ramp(t, 0.82, 0.93)
            )
            q = ramp(x, 0.095, 0.130)
            return ((trunk * (1 - q) + arm * q) + 0.0038) * H

        m = surface(lambda P: bf(P) - F32(ease(P)), lo, hi, 0.062)
        m = split(m, s.sleeves(m.V))[0]
        m = split(m, m.V[:, 1] / H - hem)[1]
        m = split(m, s.collar(m.V))[0]
        if gap:
            m = split(m, s.front(m.V))[1]
        m = _biggest(join(m))
        m = reduce(m, int(m.tris * 0.75))
        s.border = Border(m)
        bump = lambda v, c, w: np.exp(-(((v - c) / w) ** 2))
        end = sleeve - (0.10 if bands and sleeve > 0.6 else 0)
        low = hem + (0.030 if bands else 0)

        def wrinkle(P):  # where folds may be: crook of the arm, above the cuff, above the waistband, armpit
            t, y, x = s.along(P), P[:, 1] / H, np.abs(P[:, 0]) / H
            on = ramp(x, 0.11, 0.15)
            v = on * (0.75 * bump(t, 0.53, 0.10) + (0.8 * bump(t, end - 0.04, 0.07) if sleeve > 0.6 else 0))
            v += (1 - on) * (0.8 if bands else 0.3) * bump(y, low + 0.018, 0.022) + 0.45 * bump(x, 0.108, 0.022) * ramp(
                y, 0.80, 0.75
            ) * ramp(y, 0.66, 0.71)
            return np.clip(v, 0, 1)

        def more(P):
            w = wrinkle(P)
            return np.c_[1.004 + 0.085 * w, 1.006 + 0.050 * w]

        def hold(P):
            v = ramp(s.border(P), 0.010 * H, 0.002 * H) * (0.35 if gap else 1.0)
            return np.maximum(v, ramp(s.collar(P), -0.020, -0.004) * 0.7)

        def cinch(P):
            t, y, x = s.along(P), P[:, 1] / H, np.abs(P[:, 0]) / H
            c = np.full(len(P), 9.0)
            if bands:
                c[(x > 0.12) & (t > end) & (sleeve > 0.6)] = 0.0075 * H
                c[(x < 0.13) & (y < low)] = (0.0060 + 0.1 * loose) * H
            return c

        c = Cloth(m, G, more, hold, stiff=0.40, seed=7, ripple=0.010, thick=0.0045 * H)
        c.run(70, 10, gravity=0.00025, cinch=cinch).finer().run(36, 10, gravity=0.00025, cinch=cinch)
        if not fast:
            c.finer().run(10, 8, gravity=0.00025, damp=0.85, cinch=cinch)
        s.stretch = c.stretch()
        s.sew(even_edges(c.mesh(2, lambda P: 0.14 + 0.62 * wrinkle(P), 30), 8), end, low)

    def along(s, P):
        """0 at the shoulder joint, 1 at the wrist, for both arms."""
        return s.arm(np.c_[np.abs(P[:, 0]), P[:, 1:]])[0] / s.L

    def sleeves(s, P):
        """> 0 beyond the end of the sleeves."""
        x = np.abs(P[:, 0]) / s.H
        if s.sleeve <= 0:
            return np.maximum(x - 0.118 - 0.20 * (P[:, 1] / s.H - 0.80), -1)
        return np.where(x > 0.10, (s.along(P) - s.sleeve) * s.L, -1.0)

    def collar(s, P):
        """> 0 above the neckline: lower in front than at the back, and only around the neck, never on the shoulders."""
        x, y, z = P.T / s.H
        return y - s.neck + 0.40 * (z + 0.02) - 1.3 * np.maximum(np.hypot(x, z + 0.020) - 0.050, 0)

    def front(s, P):
        """< 0 in the open strip down the front."""
        return np.where(P[:, 2] > -0.010 * s.H, np.abs(P[:, 0]) / s.H - s.gap, 0.05)

    def sew(s, m, end, low):
        H, J = s.H, s.J
        s.trunk = Ring([(0, 0.50 * H, 0), (0, 0.80 * H, 0)])
        both = [Ring([p * [k, 1, 1] for p in s.arm.p]) for k in (1, -1)]
        s.pockets, s.rib = [], []
        for k, r in zip((1, -1), both):
            if s.sleeve > 0.6:  # folds in the crook of the arm and above the cuff
                rows = [
                    (0.47, 0, 200, 0.050, 0.020, 0.030),
                    (0.55, 20, 210, 0.050, 0.024, -0.030),
                    (0.63, -10, 190, 0.045, 0.016, 0.030),
                    (end - 0.05, 160, 230, 0.040, 0.020, 0.030),
                    (end - 0.12, -30, 200, 0.045, 0.014, -0.030),
                ]
                P = [(r.p[0] + r.d * t * s.L, a, b, w, h, q) for t, a, b, w, h, q in rows]
                folds(m, r, P, where=lambda V, k=k: (k * V[:, 0] > 0.12 * H) * 1.0)
                if s.bands:
                    a, w = (end + s.sleeve) / 2 * s.L, (s.sleeve - end) * s.L
                    strap(m, r, a, w, 0.004, 0.010, where=lambda V, k=k: k * V[:, 0] > 0.12 * H, keep=0.10, order=3)
                    s.rib.append(('arm', a, w))
        if s.bands and not s.gap:
            a, w = ((low + s.hem) / 2 - 0.50) * H, (low - s.hem) * H
            strap(m, s.trunk, a, w, 0.004, 0.012, where=lambda V: np.abs(V[:, 0]) < 0.14 * H, keep=0.10, order=4)
            s.rib.append(('trunk', a, w))
        if s.kind == 'kangaroo':
            p = Patch(m, (0, (low + 0.058) * H, 0.02 * H), (0, 0, 1), 0.14)
            s.pockets.append(Pocket(p, 0.78, 0.50, lift=0.040, edge=0.050, corner=0.100, fill=0.55, keep=0.15))
        elif s.kind == 'chest':
            p = Patch(m, (0.048 * H, 0.745 * H, 0.02 * H), (0.25, 0, 1), 0.10)
            s.pockets.append(Pocket(p, 0.25, 0.27, lift=0.020, edge=0.034, corner=0.040, fill=0.5, keep=0.15))
        for q in s.pockets:
            q.press(m)
        s.fine = m

    def hood_fn(s):
        """The hood as it lies on the shoulders: a thick roll around the neck and a bag behind it. Shares of H."""
        k = Sculpt(mirror=True, k=0.020)
        y = s.neck
        k.chain(
            [
                (0.010, y - 0.030, 0.034),
                (0.034, y - 0.018, 0.030),
                (0.058, y + 0.002, 0.004),
                (0.057, y + 0.012, -0.034),
                (0.034, y + 0.014, -0.068),
                (0, y + 0.014, -0.082),
            ],
            [0.0085, 0.0120, 0.0165, 0.0190, 0.0205, 0.0210],
            k=0.014,
            n=14,
        )
        k.ball((0, y - 0.034, -0.090), (0.062, 0.052, 0.026), axis=(0, 1, 0.20), k=0.026)
        k.ball((0, y + 0.032, -0.058), (0.040, 0.036, 0.030), k=0.016, op='-')
        return in_studs(k, s.H)

    def covers(s, P):
        y, x = P[:, 1] / s.H, np.abs(P[:, 0]) / s.H
        c = np.minimum(y - s.hem - 0.020, -s.collar(P) - 0.030)
        arm = (s.sleeve - 0.10 - s.along(P)) * s.L / s.H
        if s.gap:
            c = np.minimum(c, s.front(P) - 0.030)
        if s.sleeve <= 0:
            c = np.minimum(c, 0.095 - x)
        return np.where(x > 0.125, arm, np.minimum(c, np.maximum(arm, 0.110 - x)))

    def outer(s, bf):
        H, e = s.H, (0.0045 + s.loose) * s.H
        return lambda P: bf(P) - F32(e) * ((P[:, 1] > s.hem * H) & (P[:, 1] < s.neck * H)).astype(F32)


class Border:
    """Distance to the open edges of a garment mesh."""

    def __init__(s, m, only=None):
        """only(points, directions of the edge) -> bool keeps a part of the borders."""
        p = [m.V[L] for L in loops(m)]
        if only is not None:
            p = [q[only(q, unit(np.roll(q, -4, 0) - np.roll(q, 4, 0)))] for q in p]
        s.p = np.vstack(p).astype(F32)

    def __call__(s, P):
        out = np.empty(len(P))
        for i in range(0, len(P), 4000):
            q = P[i : i + 4000].astype(F32)
            d = (q * q).sum(1)[:, None] + (s.p * s.p).sum(1) - 2 * q @ s.p.T
            out[i : i + 4000] = np.sqrt(np.maximum(d.min(1), 0))
        return out


def _biggest(m):
    """The piece with the most faces."""
    p = np.arange(len(m.V))
    while True:
        q = p.copy()
        lo = p[m.F].min(1)
        for k in range(3):
            np.minimum.at(q, m.F[:, k], lo)
        q = q[q]
        if (q == p).all():
            break
        p = q
    c = p[m.F[:, 0]]
    u, n = np.unique(c, return_counts=True)
    return faces(m, c == u[n.argmax()])


if __name__ == '__main__':
    import time

    t0 = time.time()
    H = 5.7
    J = skeleton(H)
    B = body(J)
    bf = lambda P: B(P / F32(H)) * F32(H)
    T = Trousers(J, bf)
    print(f'{time.time() - t0:.1f} s', T.fine.tris, T.stretch)
    m = rim(T.fine, 0.022, 0.10)
    np.savez('tr.npz', V=m.V, F=m.F)
    bm = surface(bf, np.array([-0.17, 0.02, -0.13]) * H, np.array([0.17, 0.70, 0.13]) * H, 0.04)
    bm = split(bm, bm.V[:, 1] - 0.57 * H)[1]
    g = lambda c: c.fill('#b9b9b9')
    Model('t').add('Trousers', m.painted(g, crease=180)).add('Body', bm.painted(g, crease=180)).save(
        'tr.glb', maps=False
    )
