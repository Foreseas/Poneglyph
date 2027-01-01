#!/usr/bin/env python3
"""cloth - real folds: a garment is the body volume made larger and cut open, then it falls and creases by simulation."""

from sculpt import *
from sculpt import _vn


class Field:
    """Distance to the body on a grid, for fast collisions."""

    def __init__(s, fn, lo, hi, cell=0.03):
        s.lo, s.c = np.asarray(lo, float), cell
        n = np.ceil((np.asarray(hi, float) - s.lo) / cell).astype(int) + 1
        ax = [(s.lo[k] + cell * np.arange(n[k])).astype(F32) for k in range(3)]
        D = np.empty(n, F32)
        B = 12
        for i in range(0, n[0], B):
            for j in range(0, n[1], B):
                for k in range(0, n[2], B):
                    q = [ax[0][i : i + B], ax[1][j : j + B], ax[2][k : k + B]]
                    g = np.stack(np.meshgrid(*q, indexing='ij'), -1)
                    D[i : i + B, j : j + B, k : k + B] = fn(g.reshape(-1, 3)).reshape(g.shape[:3])
        s.D, s.n = D, n

    def __call__(s, P):
        """Distance and direction out of the body."""
        q = ((P - s.lo) / s.c).clip(0, s.n - 1.001)
        i = q.astype(np.int64)
        f = q - i
        c = [s.D[i[:, 0] + (a >> 2 & 1), i[:, 1] + (a >> 1 & 1), i[:, 2] + (a & 1)].astype(float) for a in range(8)]
        x, y, z = f.T
        c00, c01, c10, c11 = (c[a] * (1 - x) + c[a + 4] * x for a in range(4))
        c0, c1 = c00 * (1 - y) + c10 * y, c01 * (1 - y) + c11 * y
        d = c0 * (1 - z) + c1 * z
        gx = sum((c[a + 4] - c[a]) * w for a, w in zip(range(4), ((1 - y) * (1 - z), (1 - y) * z, y * (1 - z), y * z)))
        gy = (c10 - c00) * (1 - z) + (c11 - c01) * z
        return d, unit(np.stack([gx, gy, c1 - c0], 1))


def subdivide(m, smooth=0.5):
    """Every triangle becomes four. smooth pulls the new points toward the round surface (butterfly rule)."""
    V, F = m.V, m.F
    N = len(V)
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    o = np.r_[F[:, 2], F[:, 0], F[:, 1]]
    k = np.minimum(e[:, 0], e[:, 1]) * N + np.maximum(e[:, 0], e[:, 1])
    u, inv, c = np.unique(k, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    a, b = u // N, u % N
    mid = (V[a] + V[b]) / 2
    opp = np.stack([np.bincount(inv, V[o, x], len(u)) for x in range(3)], 1)
    i = c == 2
    n = _vn(V, F)
    d = V[b] - V[a]
    lift = ((n[a] - n[b]) * d).sum(1)[:, None] * unit(n[a] + n[b]) / 8  # height of the arc over the edge
    mid = mid - 2 * smooth * lift * (np.abs(lift) < 0.4 * np.linalg.norm(d, axis=1)[:, None])
    E = N + inv.reshape(3, -1).T
    T = np.vstack(
        [np.c_[F[:, 0], E[:, 0], E[:, 2]], np.c_[E[:, 0], F[:, 1], E[:, 1]], np.c_[E[:, 2], E[:, 1], F[:, 2]], E]
    )
    return Mesh(np.vstack([V, mid]), T), np.c_[a, b]


def _groups(i, j, N, seed=0):
    """Edges sorted into groups in which no point occurs twice, so a whole group can be solved at once."""
    rng = np.random.default_rng(seed)
    left, out = np.arange(len(i)), []
    while len(left):
        pool, used, take = left, np.zeros(N, bool), []
        while len(pool):
            p = pool[rng.permutation(len(pool))]
            t = np.arange(len(p))
            best = np.full(N, -1)
            best[np.c_[i[p], j[p]].ravel()] = np.repeat(t, 2)  # the last writer wins
            win = (best[i[p]] == t) & (best[j[p]] == t)
            take.append(p[win])
            used[i[p[win]]] = used[j[p[win]]] = True
            pool = p[~win]
            pool = pool[~used[i[pool]] & ~used[j[pool]]]
        g = np.sort(np.concatenate(take))
        out.append(g)
        keep = np.ones(len(i), bool)
        keep[g] = False
        left = left[keep[left]]
    return out


class Cloth:
    """Cloth on a body. m: garment mesh around the body (one layer, open at waist, hems, neck).

    more(P) -> (n, 2): how much longer than the garment mesh the cut cloth is along `grain` and across it (1.15 = 15 % more).
    hold(P) -> 0..1: how firmly points stay where they are (waistband, cuffs = 1).
    """

    def __init__(s, m, body, more=None, hold=None, grain=(0, 1, 0), stiff=0.3, thick=0.012, seed=0, ripple=0.004):
        m = join(m)
        s.body, s.stiff, s.thick, s.more, s.hold, s.grain = body, stiff, thick, more, hold, unit(grain)
        s.X, s.F, s.X0 = m.V.astype(float), m.F, m.V.astype(float)
        s._cut()
        n = _vn(s.X, s.F)
        s.X = s.X + n * ((noise(s.X, 6, 2, seed) - 0.5) * 2 * ripple * s.free)[:, None]
        s.old = s.X.copy()

    def _cut(s):
        R, F, N = s.X0, s.F, len(s.X0)
        e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
        o = np.r_[F[:, 2], F[:, 0], F[:, 1]]
        k = np.minimum(e[:, 0], e[:, 1]) * N + np.maximum(e[:, 0], e[:, 1])
        u = np.unique(k)
        i, j = u // N, u % N
        d = R[j] - R[i]
        L = np.linalg.norm(d, axis=1)
        if s.more is not None:
            f = np.asarray(s.more((R[i] + R[j]) / 2), float)
            c = (d @ s.grain) / (L + 1e-12)
            L = L * np.sqrt((f[:, 0] * c) ** 2 + f[:, 1] ** 2 * (1 - c * c))
        s.free = np.ones(N) if s.hold is None else 1 - np.clip(np.asarray(s.hold(R), float), 0, 1)
        # bending: the two corners beside an edge want to be as far apart as in the flat piece of cloth
        q = np.argsort(k, kind='stable')
        same = np.nonzero(k[q][1:] == k[q][:-1])[0]
        f0, f1 = q[same], q[same + 1]
        a, b, c, d = e[f0, 0], e[f0, 1], o[f0], o[f1]
        at = lambda p, r: L[np.searchsorted(u, np.minimum(p, r) * N + np.maximum(p, r))]
        ab, ac, bc, ad, bd = at(a, b), at(a, c), at(b, c), at(a, d), at(b, d)
        x1, x2 = (ab**2 + ac**2 - bc**2) / (2 * ab), (ab**2 + ad**2 - bd**2) / (2 * ab)
        y1, y2 = np.sqrt(np.maximum(ac**2 - x1**2, 0)), np.sqrt(np.maximum(ad**2 - x2**2, 0))
        s.pairs = i, j
        s.jobs = [[], []]
        for w, (p, r, l) in enumerate(((i, j, L), (c, d, np.hypot(x1 - x2, y1 + y2)))):
            ok = s.free[p] + s.free[r] > 1e-6
            p, r, l = p[ok], r[ok], l[ok]
            for g in _groups(p, r, N):
                m = s.free[p[g]] + s.free[r[g]]
                s.jobs[w].append((p[g], r[g], l[g], (s.free[p[g]] / m)[:, None], (s.free[r[g]] / m)[:, None]))

    def _solve(s, w, k, push=False):
        X = s.X
        for i, j, L, a, b in s.jobs[w]:
            d = X[j] - X[i]
            l = np.sqrt(np.einsum('ij,ij->i', d, d)) + 1e-12
            c = (1 - L / l) * k
            if push:
                np.minimum(c, 0, out=c)
            d *= c[:, None]
            X[i] += d * a
            X[j] -= d * b

    def run(s, steps=60, iters=8, gravity=0.0003, damp=0.95, friction=0.4, cinch=None, blow=0.0, settle=0.3):
        """Let it move. cinch(P) -> greatest distance from the body (straps, seams of a quilt; large elsewhere), blow = outward
        push per step, a number or a function (padding). Both get the places on the garment mesh, so they move with the cloth.

        The last part of the steps (settle) runs with strong damping, so the cloth is at rest at the end.
        """
        free = s.free[:, None]
        lim = None if cinch is None else cinch(s.X0)
        air = blow(s.X0)[:, None] if callable(blow) else blow
        for t in range(steps):
            q = damp if t < steps * (1 - settle) else damp * 0.6
            v = (s.X - s.old) * q
            s.old = s.X.copy()
            v[:, 1] -= gravity
            if callable(blow) or blow:
                v += _vn(s.X, s.F) * air
            s.X = s.X + v * free
            for it in range(iters):
                s._solve(1, s.stiff, True)
                s._solve(0, 1.0)
                if it % 3 == 2 or it == iters - 1:
                    d, n = s.body(s.X)
                    h = np.maximum(s.thick - d, 0)
                    if lim is not None:
                        h -= np.maximum(d - lim, 0)
                    s.X += n * h[:, None] * free
                    if friction and it == iters - 1:
                        i = h != 0
                        m = s.X[i] - s.old[i]
                        m -= n[i] * (m * n[i]).sum(1)[:, None]
                        s.X[i] -= m * friction * free[i]
        return s

    def finer(s, smooth=0.5):
        """Four times as many triangles, the shape reached so far stays."""
        m, ab = subdivide(Mesh(s.X, s.F), smooth)
        s.X0 = np.vstack([s.X0, (s.X0[ab[:, 0]] + s.X0[ab[:, 1]]) / 2])
        s.X, s.F = m.V.astype(float), m.F
        s._cut()
        s.old = s.X.copy()
        return s

    def stretch(s):
        """Length now / length of the cut cloth: 1 % and 99 % limits. Far above 1 = more iterations or less gravity."""
        l = np.concatenate([np.linalg.norm(s.X[j] - s.X[i], axis=1) / L for i, j, L, _, _ in s.jobs[0]])
        return np.quantile(l, [0.01, 0.5, 0.99]).round(3).tolist()

    def mesh(s, smooth=1, calm=None, soft=16):
        """calm(P) -> 0..1 at the places on the garment mesh: how much of the folds stays. Below 1 the small wrinkles melt
        first (soft = rounds of melting), the large ones get flatter. That is the look of a stylised figure."""
        X = s.X.copy()
        i, j = s.pairs
        n = np.bincount(np.r_[i, j], minlength=len(X))[:, None]
        if calm is not None:
            k = np.asarray(calm(s.X0), float)[:, None]
            D = X - s.X0
            E = D
            for _ in range(soft):
                E = (
                    0.4 * E
                    + 0.6
                    * np.stack([np.bincount(np.r_[i, j], np.r_[E[j, a], E[i, a]], len(X)) for a in range(3)], 1)
                    / n
                )
            X = s.X0 + (E + (D - E) * k**2) * (0.35 + 0.65 * k)
        for _ in range(smooth):
            q = np.stack([np.bincount(np.r_[i, j], np.r_[X[j, a], X[i, a]], len(X)) for a in range(3)], 1) / n
            X = X + 0.5 * s.free[:, None] * (q - X)
        return Mesh(X, s.F)
