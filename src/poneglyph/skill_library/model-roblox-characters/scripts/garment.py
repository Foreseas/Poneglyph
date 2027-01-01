"""garment - sews things onto a cloth mesh: pockets, flaps, panels, straps, bands, hems. Shape and paint share one drawing."""

from sculpt import *
from sculpt import _vn


def _sd(u, v, w, h, c):
    """Distance to a rounded rectangle w x h around 0,0 (negative inside)."""
    x, y = np.abs(u) - (w / 2 - c), np.abs(v) - (h / 2 - c)
    return np.hypot(np.maximum(x, 0), np.maximum(y, 0)) + np.minimum(np.maximum(x, y), 0) - c


class Patch:
    """Flat frame lying on a mesh. at + look: a line that hits the wanted spot from outside (look points out of the body)."""

    def __init__(s, m, at, look, r=0.10, up=(0, 1, 0), turn=0, reach=0.35):
        at, look = np.asarray(at, float), unit(np.asarray(look, float))
        n = _vn(m.V, m.F)
        d = m.V - at
        t = d @ look
        ok = (np.linalg.norm(d - t[:, None] * look, axis=1) < r) & (n @ look > 0.2)
        ok &= t > t[ok].max() - 2.5 * r
        s.n = unit(look + unit(n[ok].mean(0)))
        s.o = at + look * np.median(t[ok])
        s.v = unit(np.asarray(up, float) - s.n * (s.n @ np.asarray(up, float)))
        if turn:
            s.v = rot(s.n, turn) @ s.v
        s.u = np.cross(s.v, s.n)
        s.reach = reach

    def uvw(s, P):
        d = P - s.o
        return d @ s.u, d @ s.v, d @ s.n


class Pocket:
    """w x h with rounded corners. lift = how far it stands out, edge = width of its side wall, flap = height of the lid."""

    def __init__(
        s, patch, w, h, lift=0.03, edge=0.02, corner=0.03, flap=0, over=0.012, point=0.0, pleat=0, fill=0.5, keep=0.35
    ):
        s.p, s.w, s.h, s.lift, s.edge, s.corner = patch, w, h, lift, edge, corner
        s.flap, s.over, s.point, s.pleat, s.fill, s.keep = flap, over, point, pleat, fill, keep

    def body(s, u, v):
        return _sd(u, v, s.w, s.h, s.corner)

    def lid(s, u, v):
        if not s.flap:
            return np.full(len(u), 9.0)
        top = s.h / 2 + s.over
        low = s.h / 2 - s.flap - s.point * (1 - np.clip(np.abs(u) / (s.w / 2), 0, 1))
        c, H = (top + low) / 2, top - low
        return _sd(u, v - c, s.w + 2 * s.over, H, np.minimum(s.corner * 0.8, 0.45 * np.min(H)))

    def height(s, u, v):
        a = -s.body(u, v)
        up = ramp(a, -0.15 * s.edge, s.edge)
        bulge = 1 - s.fill * np.clip(0.5 + v / s.h, 0, 1) ** 1.5  # full at the bottom, flat at the top
        belly = 1 + 0.25 * s.fill * np.clip(1 - (2 * u / s.w) ** 2, 0, 1)
        z = s.lift * up * bulge * belly
        if s.pleat:
            z = z - 0.35 * s.lift * up * np.exp(-(((np.abs(u) - s.pleat / 2) / (0.35 * s.edge + 1e-9)) ** 2))
        if s.flap:
            f = ramp(-s.lid(u, v), -0.1 * s.edge, 0.7 * s.edge)
            z = np.maximum(z, f * (s.lift * (1 - 0.45 * s.fill) + 0.012)) + f * 0.004
        return z

    def on(s, P, N=None, margin=0.05):
        u, v, w = s.p.uvw(P)
        d = np.minimum(s.body(u, v), s.lid(u, v))
        ok = (d < margin) & (np.abs(w) < s.p.reach)
        if N is not None:
            ok &= N @ s.p.n > -0.1
        return u, v, w, d, ok

    def press(s, m):
        """Push the shape into the mesh: smooth ground under it, wall around it, small gap at its foot."""
        n = _vn(m.V, m.F)
        u, v, w, d, ok = s.on(m.V, n, 0.08)
        ok &= n @ s.p.n > 0.15
        A = lambda u, v: np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 1)
        i = ok & (d < 0.02)
        q, *_ = np.linalg.lstsq(A(u[i], v[i]), w[i], rcond=None)
        g = A(u, v) @ q
        k = ramp(d, 0.35 * s.edge + 0.02, -0.2 * s.edge) * (1 - s.keep)
        z = (
            w
            + (g - w) * k
            + s.height(u, v)
            - 0.10 * s.lift * np.exp(-(((d - 0.35 * s.edge) / (0.45 * s.edge + 1e-9)) ** 2))
        )
        m.V = m.V + ((z - w) * ok)[:, None] * s.p.n
        return m

    def edge_run(s, u, v, w, h):
        """Length along the outline, for stitches."""
        return np.where(np.abs(u) / w > np.abs(v) / h, v, u)


class Ring:
    """Angle and radius around a bent axis: legs, arms, waist. pts = axis points, front = direction of angle 0, 90 = left (+X)."""

    def __init__(s, pts, front=(0, 0, 1)):
        s.p = np.asarray(pts, float)
        s.d = unit(s.p[-1] - s.p[0])
        s.f = unit(np.asarray(front, float) - s.d * (s.d @ np.asarray(front, float)))
        s.l = np.cross(np.where(s.d[1] < 0, -1, 1) * s.d, s.f)
        s.T = (s.p - s.p[0]) @ s.d

    def __call__(s, P):
        """along (studs from the first point), angle in degrees, radius"""
        t = (P - s.p[0]) @ s.d
        c = np.stack([np.interp(t, s.T, s.p[:, k]) for k in range(3)], 1)
        d = P - c
        a, b = d @ s.f, d @ s.l
        return t, np.degrees(np.arctan2(b, a)), np.hypot(a, b)


def strap(m, ring, at, width, lift=0.012, soft=0.008, where=None, tilt=0.0, order=4, keep=0.1):
    """A band around a leg or the waist: smooth line around the body, raised by lift. tilt = studs higher at the back."""
    t, a, r = ring(m.V)
    q = np.radians(a)
    d = np.abs(t - at - tilt * np.cos(q))
    ok = d < width / 2 + 3 * soft
    if where is not None:
        ok &= where(m.V)
    A = lambda q: np.stack([np.cos(k * q) for k in range(order + 1)] + [np.sin(k * q) for k in range(1, order + 1)], 1)
    x, *_ = np.linalg.lstsq(A(q[ok]), r[ok], rcond=None)
    g = A(q) @ x
    k = ramp(d, width / 2 + soft, width / 2 - soft)
    z = r + ((g - r) * (1 - keep) + lift) * k - 0.4 * lift * np.exp(-(((d - width / 2 - 1.6 * soft) / soft) ** 2))
    c = np.stack([np.interp(t, ring.T, ring.p[:, k]) for k in range(3)], 1)
    m.V = np.where(ok[:, None], c + (m.V - c) * (z / np.maximum(r, 1e-6))[:, None], m.V)
    return m


def folds(m, ring, rows, where=None):
    """Sculpted folds: each one a soft ridge with a furrow below it, running part of the way around the limb.

    rows = (point beside the limb at the height of the fold, angle of its middle, length in degrees, width, height, slope).
    A stylised figure needs few and large ones; placed by hand they sit where a real pair of trousers has them."""
    n = _vn(m.V, m.F)
    t, a, r = ring(m.V)
    z = np.zeros(len(t))
    for p, mid, span, w, h, slope in rows:
        at = ring(np.asarray(p, float)[None])[0][0]
        b = (a - mid + 180) % 360 - 180
        x = t - at - slope * np.radians(b)
        e = np.clip(1 - (b / (span / 2)) ** 2, 0, 1) ** 0.8
        z += h * e * (np.exp(-((x / w) ** 2)) - 0.55 * np.exp(-(((x - 1.55 * w) / (0.8 * w)) ** 2)))
    if where is not None:
        z *= where(m.V)
    m.V = m.V + n * z[:, None]
    return m


def loops(m):
    """Open borders as ordered lists of vertices (in the direction of the triangles beside them). Every list is closed."""
    nxt = {}
    for a, b in np.asarray(open_edges(m.V, m.F)).tolist():
        nxt.setdefault(a, []).append(b)
    out = []
    while nxt:
        run = [next(iter(nxt))]
        at = {run[0]: 0}
        while run[-1] in nxt:
            q = nxt[run[-1]]
            b = q.pop()
            if not q:
                del nxt[run[-1]]
            if b not in at:
                at[b] = len(run)
                run.append(b)
                continue
            i = at[b]  # back at a point of this walk: that is one closed border, where borders touch the rest goes on
            if len(run) - i > 5:
                out.append(np.array(run[i:]))
            for v in run[i + 1 :]:
                del at[v]
            run = run[: i + 1]
    return out


def even_edges(m, rounds=8):
    """Straightens frayed borders."""
    m = m.copy()
    for L in loops(m):
        P = m.V[L]
        for _ in range(rounds):
            P = (np.roll(P, 1, 0) + 2 * P + np.roll(P, -1, 0)) / 4
        m.V[L] = P
    return m


def tidy_edges(m, short):
    """Melts border edges shorter than `short`. A cut and the reduction leave crumbs there that would turn a hem over."""
    mp = np.arange(len(m.V))
    for L in loops(m):
        keep = L[0]
        for b in L[1:]:
            if np.linalg.norm(m.V[b] - m.V[keep]) < short:
                mp[b] = keep
            else:
                keep = b
        if keep != L[0] and np.linalg.norm(m.V[keep] - m.V[L[0]]) < short:
            mp[mp == keep] = L[0]
    F = mp[m.F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    u, inv = np.unique(F, return_inverse=True)
    return Mesh(m.V[u], inv.reshape(-1, 3))


def lining(m, tris, thick=0.04, border=None, gap=0.03):
    """Cheap inner side of a whole garment, for openings one can look into. Points carry t = 1 like the inside of rim().
    border(points) = distance to the open edges: the lining stays `gap` away from them, or it would peep out."""
    if border is not None:
        m = join(split(m, border(m.V) - gap)[1])
    r = reduce(m, tris)
    n = _vn(r.V, r.F)
    return Mesh(r.V - n * thick, r.F[:, ::-1], ta=np.c_[np.ones(len(r.V)), np.zeros(len(r.V))])


def rim(m, thick=0.02, depth=0.08, only=None):
    """Hem and lining: at every opening the cloth turns inward and runs back inside for `depth`, so it has thickness.

    only(centre) -> bool picks the openings. Inside points carry t = 1 for the paint function (lining colour).
    """
    m = tidy_edges(m, 0.6 * thick)
    n = _vn(m.V, m.F)
    even = lambda a, r: a if not r else even((np.roll(a, 1, 0) + 2 * a + np.roll(a, -1, 0)) / 4, r - 1)
    V, F, T, N = [m.V], [m.F], [np.zeros(len(m.V))], len(m.V)
    for L in loops(m):
        if only is not None and not only(m.V[L].mean(0)):
            continue
        P, k = m.V[L], len(L)
        near = np.full(len(m.V), np.inf)
        for q in np.array_split(P, k // 64 + 1):
            near = np.minimum(near, np.linalg.norm(m.V[:, None] - q[None], axis=2).min(1))
        face = m.F[(near[m.F] < depth).all(1) | np.isin(m.F, L).any(1)]
        u, inv = np.unique(face, return_inverse=True)
        inner = np.full(len(m.V), -1)
        inner[u] = N + np.arange(len(u))
        V.append(m.V[u] - n[u] * thick)
        T.append(np.ones(len(u)))
        F.append(inner[face][:, ::-1])
        N += len(u)
        C = even(P, 8)  # a cut leaves very short edges, their direction means nothing
        t = unit(np.roll(C, -2, 0) - np.roll(C, 2, 0))
        o = np.cross(t, unit(even(n[L], 4)))  # out of the garment, along the cloth
        V.append(P - 0.5 * thick * n[L] + 0.4 * thick * o)
        T.append(np.full(k, 0.5))
        mid = N + np.arange(k)
        N += k
        for a, b in ((L, mid), (mid, inner[L])):
            c, d = np.roll(a, -1), np.roll(b, -1)
            F += [np.c_[a, b, d], np.c_[a, d, c]]
    V, T = np.vstack(V), np.concatenate(T)
    return Mesh(V, np.vstack(F), ta=np.c_[T, 0 * T])
