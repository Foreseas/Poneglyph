#!/usr/bin/env python3
"""sculpt - organic modelling on top of meshkit: volumes, fine surfaces, light game meshes, detail transfer.

The way game characters are made, without Blender:
    form  = Sculpt()...                      soft volumes that melt into each other (muscles, faces, hands, shoes)
    fine  = form.mesh(cell)                  dense surface with every detail
    light = reduce(fine, 4000)               few triangles, placed where the shape needs them
    light.detail_from(fine)                  the lost detail comes back as normal map
"""

from meshkit import *
from meshkit import _pchip

F32 = np.float32
DEBUG = False


# ------------------------------------------------------------------ volumes


def _frame(axis, front=(0, 0, 1)):
    """Rows: side, axis, front - an orthonormal frame around a direction."""
    u = unit(axis)
    f = np.asarray(front, float)
    f = f - u * (f @ u)
    if np.linalg.norm(f) < 1e-4:
        f = np.cross(u, [1, 0, 0])
    f = unit(f)
    return np.stack([np.cross(u, f), u, f])


class Sculpt:
    """Signed distance made of soft pieces: negative inside. Pieces melt into each other over `k` studs.

    mirror=True: every piece added is meant for the left side (+X) and appears on both sides.
    """

    def __init__(s, mirror=False, k=0.05):
        s.mirror, s.k, s.items = mirror, k, []

    def _add(s, fn, c, r, k, op):
        s.items.append((fn, np.asarray(c, F32), float(r), F32(s.k if k is None else k), op))
        return s

    def ball(s, c, r, axis=None, front=(0, 0, 1), k=None, op='+'):
        """Ellipsoid. r = radius or (side, along axis, front). axis tilts it."""
        r = np.broadcast_to(np.asarray(r, F32), 3)
        c = np.asarray(c, F32)
        M = None if axis is None else _frame(axis, front).astype(F32)
        m = r.min()

        def fn(P):
            q = P - c
            if M is not None:
                q = q @ M.T
            a = np.sqrt((q * q / (r * r)).sum(1)) + F32(1e-9)
            b = np.sqrt((q * q / (r * r * r * r)).sum(1)) + F32(1e-9)
            return a * (a - 1) / b if m < r.max() * 0.999 else (a - 1) * m

        return s._add(fn, c, r.max(), k, op)

    def limb(s, a, b, ra, rb=None, flat=1.0, front=(0, 0, 1), k=None, op='+'):
        """Round cone from a to b. flat < 1 squeezes it along `front`."""
        a, b = np.asarray(a, F32), np.asarray(b, F32)
        rb = ra if rb is None else rb
        d = b - a
        L = F32(d @ d + 1e-12)
        M = _frame(d, front).astype(F32)
        z = F32(1 / flat)

        def fn(P):
            q = P - a
            h = np.clip(q @ d / L, 0, 1)
            q = q - h[:, None] * d
            if flat != 1:
                f = q @ M[2]
                q = q + ((z - 1) * f)[:, None] * M[2]
            return (np.sqrt((q * q).sum(1)) - (ra + (rb - ra) * h)) * (flat if flat < 1 else 1)

        return s._add(fn, (a + b) / 2, np.linalg.norm(d) / 2 + max(ra, rb) * max(1, flat), k, op)

    def box(s, c, half, r=0.02, axis=None, front=(0, 0, 1), k=None, op='+'):
        c, h = np.asarray(c, F32), np.asarray(half, F32)
        M = None if axis is None else _frame(axis, front).astype(F32)

        def fn(P):
            q = P - c
            if M is not None:
                q = q @ M.T
            q = np.abs(q) - h + F32(r)
            return np.sqrt((np.maximum(q, 0) ** 2).sum(1)) + np.minimum(q.max(1), 0) - F32(r)

        return s._add(fn, c, float(np.linalg.norm(h)), k, op)

    def slices(s, rows, k=None, op='+', soft=0.02):
        """Upright body from a table: (y, half width, front, back, centre z, power front, power back). 2 = ellipse,
        1.5 = pointed like a chin, 3 = boxy. The numbers are met exactly, in between the outline is smooth."""
        T = np.array([(*r[:4], *(r[4:] + (0, 2, 2)[len(r) - 4 :])) for r in rows], float)
        T = T[np.argsort(T[:, 0])]
        y0, y1 = T[0, 0], T[-1, 0]
        q = np.linspace(y0, y1, 513)
        L = _pchip(T[:, 0], T[:, 1:], q)
        if soft:  # no visible rings where the rows of the table sit
            m = int(soft * 512)
            w = np.exp(-0.5 * (np.arange(-2 * m, 2 * m + 1) / m) ** 2)
            E = np.vstack([2 * L[0] - L[2 * m : 0 : -1], L, 2 * L[-1] - L[-2 : -2 * m - 2 : -1]])
            L = np.stack([np.convolve(E[:, k], w / w.sum(), 'valid') for k in range(L.shape[1])], 1)
            L[:, :3] = np.maximum(L[:, :3], 1e-3)
        g = np.abs(np.gradient(L[:, :3] + 0 * q[:, None], q, axis=0)).max(1)
        L = np.c_[L, 1 / np.sqrt(1 + np.minimum(g, 6) ** 2)].astype(F32)
        n = F32(512 / (y1 - y0))

        def fn(P):
            y = np.clip(P[:, 1], y0, y1)
            t = (y - F32(y0)) * n
            i = np.minimum(t.astype(np.int32), 511)
            t = (t - i)[:, None]
            w, f, b, c, pf, pb, g = (L[i] * (1 - t) + L[i + 1] * t).T
            z = P[:, 2] - c
            fr = z > 0
            p = np.where(fr, pf, pb)
            x = np.abs(P[:, 0]) + F32(1e-5)
            o = w * np.clip(1 - p / 2, 0, 0.4)  # powers below 2 would leave a ridge in the middle
            q = np.sqrt(x * x + o * o) - o
            rho = ((q / (np.sqrt(w * w + o * o) - o)) ** p + (np.abs(z) / np.where(fr, f, b)) ** p) ** (1 / p) + F32(
                1e-6
            )
            r = np.sqrt(x * x + z * z)
            d = (r - r / rho) * g
            e = np.abs(P[:, 1] - y)
            return np.where(e > 0, np.sqrt(np.maximum(d, 0) ** 2 + e * e), d)

        c = (0, (y0 + y1) / 2, float(T[:, 4].mean()))
        return s._add(fn, c, math.hypot((y1 - y0) / 2, T[:, 1:4].max() + np.ptp(T[:, 4])), k, op)

    def chain(s, points, r, k=None, op='+', flat=1.0, front=(0, 0, 1), n=None):
        """Tube along several points, r = one radius or one per point, smooth in between. One piece: its joints never bulge.
        n = number of points of a smooth curve through them, for bends that should not show an edge."""
        A = np.asarray(points, F32)
        r = np.broadcast_to(np.asarray(r, float), len(A))
        if n:
            x = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]
            q = _pchip(x, np.c_[A, r], np.linspace(0, x[-1], n))
            A, r = q[:, :3].astype(F32), q[:, 3]
        D = A[1:] - A[:-1]
        L = (D * D).sum(1) + F32(1e-12)
        M = [_frame(d, front)[2].astype(F32) for d in D]
        z = F32(1 / flat)
        n = len(D)
        x = np.r_[0, np.cumsum(np.sqrt(L))]
        R = _pchip(
            x, r[:, None], np.concatenate([x[i] + (x[i + 1] - x[i]) * np.arange(64) / 64 for i in range(n)] + [x[-1:]])
        )[:, 0]
        R = R.astype(F32)

        def fn(P):
            o = None
            for i, (a, d, l, m) in enumerate(zip(A, D, L, M)):
                q = P - a
                h = np.clip(q @ d / l, 0, 1)
                q = q - h[:, None] * d
                if flat != 1:
                    q = q + ((z - 1) * (q @ m))[:, None] * m
                h = h * 64
                g = np.minimum(h.astype(np.int32), 63)
                e = R[i * 64 + g]
                v = np.sqrt((q * q).sum(1)) - (e + (R[i * 64 + g + 1] - e) * (h - g))
                o = v if o is None else np.minimum(o, v)
            return o * F32(min(flat, 1))

        c = (A.min(0) + A.max(0)) / 2
        return s._add(fn, c, float((np.linalg.norm(A - c, axis=1) + r * max(1, flat)).max()), k, op)

    def prism(s, outline, c, half, axis=(0, 1, 0), front=(0, 0, 1), r=0.02, lean=0.0, k=None, op='+'):
        """Plate with any flat outline: soles, signs, badges, blades. outline = points (side, front) of a closed line,
        axis = direction of the thickness (2 x half), r rounds the edges, lean widens the lower side (per stud of height)."""
        A = np.asarray(outline, float)
        c = np.asarray(c, F32)
        M = _frame(axis, front).astype(F32)
        lo, hi = A.min(0), A.max(0)
        pad = 0.25 * (hi - lo).max()
        lo, hi = lo - pad, hi + pad
        n = 160
        g = np.stack(np.meshgrid(*[np.linspace(lo[i], hi[i], n) for i in range(2)], indexing='ij'), -1).reshape(-1, 2)
        B = np.roll(A, -1, 0)
        D, odd = np.full(len(g), np.inf), np.zeros(len(g), bool)
        for a, b in zip(A, B):
            e = b - a
            t = np.clip(((g - a) @ e) / (e @ e + 1e-12), 0, 1)
            D = np.minimum(D, np.linalg.norm(g - a - t[:, None] * e, axis=1))
            up = (a[1] <= g[:, 1]) != (b[1] <= g[:, 1])
            odd ^= up & (g[:, 0] < a[0] + (g[:, 1] - a[1]) * e[0] / (e[1] if e[1] else 1))
        D = np.where(odd, -D, D).reshape(n, n).astype(F32)
        q0, dq = lo.astype(F32), ((hi - lo) / (n - 1)).astype(F32)

        def fn(P):
            q = (P - c) @ M.T
            uv = (q[:, [0, 2]] - q0) / dq
            t = np.clip(uv, 0, n - 1.001)
            i = t.astype(np.int32)
            f = t - i
            a, b = f[:, 0], f[:, 1]
            d = (D[i[:, 0], i[:, 1]] * (1 - a) + D[i[:, 0] + 1, i[:, 1]] * a) * (1 - b) + (
                D[i[:, 0], i[:, 1] + 1] * (1 - a) + D[i[:, 0] + 1, i[:, 1] + 1] * a
            ) * b
            d = d + np.sqrt((((uv - t) * dq) ** 2).sum(1)) + F32(lean) * (q[:, 1] + F32(half)) + F32(r)
            e = np.abs(q[:, 1]) - F32(half) + F32(r)
            return np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(d, e), 0) - F32(r)

        R = math.hypot(np.abs(A).max(), np.abs(A).max())
        return s._add(fn, c, math.hypot(R, half), k, op)

    def plane(s, p, n, k=None):
        """Cuts away everything on the side the normal n points to; k rounds the new edge."""
        p, n = np.asarray(p, F32), unit(n).astype(F32)
        return s._add(lambda P: (P - p) @ n, p, 1e6, k, 'cut')

    def relief(s, fn, c, r, facing=(0, 0, 1)):
        """Raises the surface by fn(P) along `facing`, like drawing a depth map on it: lips, folds, seams, engravings.
        c, r = ball that contains the drawing; only surface that looks toward `facing` should lie in it."""
        return s._add(fn, c, r, 0, 'push')

    def push(s, c, r, amount, axis=None, front=(0, 0, 1)):
        """Soft brush: raises the surface around c by about `amount` (negative = presses it in). Leaves no edges."""
        c, r = np.asarray(c, F32), np.broadcast_to(np.asarray(r, F32), 3)
        M = None if axis is None else _frame(axis, front).astype(F32)

        def fn(P):
            q = P - c
            if M is not None:
                q = q @ M.T
            q = q / r
            return F32(amount) * np.exp(F32(-0.5) * (q * q).sum(1))

        return s._add(fn, c, 3.2 * float(r.max()), 0, 'push')

    def shape(s, fn, c, r, k=None, op='+'):
        """Any distance function of your own; c, r = ball that contains it."""
        return s._add(fn, c, r, k, op)

    def on(s, x, y, off=0.0, start=1.0, toward=(0, 0, -1), z=0.0):
        """Point on the present surface seen from the front at (x, y), raised by off. Features placed with it never sink in.
        toward = direction of view, the line runs through (x, y, z)."""
        d = unit(toward)
        o = np.array([x, y, z], float) - d * start
        t = np.linspace(0, 2 * start, 801)
        v = s(o + d * t[:, None])
        k = np.nonzero(v < 0)[0]
        if not len(k) or not k[0]:
            raise ValueError(f'no surface at ({x}, {y})')
        a, b = v[k[0] - 1], v[k[0]]
        return o + d * (t[k[0] - 1] + (t[1] - t[0]) * a / (a - b) - off)

    def __call__(s, P):
        P = np.asarray(P, F32)
        if not len(P):
            return np.zeros(0, F32)
        if s.mirror:
            P = P * F32([1, 1, 1])
            P[:, 0] = np.abs(P[:, 0])
        lo, hi = P.min(0), P.max(0)
        mid, R = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2
        dc = np.array([np.linalg.norm(mid - c) - r for _, c, r, _, _ in s.items])
        plus = [d for d, it in zip(dc, s.items) if it[4] == '+']
        reach = max(min(plus), 0) + 2 * R  # nothing farther than this can touch the points
        d = None
        for (fn, c, r, k, op), q in zip(s.items, dc):
            if q > (R if op == 'push' else reach + 3 * float(k) + 0.02):
                continue
            v = fn(P)
            if op == 'push':
                d = d - v
                continue
            if op == 'cut':
                h = np.clip(0.5 - 0.5 * (d - v) / k, 0, 1)
                d = d * (1 - h) + v * h + k * h * (1 - h)
                continue
            if d is None:
                d = v if op == '+' else np.full(len(P), 1e3, F32)
                continue
            if op == '+':
                h = np.clip(0.5 + 0.5 * (d - v) / k, 0, 1)
                d = d * (1 - h) + v * h - k * h * (1 - h)
            else:
                h = np.clip(0.5 - 0.5 * (d + v) / k, 0, 1)
                d = d * (1 - h) - v * h + k * h * (1 - h)
        return np.full(len(P), 1e3, F32) if d is None else d


# ------------------------------------------------------------------ distance -> dense mesh


def surface(fn, lo, hi, cell, slack=1.25, project=2):
    """Dense mesh of fn(P) = 0. Only blocks near the surface are evaluated, so small cells stay affordable."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    B = 8
    nb = np.ceil((hi - lo) / (cell * B)).astype(int)
    n = nb * B
    ax = [(lo[k] + cell * np.arange(n[k])).astype(F32) for k in range(3)]
    D = np.empty(n, F32)
    half = cell * B * math.sqrt(3) / 2
    S = 4
    for I in itertools.product(*(range(0, nb[k], S) for k in range(3))):
        J = [np.arange(I[k], min(I[k] + S, nb[k])) for k in range(3)]
        g = np.stack(np.meshgrid(*J, indexing='ij'), -1).reshape(-1, 3)
        d = fn((lo + (g * B + (B - 1) / 2) * cell).astype(F32))
        for q, v in zip(g, d):
            a = q * B
            D[a[0] : a[0] + B, a[1] : a[1] + B, a[2] : a[2] + B] = v
        g = g[np.abs(d) < half * slack + cell]
        if not len(g):
            continue
        o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3)
        for G in np.array_split(g, max(1, len(g) // 24)):
            i = (G[:, None] * B + o).reshape(-1, 3)
            D[i[:, 0], i[:, 1], i[:, 2]] = fn(np.stack([ax[k][i[:, k]] for k in range(3)], 1))
    I = D < 0
    ids, pos, quads, st = [], [], [], np.array([n[1] * n[2], n[2], 1])
    for e in range(3):
        u, v = (e + 1) % 3, (e + 2) % 3
        s0, s1 = [slice(1, -1)] * 3, [slice(1, -1)] * 3
        s0[e], s1[e] = slice(0, -1), slice(1, None)
        i = np.argwhere(I[tuple(s0)] != I[tuple(s1)])
        i[:, u] += 1
        i[:, v] += 1
        E = np.eye(3, dtype=int)[e]
        a, b = D[tuple(i.T)], D[tuple((i + E).T)]
        p = i + (a / (a - b))[:, None] * E
        c = np.stack(
            [
                (i - np.eye(3, dtype=int)[u] * x - np.eye(3, dtype=int)[v] * y) @ st
                for x, y in ((1, 1), (0, 1), (0, 0), (1, 0))
            ],
            1,
        )
        c[a >= 0] = c[a >= 0][:, ::-1]
        quads.append(c)
        pos.append(np.repeat(p, 4, 0))
    Q = np.vstack(quads)
    P = np.vstack(pos)
    _, inv = np.unique(Q.ravel(), return_inverse=True)
    inv = inv.ravel()
    cnt = np.bincount(inv)
    V = np.stack([np.bincount(inv, P[:, k]) / cnt for k in range(3)], 1) * cell + lo
    # every cell gathers the crossings of its own edges, so the vertex sits in the middle of them
    Q = inv.reshape(-1, 4)
    for _ in range(project):
        g, d = slope(fn, V, cell * 0.3)
        V = V - (np.clip(d, -cell, cell) / np.maximum((g * g).sum(1), 0.2))[:, None] * g
    a = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1) <= np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    T = np.where(a[:, None], Q[:, [0, 1, 2, 0, 2, 3]], Q[:, [0, 1, 3, 1, 2, 3]]).reshape(-1, 3)
    return Mesh(V, T)


def slope(fn, V, e):
    """Gradient and value of a distance function at the points V, evaluated in compact groups."""
    o = np.argsort(
        (np.floor(V / (V.max(0) - V.min(0) + 1e-9) * [12, 24, 6]).astype(int) @ [1000, 40, 1]), kind='stable'
    )
    g, d = np.empty((len(V), 3)), np.empty(len(V))
    T = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)  # four samples give slope and value
    for i in np.array_split(o, max(1, len(o) // 4000)):
        v = [fn(V[i] + t * e).astype(float) for t in T]
        g[i] = sum(q[:, None] * t for q, t in zip(v, T)) / (4 * e)
        d[i] = sum(v) / 4
    return g, d


def refine(m, fn, size, rounds=2, bend=12.0):
    """Splits the edges across which the surface turns by more than `bend` degrees until they are `size` long, and puts
    the new points on fn = 0. Gives crisp lids, lips and seams without a fine grid everywhere."""
    V, F = m.V, m.F
    for _ in range(rounds):
        N = len(V)
        n = _vn(V, F)
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        e.sort(1)
        key, inv = np.unique(e[:, 0] * N + e[:, 1], return_inverse=True)
        a, b = key // N, key % N
        ln = np.linalg.norm(V[a] - V[b], axis=1)
        cut = (ln > 1.4 * size) & ((n[a] * n[b]).sum(1) < math.cos(math.radians(bend)))
        if not cut.any():
            break
        id_ = np.full(len(key), -1)
        id_[cut] = N + np.arange(cut.sum())
        new = (V[a[cut]] + V[b[cut]]) / 2
        for _ in range(3):
            g, d = slope(fn, new, float(size) * 0.25)
            new = new - (np.clip(d, -size, size) / np.maximum((g * g).sum(1), 0.2))[:, None] * g
        V = np.vstack([V, new])
        E = id_[inv.ravel()].reshape(3, -1).T
        c = (E >= 0).sum(1)
        T = [F[c == 0]]
        for r in range(3):  # one split edge: r -> r+1
            i = (c == 1) & (E[:, r] >= 0)
            f, x = F[i][:, [r, (r + 1) % 3, (r + 2) % 3]], E[i, r]
            T += [np.c_[f[:, 0], x, f[:, 2]], np.c_[x, f[:, 1], f[:, 2]]]
            i = (c == 2) & (E[:, r] < 0)  # edge r stays whole
            f = F[i][:, [r, (r + 1) % 3, (r + 2) % 3]]
            y, z = E[i, (r + 1) % 3], E[i, (r + 2) % 3]
            T += [np.c_[z, y, f[:, 2]], np.c_[f[:, 0], f[:, 1], y], np.c_[f[:, 0], y, z]]
        i = c == 3
        f, x = F[i], E[i]
        T += [np.c_[f[:, 0], x[:, 0], x[:, 2]], np.c_[x[:, 0], f[:, 1], x[:, 1]], np.c_[x[:, 2], x[:, 1], f[:, 2]], x]
        F = np.vstack(T)
    return Mesh(V, F)


# ------------------------------------------------------------------ dense -> light


def _vn(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    f = F.ravel()
    return unit(np.stack([np.bincount(f, np.repeat(n[:, k], 3), len(V)) for k in range(3)], 1))


def reduce(m, tris, weight=None, keep=None, flat=0.25):
    """Fewer triangles by collapsing the edges that matter least (quadric error). Returns a new Mesh with V and F only.

    weight(P) > 1 keeps more triangles there (eyes, mouth, hands). keep(P) -> bool: vertices that must not move.
    """
    V, F = m.V.copy(), m.F.copy()
    N = len(V)
    A = V[F]
    n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    ar = np.linalg.norm(n, axis=1)
    n = n / (ar[:, None] + 1e-20)
    ar = ar / ar.mean()
    p = np.c_[n, -(n * A[:, 0]).sum(1)]
    iu = np.triu_indices(4)
    K = p[:, iu[0]] * p[:, iu[1]] * ar[:, None]
    f = F.ravel()
    Q = np.stack([np.bincount(f, np.repeat(K[:, k], 3), N) for k in range(10)], 1)
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, i, c = np.unique(e[:, 0] * N + e[:, 1], return_index=True, return_counts=True)
    b = i[c == 1]  # open border: a plane through the edge, upright on the face, holds the outline
    if len(b):
        fb = np.tile(np.arange(len(F)), 3)[b]
        x, y = V[e[b, 0]], V[e[b, 1]]
        q = unit(np.cross(y - x, n[fb]))
        p = np.c_[q, -(q * x).sum(1)]
        Kb = p[:, iu[0]] * p[:, iu[1]] * 8.0
        for z in (0, 1):
            Q += np.stack([np.bincount(e[b, z], Kb[:, k], N) for k in range(10)], 1)
    W = np.ones(N) if weight is None else np.broadcast_to(np.asarray(weight(V), float), N).copy()
    lock = np.zeros(N, bool) if keep is None else np.asarray(keep(V), bool).copy()
    L2 = np.median(np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)) ** 2
    rng = np.random.default_rng(1)

    def price(a, b, noise_):
        """Cost of every collapse and the best place for the merged point."""
        q = Q[a] + Q[b]
        M = q[:, [0, 1, 2, 1, 4, 5, 2, 5, 7]].reshape(-1, 3, 3)
        h = q[:, [3, 6, 8]]
        mid = (V[a] + V[b]) / 2
        la, lb = lock[a], lock[b]
        mid[la], mid[lb & ~la] = V[a[la]], V[b[lb & ~la]]
        lam = 0.02 * np.einsum('ijj->i', M) / 3 + 1e-9
        lam = np.where(la | lb, 1e9, lam)
        x = np.linalg.solve(M + lam[:, None, None] * np.eye(3), (lam[:, None] * mid - h)[..., None])[..., 0]
        err = np.einsum('ij,ijk,ik->i', x, M, x) + 2 * (h * x).sum(1) + q[:, 9]
        ln = ((V[a] - V[b]) ** 2).sum(1)
        c = (np.maximum(err, 0) + flat * 1e-3 * ln * ln / L2) * np.maximum(W[a], W[b]) ** 2 * noise_
        c[la & lb] = np.inf
        return c, x

    old, oc, ox = np.zeros(0, np.int64), np.zeros(0), np.zeros((0, 3))
    fresh = np.ones(N, bool)  # points that changed since the prices were worked out
    ban, till, tries, share = np.zeros(0, np.int64), np.zeros(0, int), np.zeros(0, int), 0.5
    for it in range(400):
        if len(F) <= tris:
            break
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        key, cnt = np.unique(np.minimum(e[:, 0], e[:, 1]) * N + np.maximum(e[:, 0], e[:, 1]), return_counts=True)
        a, b = key // N, key % N
        bv = np.zeros(N, bool)
        bv[a[cnt == 1]] = bv[b[cnt == 1]] = True
        new = fresh[a] | fresh[b]
        cost, x = np.empty(len(key)), np.empty((len(key), 3))
        i = np.searchsorted(old, key[~new])
        cost[~new], x[~new] = oc[i], ox[i]
        cost[new], x[new] = price(a[new], b[new], 1 + 1e-3 * rng.random(int(new.sum())))
        old, oc, ox = key, cost.copy(), x
        cost[(bv[a] & bv[b] & (cnt > 1)) | (cnt > 2) | np.isin(key, ban[till > it])] = np.inf
        ok = np.isfinite(cost)
        if not ok.any():
            break
        cut = np.quantile(cost[ok], min(share, 1))
        vm = np.full(N, np.inf)
        np.minimum.at(vm, a, cost)
        np.minimum.at(vm, b, cost)
        v2 = vm.copy()  # cheapest edge within two rings: collapses never touch each other
        np.minimum.at(v2, a, vm[b])
        np.minimum.at(v2, b, vm[a])
        s = np.nonzero(ok & (cost <= np.minimum(v2[a], v2[b])) & (cost <= cut))[0]
        s = s[np.argsort(cost[s])][: max(1, (len(F) - tris + 1) // 2)]
        own = np.full(N, -1)
        own[a[s]] = own[b[s]] = np.arange(len(s))
        E1, E2 = (
            np.r_[a, b],
            np.r_[b, a],
        )  # the two ends may share only the opposite corners, or the surface would pinch
        g = own[E1] >= 0
        u, c = np.unique(own[E1[g]] * N + E2[g], return_counts=True)
        bad = np.bincount((u // N)[c > 1], minlength=len(s)) != cnt[s]
        Fo = own[F]
        t = np.nonzero(Fo.max(1) >= 0)[0]
        o = Fo[t].max(1)
        T = V[F[t]]
        T2 = np.where((Fo[t] == o[:, None])[..., None], x[s][o][:, None], T)
        n0 = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n1 = np.cross(T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 0])
        l0, l1 = np.linalg.norm(n0, axis=1), np.linalg.norm(n1, axis=1)
        em = lambda T: np.max([((T[:, i] - T[:, j]) ** 2).sum(1) for i, j in ((0, 1), (1, 2), (2, 0))], axis=0)
        e0, e1 = em(T), em(T2)
        was = l0 < 0.06 * e0  # needles that were there before have no direction worth keeping, but must not get worse
        r = ((Fo[t] == o[:, None]).sum(1) < 2) & np.where(
            was, l1 * e0 < 0.9 * l0 * e1, ((n0 * n1).sum(1) < 0.3 * l0 * l1) | (l1 < 0.06 * e1)
        )
        bad |= np.bincount(o[r], minlength=len(s)) > 0  # no face may flip or turn into a needle
        if (
            bad.any()
        ):  # rejected again and again: wait longer each time, or the same few edges would block their surroundings
            k = key[s[bad]]
            u, inv = np.unique(np.r_[ban, k], return_inverse=True)
            n_, w_ = np.zeros(len(u), int), np.zeros(len(u), int)
            n_[inv[: len(ban)]], w_[inv[: len(ban)]] = tries, till
            j = inv[len(ban) :]
            n_[j] += 1
            w_[j] = it + 6 * 3 ** np.minimum(n_[j], 5)
            ban, till, tries = u, w_, n_
        s = s[~bad]
        if len(s) < 0.004 * len(F):
            share = min(share * 1.3, 1)
        A_, B_ = a[s], b[s]
        V[A_] = x[s]
        Q[A_] += Q[B_]
        W[A_] = np.maximum(W[A_], W[B_])
        lock[A_] |= lock[B_]
        fresh[:] = False
        fresh[A_] = True
        mp = np.arange(N)
        mp[B_] = A_
        F = mp[F]
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        if DEBUG and it % 20 == 0:
            print(it, 'F', len(F), 'taken', len(s), 'refused', int(bad.sum()))
    u, inv = np.unique(F, return_inverse=True)
    r = Mesh(V[u], inv.reshape(-1, 3))
    r.crease[:] = 180
    return r


# ------------------------------------------------------------------ cutting and joining


def solid(m, share=0.03):
    """Without crumbs: only connected pieces with more than `share` of all triangles stay."""
    c = np.arange(len(m.V))
    e = np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]]])
    while True:
        q = c.copy()
        np.minimum.at(q, e[:, 0], c[e[:, 1]])
        np.minimum.at(q, e[:, 1], c[e[:, 0]])
        q = q[q]
        if (q == c).all():
            break
        c = q
    k = np.bincount(c[m.F[:, 0]], minlength=len(m.V))
    return faces(m, k[c[m.F[:, 0]]] > share * len(m.F))


def split(m, value):
    """Cuts a mesh exactly where value (per vertex, or a function of the positions) is zero. Returns (value < 0, value > 0);
    both sides get the same new points, so they still fit together without a gap."""
    v = np.asarray(value(m.V) if callable(value) else value, float).copy()
    v[np.abs(v) < 1e-7] = 1e-7
    F = m.F
    neg = v[F] < 0
    c = neg.sum(1)
    mix = (c == 1) | (c == 2)
    e = np.sort(np.vstack([F[mix][:, [0, 1]], F[mix][:, [1, 2]], F[mix][:, [2, 0]]]), 1)
    e = np.unique(e[(v[e[:, 0]] < 0) != (v[e[:, 1]] < 0)], axis=0)
    N = len(m.V)
    t = (v[e[:, 0]] / (v[e[:, 0]] - v[e[:, 1]]))[:, None] if len(e) else np.zeros((0, 1))
    lerp = lambda A: np.vstack([A, A[e[:, 0]] * (1 - t) + A[e[:, 1]] * t])
    key = e[:, 0] * N + e[:, 1] if len(e) else np.zeros(0, int)

    def mid(a, b):
        return N + np.searchsorted(key, np.minimum(a, b) * N + np.maximum(a, b))

    base = Mesh(lerp(m.V), F, lerp(m.uv), lerp(m.ta))
    base.Q = None if m.Q is None else lerp(m.Q)
    base.vn = None if m.vn is None else unit(lerp(m.vn))
    out = []
    for side in (neg, ~neg):
        k = side.sum(1)
        T, src = [F[k == 3]], [np.nonzero(k == 3)[0]]
        for r in range(3):
            q = lambda i: (F[i, r], F[i, (r + 1) % 3], F[i, (r + 2) % 3])
            i = np.nonzero((k == 1) & side[:, r])[0]  # only corner r stays
            a, b, d = q(i)
            T.append(np.stack([a, mid(a, b), mid(a, d)], 1))
            src.append(i)
            i = np.nonzero((k == 2) & ~side[:, r])[0]  # corner r goes
            a, b, d = q(i)
            x, y = mid(a, b), mid(a, d)
            T += [np.stack([x, b, d], 1), np.stack([x, d, y], 1)]
            src += [i, i]
        T, src = np.vstack(T), np.concatenate(src)
        out.append(_sub(base, T, m, src))
    return out


def _sub(base, F, m, src):
    """Mesh made of faces F on the points of base; everything per face comes from the faces src of m."""
    u, inv = np.unique(F, return_inverse=True)
    r = Mesh(base.V[u], inv.reshape(-1, 3), base.uv[u], base.ta[u], m.ch[src])
    r.pid, r.paints, r.den, r.crease, r.ao = m.pid[src], list(m.paints), m.den[src], m.crease[src], m.ao[src]
    r.Q = None if base.Q is None else base.Q[u]
    r.vn = None if base.vn is None else base.vn[u]
    return r


def faces(m, keep):
    """The part of a mesh made of the faces keep (mask or indices)."""
    i = np.nonzero(keep)[0] if np.asarray(keep).dtype == bool else np.asarray(keep)
    return _sub(m, m.F[i], m, i)


def join(m):
    """Merges points at the same place, so that neighbouring faces share them. V and F only."""
    w = m.weld()
    u, i, inv = np.unique(w, return_index=True, return_inverse=True)
    F = inv.ravel()[m.F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return Mesh(m.V[i], F)


def zipped(a, b, value):
    """One skin from two meshes of the same shape but different fineness: a where value < 0, b where value > 0. The cut
    must be a single loop that is star-shaped around its middle, like a neck or a wrist."""
    a, b = join(split(a, value)[0]), join(split(b, value)[1])
    loops, pts = [], []
    for m in (a, b):
        e = np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]])
        f = np.tile(np.arange(len(m.F)), 3)
        k = np.sort(e, 1) @ [len(m.V), 1]
        _, i, c = np.unique(k, return_index=True, return_counts=True)
        i = i[c == 1]
        v = np.abs(value(m.V[e[i].ravel()])).reshape(-1, 2).max(1)
        i = i[v < 1e-4 * np.ptp(m.V, 0).max()]
        loops.append((e[i], f[i]))
        pts.append(m.V[np.unique(e[i])])
    mid = pts[0].mean(0)
    h = 1e-3 * np.ptp(pts[0], 0).max()
    n = unit([(value((mid + h * d)[None]) - value((mid - h * d)[None]))[0] for d in np.eye(3)])
    x = unit(np.cross(n, [0.3, 0.5, 0.8]))
    y = np.cross(n, x)
    ang = lambda P: np.arctan2((P - mid) @ y, (P - mid) @ x)
    out = []
    for m, (e, f), other in zip((a, b), loops, pts[::-1]):
        F = m.F.tolist()
        A, V = ang(other), list(m.V)
        o = np.argsort(A)
        for (p, q), fi in zip(e.tolist(), f.tolist()):
            t0, t1 = ang(m.V[p][None])[0], ang(m.V[q][None])[0]
            w = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
            s = ((A[o] - t0 + math.pi) % (2 * math.pi) - math.pi) / (w if abs(w) > 1e-12 else 1e-12)
            i = np.nonzero((s > 1e-6) & (s < 1 - 1e-6) & (np.abs(s * w) < 1.5))[0]
            i = i[np.argsort(s[i])]
            if not len(i):
                continue
            ids = [p] + list(range(len(V), len(V) + len(i))) + [q]
            V += [other[o[j]] for j in i]
            g = next(g for g in ([fi] + list(range(len(m.F), len(F)))) if p in F[g] and q in F[g])
            r = next(z for z in F[g] if z != p and z != q)
            fan = [[u, v, r] for u, v in zip(ids, ids[1:])]
            F[g] = fan[0]
            F += fan[1:]
        out.append(Mesh(np.array(V), np.array(F)))
    return join(out[0] + out[1])


# ------------------------------------------------------------------ dense -> normal map


class Detail:
    """The fine surface as a source of normals and cavities for the maps of the light mesh.

    rest = position every point had before a simulation moved it: seams and prints painted with c.rest move with the cloth."""

    def __init__(s, m, blur=1.0, rest=None):
        F, V = m.F, m.V
        n = _vn(V, F)
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        i, j = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
        d = V[j] - V[i]
        L = np.linalg.norm(d, axis=1) + 1e-12
        c = np.bincount(i, minlength=len(V)) + 1e-9
        s.r = (np.bincount(i, L, len(V)) / c * blur).astype(F32)
        q = np.bincount(i, (d * (n[j] - n[i])).sum(1) / L, len(V)) / c  # > 0 on ridges, < 0 in grooves, bend per edge
        for _ in range(2):
            q = 0.5 * q + 0.5 * np.bincount(i, q[j], len(V)) / c
        s.g = float(np.quantile(s.r, 0.98)) * 1.7
        s.lo = V.min(0) - 2 * s.g
        k = np.floor((V - s.lo) / s.g).astype(np.int64)
        s.dim = k.max(0) + 4
        k = (k[:, 0] * s.dim[1] + k[:, 1]) * s.dim[2] + k[:, 2]
        o = np.argsort(k, kind='stable')
        s.key = k[o]
        s.D = np.c_[V, n, q, 1 / s.r**2, V * 0 if rest is None else rest - V][o].astype(F32)
        s.moved = rest is not None

    def at(s, P, N):
        """Normal, bend and rest position of the fine surface next to the points P that face N."""
        P, N = np.asarray(P, F32), np.asarray(N, F32)
        out, bend, rest = N.copy(), np.zeros(len(P), F32), P.copy()
        c = np.floor((P - s.lo) / s.g).astype(np.int64).clip(1, s.dim - 2)
        k = (c[:, 0] * s.dim[1] + c[:, 1]) * s.dim[2] + c[:, 2]
        o = np.argsort(k, kind='stable')
        u, st, ct = np.unique(k[o], return_index=True, return_counts=True)
        row = np.array([(x * s.dim[1] + y) * s.dim[2] for x in (-1, 0, 1) for y in (-1, 0, 1)])
        a = np.searchsorted(s.key, u[:, None] + row - 1)
        b = np.searchsorted(s.key, u[:, None] + row + 1, side='right')
        for i in np.nonzero((b > a).any(1))[0].tolist():  # all points of one cell against all vertices around it
            v = np.concatenate([s.D[x:y] for x, y in zip(a[i].tolist(), b[i].tolist()) if y > x])
            t = o[st[i] : st[i] + ct[i]]
            m = v[:, :3].mean(0)
            for g in np.array_split(t, len(t) * len(v) // 1500000 + 1):
                p, w = P[g] - m, v[:, :3] - m
                d = (p * p).sum(1)[:, None] + (w * w).sum(1) - 2 * (p @ w.T)
                W = np.exp(-d * v[:, 7]) * np.clip(N[g] @ v[:, 3:6].T + F32(0.35), 0, 1)
                z = W.sum(1)
                ok = z > 1e-4
                out[g[ok]] = unit(W[ok] @ v[:, 3:6])
                bend[g[ok]] = (W[ok] @ v[:, 6]) / z[ok]
                if s.moved:
                    rest[g[ok]] += (W[ok] @ v[:, 8:]) / z[ok, None]
        return out, bend, rest


if __name__ == '__main__':
    import time

    t = time.time()
    s = (
        Sculpt(mirror=True, k=0.15)
        .ball((0, 0, 0), (1, 1.2, 0.8))
        .limb((0.6, 0.5, 0), (1.8, 0.2, 0), 0.4, 0.2)
        .ball((0.4, 0.4, 0.8), 0.25, op='-')
    )
    m = surface(s, (-2.5, -1.6, -1.4), (2.5, 1.6, 1.4), 0.03)
    print(
        'surface',
        m.tris,
        'open',
        len(open_edges(m.V, m.F)),
        'vol',
        round(m.volume(), 3),
        round(time.time() - t, 2),
        's',
    )
    t = time.time()
    r = reduce(m, 1500)
    print(
        'reduce', r.tris, 'open', len(open_edges(r.V, r.F)), 'vol', round(r.volume(), 3), round(time.time() - t, 2), 's'
    )
    M = (
        Model('t')
        .add('fine', m.move(-2.8).painted(lambda c: c.fill('#aaaaaa')))
        .add('light', r.move(2.8).painted(lambda c: c.fill('#aaaaaa')))
    )
    M.save('sc.glb', maps=False)
