#!/usr/bin/env python3
"""meshkit - build, texture, rig and export game models with numpy and Pillow only (no Blender).

Conventions (glTF): 1 unit = 1 stud, +Y up, the model faces +Z, its own LEFT side is +X.
Angles on a surface: 0 = front, 90 = the model's left, 180 = back, -90 = right.
t runs 0..1 from the first to the last station of a loft.

SHAPES      loft(stations)  parallel slices -> torso, limbs, head, clothes, shoes
            tube(path, r)   round or flat sweep -> hair, straps, cables, rails, rings
            lathe(profile)  turned shapes -> cups, domes, towers, wheels
            box(size), ball(r)
            sdf_mesh(fn)    organic or holed shapes from a distance function
            panel(surface)  raised patch that follows a loft -> pockets, pads, open vests
            band(surface)   closed strap around a loft -> belts, cuffs, knee straps
EDIT        mesh.push(at, r, amount)  soft brush     mesh.move/turn/scale/mirror     a + b merges
PAINT       mesh.paint = function(c) with c.P, c.N, c.t, c.a and c.fill / c.over / c.stamp
EXPORT      m = Model(); m.add(name, mesh, bone); m.bake(1024); m.save('model.glb')
Run "python meshkit.py" for a self-test.
"""

import base64, io, itertools, json, math, os, struct, sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # only small matrices here: one thread saves about 0.5 GB of memory
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: F401 (ImageFont: lettering in picture())

_uid = itertools.count(1)
_detail = [1.0]


def detail(k):
    """Finer or coarser version of everything built afterwards: 1 = as written, .6 = about 40 % of the triangles."""
    _detail[0] = float(k)


def _n(x, least):
    return max(least, int(round(x * _detail[0]))) if _detail[0] != 1 else x


# ---------------------------------------------------------------- small helpers


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def ramp(x, lo, hi):
    """Smooth 0..1 step between lo and hi (works on arrays, lo > hi gives a falling step)."""
    d = np.asarray(hi - lo, float)
    k = np.clip((np.asarray(x, float) - lo) / np.where(d == 0, 1e-9, d), 0, 1)
    return k * k * (3 - 2 * k)


def rgb(c):
    """'#rrggbb' or (r, g, b) in 0..1 -> float array."""
    if isinstance(c, str):
        c = c.lstrip('#')
        return np.array([int(c[i : i + 2], 16) for i in (0, 2, 4)]) / 255.0
    return np.asarray(c, float)


def _pchip(x, Y, q):
    """Monotone cubic interpolation per column: smooth, but never overshoots the given numbers."""
    x = np.asarray(x, float)
    Y = np.asarray(Y, float)
    q = np.asarray(q, float)
    h = np.diff(x)[:, None]
    d = np.diff(Y, axis=0) / h
    m = np.zeros_like(Y)
    m[0], m[-1] = d[0], d[-1]
    if len(x) > 2:
        a, b = d[:-1], d[1:]
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        with np.errstate(divide='ignore', invalid='ignore'):
            m[1:-1] = np.where(a * b > 0, (w1 + w2) / (w1 / a + w2 / b), 0)
    i = np.clip(np.searchsorted(x, q, 'right') - 1, 0, len(x) - 2)
    H = h[i]
    s = (q - x[i])[:, None] / H
    s2 = s * s
    s3 = s2 * s
    return (
        (2 * s3 - 3 * s2 + 1) * Y[i]
        + (s3 - 2 * s2 + s) * H * m[i]
        + (3 * s2 - 2 * s3) * Y[i + 1]
        + (s3 - s2) * H * m[i + 1]
    )


def curve(points, n, closed=False):
    """Catmull-Rom curve through points, resampled to n evenly spaced points."""
    P = np.asarray(points, float)
    if len(P) == 2 and not closed:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    Q = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        s = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = Q[i - 1 : i + 3]
        out.append(0.5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s**2 + (3 * b - a - 3 * c + d) * s**3))
    C = np.vstack(out + [Q[-2][None]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    q = np.linspace(0, L[-1], n + 1)[:-1] if closed else np.linspace(0, L[-1], n)
    return np.stack([np.interp(q, L, C[:, k]) for k in range(3)], 1)


# ---------------------------------------------------------------- mesh container


class Mesh:
    """V vertices, F triangles, uv in studs per chart, ta = (t, angle), ch = chart id per face.

    Q = positions at the moment of painting, or None. Paint sticks: a mesh may be moved, turned or bent afterwards.
    """

    def __init__(s, V, F, uv=None, ta=None, ch=None):
        s.V = np.asarray(V, float)
        s.Q = None
        s.vn = None  # own normals per vertex, e.g. taken from a finer mesh
        s.F = np.asarray(F, np.int64).reshape(-1, 3)
        s.uv = np.zeros((len(s.V), 2)) if uv is None else np.asarray(uv, float)
        s.ta = np.zeros((len(s.V), 2)) if ta is None else np.asarray(ta, float)
        s.ch = np.full(len(s.F), next(_uid)) if ch is None else np.asarray(ch)
        s.pid = np.zeros(len(s.F), int)
        s.paints = [None]
        s.surface = None
        s.den = np.ones(len(s.F))
        s.crease = np.full(len(s.F), 50.0)
        s.ao = np.ones(len(s.F))

    @property
    def tris(s):
        return len(s.F)

    @property
    def paint(s):
        return s.paints[0]

    @paint.setter
    def paint(s, fn):
        s.paints = [fn]
        s.pid[:] = 0
        s.Q = s.V.copy()

    def painted(s, fn, density=None, crease=None, ao=None):
        """Set paint function, texel density (1 = normal, 2 = twice as sharp), crease angle and share of the baked shading."""
        s.paint = fn
        if ao is not None:
            s.ao[:] = ao
        if density:
            s.den[s.den > 0] = density
        if crease:
            s.crease[:] = crease
        return s

    def copy(s):
        m = Mesh(s.V.copy(), s.F.copy(), s.uv.copy(), s.ta.copy(), s.ch.copy())
        m.pid = s.pid.copy()
        m.paints = list(s.paints)
        m.surface = s.surface
        m.den = s.den.copy()
        m.crease = s.crease.copy()
        m.ao = s.ao.copy()
        m.Q = None if s.Q is None else s.Q.copy()
        m.vn = None if s.vn is None else s.vn.copy()
        return m

    def __add__(s, o):
        if o == 0 or o is None:
            return s
        m = Mesh(
            np.vstack([s.V, o.V]),
            np.vstack([s.F, o.F + len(s.V)]),
            np.vstack([s.uv, o.uv]),
            np.vstack([s.ta, o.ta]),
            np.r_[s.ch, o.ch],
        )
        m.pid = np.r_[s.pid, o.pid + len(s.paints)]
        m.paints = s.paints + o.paints
        m.den = np.r_[s.den, o.den]
        m.crease = np.r_[s.crease, o.crease]
        m.ao = np.r_[s.ao, o.ao]
        m.surface = s.surface
        if s.Q is not None or o.Q is not None:
            m.Q = np.vstack([q.V if q.Q is None else q.Q for q in (s, o)])
        if s.vn is not None or o.vn is not None:
            m.vn = np.vstack([q.normals(True) if q.vn is None else q.vn for q in (s, o)])
        return m

    __radd__ = __add__

    def move(s, x=0, y=0, z=0):
        s.V = s.V + np.array([x, y, z], float)
        return s

    def scale(s, k, about=(0, 0, 0)):
        c = np.asarray(about, float)
        k = np.broadcast_to(np.asarray(k, float), 3)
        s.V = (s.V - c) * k + c
        s.uv = s.uv * abs(float(np.prod(k))) ** (1 / 3)  # texture space follows, or small balls would eat the atlas
        if s.vn is not None:
            s.vn = unit(s.vn / k)
        if np.prod(k) < 0:
            s.F = s.F[:, ::-1]
            s.Q = None
        return s

    def turn(s, axis, deg, about=(0, 0, 0)):
        c = np.asarray(about, float)
        s.V = (s.V - c) @ rot(axis, deg).T + c
        if s.vn is not None:
            s.vn = s.vn @ rot(axis, deg).T
        return s

    def place(s, origin, up, forward=(0, 0, 1)):
        """Put a mesh built around the origin (+Y up) onto a surface point with the given up direction."""
        u = unit(up)
        f = np.asarray(forward, float)
        f = f - u * (f @ u)
        if np.linalg.norm(f) < 1e-6:
            f = np.cross(u, [1, 0, 0])
        f = unit(f)
        M = np.stack([np.cross(u, f), u, f])
        s.V = s.V @ M + np.asarray(origin, float)
        if s.vn is not None:
            s.vn = s.vn @ M
        return s

    def mirror(s, share_texture=True):
        """Copy mirrored to the other side (X -> -X). Shared texture space unless told otherwise."""
        m = s.copy()
        m.V[:, 0] *= -1
        if m.Q is not None:
            m.Q[:, 0] *= -1
        if m.vn is not None:
            m.vn[:, 0] *= -1
        m.F = m.F[:, ::-1]
        if not share_texture:
            u, inv = np.unique(m.ch, return_inverse=True)
            m.ch = np.array([next(_uid) for _ in u])[inv.ravel()]
        return m

    def push(s, at, r, amount, direction=None, mirror=False):
        """Soft brush: moves vertices near `at` (radius number or (rx, ry, rz)) by `amount` studs."""
        r = np.broadcast_to(np.asarray(r, float), 3)
        D = s.normals(True) if direction is None else unit(direction)
        for sx in (1, -1) if mirror else (1,):
            c = np.array(at, float)
            c[0] *= sx
            w = np.exp(-0.5 * (((s.V - c) / r) ** 2).sum(1))[:, None]
            d = D if direction is None else D * np.array([sx, 1, 1])
            s.V = s.V + w * amount * d
        s.vn = None
        return s

    def bend(s, fn):
        s.V, s.vn = np.asarray(fn(s.V.copy()), float), None
        return s

    def weld(s):
        k = np.round(s.V * 2e4).astype(np.int64)
        _, i = np.unique(k, axis=0, return_inverse=True)
        return i.ravel()

    def painted_at(s):
        """The mesh as it stood when it was painted, for positions and normals on the canvas."""
        if s.Q is None or np.array_equal(s.Q, s.V):
            return s
        m = s.copy()
        m.V = m.Q
        return m

    def face_normals(s):
        A = s.V[s.F]
        return np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])

    def volume(s):
        A = s.V[s.F]
        return float(np.einsum('ij,ij->i', A[:, 0], np.cross(A[:, 1], A[:, 2])).sum() / 6)

    def normals(s, per_vertex=False):
        """Per-corner normals (m, 3, 3) that stay sharp where faces meet at more than the crease angle."""
        if s.vn is not None:
            return s.vn if per_vertex else s.vn[s.F]
        fn = s.face_normals()
        w = s.weld()
        if per_vertex:
            n = np.zeros((w.max() + 1, 3))
            [np.add.at(n, w[s.F[:, k]], fn) for k in range(3)]
            return unit(n)[w]
        u = unit(fn)
        c = w[s.F].ravel()
        f = np.repeat(np.arange(len(s.F)), 3)
        o = np.argsort(c, kind='stable')
        cs, fs = c[o], f[o]
        _, st, k = np.unique(cs, return_index=True, return_counts=True)
        g = np.repeat(np.arange(len(k)), k)
        rep = k[g]
        i = np.repeat(np.arange(len(cs)), rep)
        j = np.arange(len(i)) - np.repeat(np.cumsum(rep) - rep, rep) + st[g][i]
        ok = np.einsum('ij,ij->i', u[fs[i]], u[fs[j]]) >= np.cos(np.radians(s.crease[fs[i]])) - 1e-6
        n = np.stack([np.bincount(i[ok], fn[fs[j[ok]], q], len(cs)) for q in range(3)], 1)
        out = np.empty((len(cs), 3))
        out[o] = unit(n)
        return out.reshape(-1, 3, 3)


def rot(axis, deg):
    a = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}.get(axis, axis) if isinstance(axis, str) else axis
    x, y, z = unit(a)
    c, s_ = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    C = 1 - c
    return np.array(
        [
            [c + x * x * C, x * y * C - z * s_, x * z * C + y * s_],
            [y * x * C + z * s_, c + y * y * C, y * z * C - x * s_],
            [z * x * C - y * s_, z * y * C + x * s_, c + z * z * C],
        ]
    )


def _grid(P, uv, ta, extra=(), back=None):
    """Rows x columns grid of points -> Mesh. Zero-area triangles at poles are dropped, winding faces outward."""
    R, C = P.shape[:2]
    idx = np.arange(R * C).reshape(R, C)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    F = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    V = P.reshape(-1, 3)
    m = Mesh(V, F, uv.reshape(-1, 2), ta.reshape(-1, 2))
    hid = np.zeros(len(F), bool)
    for e in extra:  # closing faces inside the body: tiny UVs, never painted (den 0)
        e = np.asarray(e).reshape(-1, 3)
        k = len(m.V)
        q = e.ravel()
        c = m.uv[q].min(0)
        m.V = np.vstack([m.V, m.V[q]])
        m.uv = np.vstack([m.uv, c + (m.uv[q] - c) * 0.02])
        m.ta = np.vstack([m.ta, m.ta[q]])
        m.F = np.vstack([m.F, k + np.arange(len(q)).reshape(-1, 3)])
        m.ch = np.r_[m.ch, np.full(len(e), m.ch[0])]
        hid = np.r_[hid, np.ones(len(e), bool)]
    if back is not None:  # visible inside of hanging cloth: second grid with its own chart
        r, c = back[0].shape[:2]
        q = len(m.V) + np.arange(r * c).reshape(r, c)
        a, b, c, d = q[:-1, :-1].ravel(), q[:-1, 1:].ravel(), q[1:, 1:].ravel(), q[1:, :-1].ravel()
        k = np.vstack([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])
        m.V, m.uv, m.ta = (np.vstack([x, y.reshape(-1, y.shape[-1])]) for x, y in zip((m.V, m.uv, m.ta), back))
        m.F, m.ch = np.vstack([m.F, k]), np.r_[m.ch, np.full(len(k), next(_uid))]
        hid = np.r_[hid, np.zeros(len(k), bool)]
    return _clean(m, hid)


def _clean(m, hidden=None):
    w = m.weld()[m.F]
    ok = (w[:, 0] != w[:, 1]) & (w[:, 1] != w[:, 2]) & (w[:, 0] != w[:, 2])
    ok &= np.linalg.norm(m.face_normals(), axis=1) > 1e-10
    m.F = m.F[ok]
    m.ch = m.ch[ok]
    n = len(m.F)
    m.pid = np.zeros(n, int)
    m.ao = np.ones(n)
    m.den = np.ones(n) if hidden is None else np.where(hidden[ok], 0.0, 1.0)
    m.crease = np.full(n, 50.0)
    if m.volume() < 0:
        m.F = m.F[:, ::-1]
    return m


# ---------------------------------------------------------------- loft and things that sit on a loft


class Surface:
    """Tube made of parallel slices. point(t, a) and normal(t, a) accept arrays; t_at(y=..) finds a slice."""

    def __init__(s, stations, front=(0, 0, 1), disp=None):
        A = []
        for q in stations:
            q = list(q)
            c = q[0] if np.ndim(q[0]) else (0, q[0], 0)
            w = q[1]
            f = q[2] if len(q) > 2 else w
            b = q[3] if len(q) > 3 and q[3] is not None else f
            p = q[4] if len(q) > 4 else 2.0
            A.append([*c, w, f, b, p])
        s.A = A = np.asarray(A, float)
        d = np.diff(A, axis=0)
        s.s = np.r_[0, np.cumsum(np.sqrt((d[:, :3] ** 2).sum(1) + (d[:, 3:6] ** 2).mean(1)) + 1e-6)]
        s.length = s.s[-1]
        s.x = s.s / s.s[-1]
        s.T = unit(A[-1, :3] - A[0, :3])
        f = np.asarray(front, float)
        s.D = unit(f - s.T * (f @ s.T))
        W = np.cross(s.T, s.D)
        k = W[0] if abs(W[0]) > 1e-3 else W[1]
        s.W = W * (1 if k >= 0 else -1)
        s.disp = disp

    def at(s, t):
        return _pchip(s.x, s.A, np.atleast_1d(np.asarray(t, float)).ravel())

    def t_at(s, x=None, y=None, z=None):
        k, v = next((i, q) for i, q in enumerate((x, y, z)) if q is not None)
        g = np.linspace(0, 1, 2001)
        return float(g[np.abs(s.at(g)[:, k] - v).argmin()])

    def point(s, t, a, off=0.0, k=1.0):
        t, a, off, k = np.broadcast_arrays(np.asarray(t, float), np.asarray(a, float), off, k)
        sh = t.shape
        q = s.at(t.ravel())
        r = np.radians(a.ravel())
        sn, cs = np.sin(r), np.cos(r)
        p = q[:, 6]
        u = np.sign(sn) * np.abs(sn) ** (2 / p) * q[:, 3]
        v = np.sign(cs) * np.abs(cs) ** (2 / p) * np.where(cs >= 0, q[:, 4], q[:, 5])
        if s.disp is not None:
            g = 1 + np.asarray(s.disp(t.ravel(), (a.ravel() + 180) % 360 - 180)) / np.maximum(np.hypot(u, v), 1e-6)
            u, v = u * g, v * g
        P = q[:, :3] + (u * k.ravel())[:, None] * s.W + (v * k.ravel())[:, None] * s.D
        if np.any(off):
            P = P + s.normal(t.ravel(), a.ravel()) * off.ravel()[:, None]
        return P.reshape(*sh, 3)

    def normal(s, t, a):
        t, a = np.broadcast_arrays(np.asarray(t, float), np.asarray(a, float))
        e = 2e-3
        du = s.point(t, a + 0.6) - s.point(t, a - 0.6)
        dv = s.point(np.minimum(t + e, 1), a) - s.point(np.maximum(t - e, 0), a)
        n = np.cross(du, dv)
        r = np.radians(a)[..., None]
        o = np.sin(r) * s.W + np.cos(r) * s.D
        return unit(n * np.where((n * o).sum(-1, keepdims=True) < 0, -1, 1))


def loft(stations, sides=16, rows=12, caps=('round', 'round'), front=(0, 0, 1), disp=None, dense=0.0):
    """Closed body from parallel slices.

    station = (centre, half_width, front_depth, back_depth, power); centre is a height or (x, y, z).
    power 2 = ellipse, 3 = soft box, 5 = box; 45 degrees is always the corner. Slices are only smoothed between stations, never overshot.
    caps: 'round', ('round', length), 'flat', or ('fold', thickness, depth) for hems, cuffs and collars.
    disp(t, a) adds studs outward (folds, quilting). dense 0..0.6 crowds columns toward the front (faces).
    """
    sides, rows = _n(sides, 6), _n(rows, 2)
    S = Surface(stations, front, disp)
    seg = np.diff(S.x)
    ts = [np.array([0.0])]
    for i, d in enumerate(seg):
        n = max(1, int(round(d * rows)))
        ts.append(S.x[i] + d * np.arange(1, n + 1) / n)
    ts = np.concatenate(ts)
    x = np.linspace(-180, 180, sides + 1)
    a = x - np.degrees(dense * np.sin(np.radians(x)))
    body = S.point(ts[:, None], a[None])
    tt = [ts]

    def cap(kind, end):
        t = float(end)
        sgn = 1 if end else -1
        q = S.at(t)[0]
        c = q[:3]
        ring = S.point(np.full(len(a), t), a)
        arg = kind if isinstance(kind, tuple) else (kind,)
        g = [ring]
        if arg[0] == 'round':
            L = arg[1] if len(arg) > 1 else 0.5 * min(q[3], (q[4] + q[5]) / 2)
            n = 3 if sides >= 10 else 2
            for k in range(1, n + 1):
                f = k / n * math.pi / 2
                g.append(c + (ring - c) * max(math.cos(f), 0 if k == n else 0.01) + S.T * sgn * L * math.sin(f))
        elif arg[0] == 'fold':
            th, dep = arg[1], arg[2]
            u = np.linspace(0, 1, 401)  # the inside follows the cloth, so flared hems do not poke through
            u = u[np.abs((S.at(u)[:, :3] - c) @ S.T * -sgn - dep).argmin()]
            for r, m in ((ring, c), (S.point(np.full(len(a), u), a), S.at(u)[0, :3])):
                g.append(m + (r - m) * np.maximum(1 - th / np.linalg.norm(r - m, axis=1, keepdims=True), 0.05))
            g.append(np.broadcast_to(m, ring.shape))
        else:
            g.append(np.broadcast_to(c, ring.shape))
        return np.stack(g[1:])

    lo, hi = cap(caps[0], 0)[::-1], cap(caps[1], 1)
    P = np.concatenate([lo, body, hi])
    tt = np.r_[np.zeros(len(lo)), ts, np.ones(len(hi))]
    m = _grid(P, _grid_uv(P, a, S.T[1] > 0), np.stack(np.broadcast_arrays(tt[:, None], a[None]), -1))
    m.surface = S
    return m


def _grid_uv(P, a, flip):
    seg = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
    v = np.r_[0, np.cumsum(np.maximum(seg, 1e-4))]
    v = v[-1] - v if flip else v
    per = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1)
    w = max(float(np.percentile(per, 75)), 1e-3)
    u = np.linspace(0, w, P.shape[1])
    return np.stack(np.broadcast_arrays(u[None], v[:, None]), -1)


def _lines(n, e):
    return np.unique(np.r_[0, np.linspace(e, 1 - e, n + 1), 1]) if n > 0 else np.array([0, 1.0])


def panel(
    surface,
    t=(0, 1),
    a=(-30, 30),
    thick=0.05,
    nt=2,
    na=4,
    edge=0.45,
    bevel=0.12,
    sink=0.04,
    puff=0.0,
    corners=None,
    disp=None,
    free=False,
):
    """Raised patch on a loft: pocket, pad, flap, open vest, toe cap. Border sinks into the loft, so no gap shows.

    corners=[(t, a)]*4 (start-left, start-right, end-right, end-left) gives a tapered outline.
    puff adds a pillow in the middle; disp(u, v) adds studs with u, v = 0..1 across and along the patch.
    free=True for cloth that hangs in the air (cape, long hair): the inside follows the shape too and gets painted.
    """
    U, V = _lines(na, bevel), _lines(nt, bevel)
    g, h = np.meshgrid(U, V)
    c = corners or [(t[0], a[0]), (t[0], a[1]), (t[1], a[1]), (t[1], a[0])]
    c = np.asarray(c, float)
    bl = lambda k: (c[0, k] * (1 - g) + c[1, k] * g) * (1 - h) + (c[3, k] * (1 - g) + c[2, k] * g) * h
    T, A = bl(0), bl(1)
    rim = np.minimum(np.minimum(g, 1 - g), np.minimum(h, 1 - h)) < 1e-9
    off = np.where(rim, thick * edge, thick + puff * np.sin(np.pi * g) * np.sin(np.pi * h))
    more = np.zeros(T.shape) if disp is None else disp(g, h) * np.ones(T.shape)
    if not free:
        more[rim] = 0  # the border stays on the body
    O = surface.point(T, A, off + more)
    pad = lambda M: np.pad(M, ((1, 1), (1, 1)) + ((0, 0),) * (M.ndim - 2), 'edge')
    B = pad(surface.point(T, A, (more if free else 0) - np.full(T.shape, float(sink))))
    P = B.copy()
    P[1:-1, 1:-1] = O
    R, C = P.shape[:2]
    X = pad(np.stack([T, A], -1))
    L = np.arange(R * C).reshape(R, C)
    loop = np.r_[L[0, :-1], L[:-1, -1], L[-1, :0:-1], L[:0:-1, 0]]
    k = len(loop)
    s1 = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
    s2 = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
    uv = np.stack(np.meshgrid(np.r_[0, np.cumsum(s1)], np.r_[0, np.cumsum(s2)]), -1)
    if surface.T[1] > 0:
        uv[..., 1] = uv[..., 1].max() - uv[..., 1]
    fan = np.stack([np.full(k - 2, loop[0]), loop[2:], loop[1:-1]], 1)
    core = (slice(1, -1), slice(1, -1))
    m = _grid(P, uv, X, back=(B[core], uv[core], X[core])) if free else _grid(P, uv, X, extra=[fan])
    m.surface = surface
    return m


def band(surface, t=(0.4, 0.5), thick=0.05, sides=16, nt=1, edge=0.45, sink=0.04, disp=None):
    """Closed strap around a loft: belt, cuff, knee strap, ribbed collar. t may be functions of the angle."""
    sides = _n(sides, 6)
    a = np.linspace(-180, 180, sides + 1)
    f = [np.vectorize(q)(a) if callable(q) else np.full(len(a), float(q)) for q in t]
    s = _lines(nt, 0.2)
    T = f[0][None] * (1 - s[:, None]) + f[1][None] * s[:, None]
    A = np.broadcast_to(a, T.shape)
    rim = ((s < 1e-9) | (s > 1 - 1e-9))[:, None]
    off = np.where(rim, thick * edge, thick) * np.ones_like(T)
    if disp is not None:
        off = off + np.where(rim, 0, disp(A, s[:, None] * np.ones_like(T)))
    O = surface.point(T, A, off)
    lo, hi = (surface.point(f[k], a, -sink)[None] for k in (0, 1))
    P = np.concatenate([lo, O, hi, lo])
    X = np.stack([np.concatenate([T[:1], T, T[-1:], T[:1]]), np.broadcast_to(a, (len(P), len(a)))], -1)
    m = _grid(P, _grid_uv(P, a, surface.T[1] > 0), X)
    m.surface = surface
    return m


def shell_cap(surface, start, thick=0.05, sides=24, rows=6, sink=0.05, disp=None):
    """Cap over the far end (t = 1) of a loft: hair, hood, helmet. start(angle) is the rim, e.g. a hairline."""
    sides, rows = _n(sides, 8), _n(rows, 3)
    a = np.linspace(-180, 180, sides + 1)
    t0 = np.vectorize(start)(a) if callable(start) else np.full(len(a), float(start))
    s = np.linspace(0, 1, rows + 1)
    T = t0[None] + (1 - t0)[None] * s[:, None]
    A = np.broadcast_to(a, T.shape)
    off = np.where(s[:, None] < 1e-9, thick * 0.4, thick) * np.ones_like(T)
    if disp is not None:
        off = off + disp(T, A) * (s[:, None] > 0)
    O = surface.point(T, A, off)
    c = surface.at(1.0)[0]
    ctr = O[-1][:-1].mean(0)
    top = ctr + surface.T * 0.22 * min(c[3], (c[4] + c[5]) / 2)
    rim = surface.point(t0, a, -sink)
    mid = np.broadcast_to(rim[:-1].mean(0), rim.shape)
    k = np.array([0.92, 0.7, 0.4])
    last = O[-1]
    q = np.sqrt(1 - k**2)[:, None, None]
    dome = ctr + (last - ctr) * k[:, None, None] + (top - ctr) * q
    P = np.concatenate([mid[None], rim[None], O, dome, np.broadcast_to(top, (1, *rim.shape))])
    tt = np.concatenate([t0[None], t0[None], T, np.ones((4, len(a)))])
    X = np.stack([tt, np.broadcast_to(a, tt.shape)], -1)
    m = _grid(P, _grid_uv(P, a, surface.T[1] > 0), X)
    m.surface = surface
    return m


def folds(seed=0, amount=0.03, n=7, t=(0, 1), width=0.05, wrap=1.0):
    """Cloth creases for loft(disp=...): n ridges across the limb between t[0] and t[1]."""
    r = np.random.default_rng(seed)
    K = [
        (r.uniform(*t), r.uniform(-180, 180), r.uniform(0.6, 1.25), r.uniform(-0.06, 0.06), r.uniform(0.7, 1.4))
        for _ in range(n)
    ]

    def fn(T, A):
        T = np.asarray(T, float)
        out = np.zeros(np.broadcast(T, A).shape)
        for tk, ak, k, sl, w in K:
            d = np.radians(A - ak)
            x = (T - tk - sl * np.sin(d)) / (width * w)
            out = out + k * (np.exp(-x * x) - 0.7 * np.exp(-((x - 1.5) ** 2))) * (
                (0.5 + 0.5 * np.cos(d)) ** (1.2 / wrap)
            )
        return amount * out * ramp(T, t[0] - 0.02, t[0] + 0.06) * ramp(T, t[1] + 0.02, t[1] - 0.06)

    return fn


# ---------------------------------------------------------------- free shapes


def tube(path, r=0.05, sides=6, rows=None, flat=1.0, up=None, closed=False, caps='round', power=2.0, smooth=True):
    """Sweep along a path. r: number, list (spread along the path) or function of t. flat < 1 makes a ribbon.

    up fixes the thin direction of a ribbon or track (vector or array per row); without it the frame never twists.
    """
    P = np.asarray(path, float)
    n = rows or max(len(P), 2 if len(P) == 2 else 3 * (len(P) - 1) + 1)
    sides = _n(sides, 3)
    n = n if callable(r) or not smooth or n < 5 else _n(n, 4)
    C = curve(P, n, closed) if smooth or len(P) == 2 else P
    n = len(C)
    t = np.arange(n) / (n if closed else n - 1)
    R = (
        np.array([r(q) for q in t], float)
        if callable(r)
        else np.interp(t, np.linspace(0, 1, np.size(r)), np.atleast_1d(r))
    )
    T = unit((np.roll(C, -1, 0) - np.roll(C, 1, 0)) if closed else np.gradient(C, axis=0))
    N = np.empty_like(C)
    if up is not None:
        U = np.broadcast_to(np.asarray(up, float), C.shape)
        N = unit(U - T * (U * T).sum(1, keepdims=True))
    else:
        g = np.eye(3)[np.abs(T[0]).argmin()]
        N[0] = unit(g - T[0] * (g @ T[0]))
        for i in range(1, n):
            N[i] = unit(N[i - 1] - T[i] * (N[i - 1] @ T[i]))
        if closed:
            e = N[-1] - T[0] * (N[-1] @ T[0])
            w = math.atan2(np.cross(N[0], e) @ T[0], N[0] @ e)
            a = -w * t
            N = N * np.cos(a)[:, None] + np.cross(T, N) * np.sin(a)[:, None]
    B = np.cross(T, N)
    a = np.linspace(-180, 180, sides + 1)
    th = np.radians(a)
    q = lambda x: np.sign(x) * np.abs(x) ** (2 / power)
    ring = lambda c, nn, bb, rr: c + rr * (q(np.cos(th))[:, None] * nn * flat + q(np.sin(th))[:, None] * bb)
    G = np.stack([ring(C[i], N[i], B[i], R[i]) for i in range(n)])
    tt = t
    if closed:
        G = np.concatenate([G, G[:1]])
        tt = np.r_[t, 1]
    else:
        k = 0.6 if caps == 'round' else 0
        lo = [np.broadcast_to(C[0] - T[0] * R[0] * k, G[0].shape)]
        hi = [np.broadcast_to(C[-1] + T[-1] * R[-1] * k, G[0].shape)]
        G = np.concatenate([lo, G, hi])
        tt = np.r_[0, t, 1]
    return _grid(G, _grid_uv(G, a, False), np.stack(np.broadcast_arrays(tt[:, None], a[None]), -1))


def lathe(profile, sides=20, arc=None):
    """Turn a profile [(radius, height), ...] around the Y axis. Ends are closed automatically."""
    p = [tuple(map(float, q)) for q in profile]
    if p[0][0] > 1e-9:
        p = [(0, p[0][1])] + p
    if p[-1][0] > 1e-9:
        p = p + [(0, p[-1][1])]
    sides = _n(sides, 5)
    a = np.linspace(-180, 180, sides + 1)
    th = np.radians(a)
    r = np.array([q[0] for q in p])[:, None]
    y = np.array([q[1] for q in p])[:, None]
    P = np.stack(np.broadcast_arrays(r * np.sin(th), y, r * np.cos(th)), -1)
    tt = np.linspace(0, 1, len(p))
    return _grid(P, _grid_uv(P, a, p[-1][1] > p[0][1]), np.stack(np.broadcast_arrays(tt[:, None], a[None]), -1))


def ball(r=1.0, sides=16, rows=10, centre=(0, 0, 0)):
    rows = _n(rows, 3)
    f = np.linspace(-90, 90, rows + 1)
    k = np.broadcast_to(np.asarray(r, float), 3)
    m = lathe(
        [
            (max(math.cos(math.radians(q)), 0) if 0 < i < rows else 0, math.sin(math.radians(q)))
            for i, q in enumerate(f)
        ],
        sides,
    )
    return m.scale(k).move(*centre).painted(None, crease=80)


def box(size=(1, 1, 1), bevel=0.08, seg=1, centre=(0, 0, 0)):
    """Rounded box. bevel in studs; seg 1 = chamfer, 2-3 = round."""
    h = np.broadcast_to(np.asarray(size, float), 3) / 2
    b = min(bevel, h.min() * 0.98)
    parts = []
    for ax in range(3):
        for sg in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            ln = []
            for q in (u, v):
                e = np.linspace(0, b, seg + 1) if b > 0 else np.array([0.0])
                ln.append(np.unique(np.round(np.r_[-h[q] + e, h[q] - e], 9)))
            g, k = np.meshgrid(ln[0], ln[1])
            P = np.empty((*g.shape, 3))
            P[..., u] = g
            P[..., v] = k
            P[..., ax] = sg * h[ax]
            inn = np.clip(P, -(h - b), h - b)
            P = inn + unit(P - inn) * b if b > 0 else P
            uv = np.stack([g if sg > 0 else -g, k], -1)
            R, C = g.shape
            L = np.arange(R * C).reshape(R, C)
            q = [L[:-1, :-1].ravel(), L[:-1, 1:].ravel(), L[1:, 1:].ravel(), L[1:, :-1].ravel()]
            F = np.vstack([np.stack(q[:3], 1), np.stack([q[0], q[2], q[3]], 1)])
            F = F if sg > 0 else F[:, ::-1]
            parts.append(Mesh(P.reshape(-1, 3), F, uv.reshape(-1, 2)))
    m = sum(parts[1:], parts[0])
    m.paints = [None]
    m.pid[:] = 0
    return m.move(*centre)


# ---------------------------------------------------------------- distance functions -> mesh


def sd_ball(P, c, r):
    return np.linalg.norm(
        (P - np.asarray(c, float)) / (np.broadcast_to(np.asarray(r, float), 3) / np.min(r)), axis=1
    ) * 1.0 - np.min(r)


def sd_box(P, c, half, r=0.0):
    q = np.abs(P - np.asarray(c, float)) - np.asarray(half, float) + r
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r


def sd_capsule(P, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    h = np.clip((P - a) @ d / (d @ d + 1e-12), 0, 1)
    return np.linalg.norm(P - a - h[:, None] * d, axis=1) - (ra + ((ra if rb is None else rb) - ra) * h)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)  # soft union


def smax(a, b, k):
    return -smin(-a, -b, k)  # soft cut: smax(a, -hole, k)


def hit(fn, start, direction, far=None, steps=500):
    """First point where a ray enters the solid fn(P) < 0 -> (point, outward normal), or None. Places props on sdf ground."""
    o, d = np.asarray(start, float), unit(direction)
    far = far or 2 * np.linalg.norm(o) + 1
    s = np.linspace(0, far, steps)
    k = np.nonzero(fn(o + d * s[:, None]) < 0)[0]
    if not len(k):
        return None
    a, b = s[max(k[0] - 1, 0)], s[k[0]]
    for _ in range(20):
        m = (a + b) / 2
        a, b = (m, b) if fn((o + d * m)[None])[0] > 0 else (a, m)
    p = o + d * b
    e = np.eye(3) * far * 2e-3
    return p, unit(fn(p + e) - fn(p - e))


def sdf_mesh(fn, lo, hi, cell=None, tris=None, passes=3):
    """Closed mesh where fn(P) < 0 is inside. Give cell size in studs, or a triangle budget."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    if tris:
        tris *= _detail[0] ** 2
        cell = float((hi - lo).max() / 28)
        for _ in range(passes):
            n = sdf_mesh(fn, lo, hi, cell).tris
            cell *= math.sqrt(max(n, 1) / tris)
    n = np.ceil((hi - lo) / cell).astype(int) + 3
    ax = [lo[k] - cell + np.arange(n[k]) * cell for k in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    D = np.concatenate([fn(q) for q in np.array_split(G.reshape(-1, 3), max(1, G.size // 1200000))]).reshape(n)
    c = n - 1
    acc_ = np.zeros((*c, 3))
    cnt = np.zeros(tuple(c))
    I = D < 0
    for e in range(3):
        o1, o2 = [k for k in range(3) if k != e]
        for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)):
            s0 = [slice(None)] * 3
            s0[o1] = slice(i, i + c[o1])
            s0[o2] = slice(j, j + c[o2])
            s1 = list(s0)
            s0[e] = slice(0, c[e])
            s1[e] = slice(1, c[e] + 1)
            a, b = D[tuple(s0)], D[tuple(s1)]
            x = (a < 0) != (b < 0)
            f = np.where(x, a / np.where(a == b, 1, a - b), 0)
            q = np.zeros((*c, 3))
            q[..., e] = f
            q[..., o1] = i
            q[..., o2] = j
            acc_ += q * x[..., None]
            cnt += x
    act = cnt > 0
    vid = np.full(tuple(c), -1)
    vid[act] = np.arange(act.sum())
    V = (np.argwhere(act) + acc_[act] / cnt[act][:, None]) * cell + lo - cell
    F = []
    for e in range(3):
        u, v = (e + 1) % 3, (e + 2) % 3
        s0 = [slice(1, -1)] * 3
        s0[e] = slice(0, -1)
        s1 = list(s0)
        s1[e] = slice(1, None)
        a, b = I[tuple(s0)], I[tuple(s1)]
        w = np.argwhere(a != b)
        fl = a[a != b]
        base = w + 1
        base[:, e] -= 1
        Q = []
        for i, j in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            z = base.copy()
            z[:, u] += i
            z[:, v] += j
            Q.append(vid[z[:, 0], z[:, 1], z[:, 2]])
        Q = np.stack(Q, 1)
        Q[~fl] = Q[~fl][:, ::-1]
        F.append(Q)
    Q = np.vstack(F)
    eps = cell * 0.05
    for _ in range(2):  # pull vertices onto the true surface
        g = np.stack([fn(V + eps * np.eye(3)[k]) - fn(V - eps * np.eye(3)[k]) for k in range(3)], 1) / (2 * eps)
        d = fn(V)
        V = V - np.clip(d / ((g**2).sum(1) + 1e-9), -cell / 2, cell / 2)[:, None] * g
    d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1) <= np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    T = np.where(d1[:, None], Q[:, [0, 1, 2, 0, 2, 3]], Q[:, [0, 1, 3, 1, 2, 3]]).reshape(-1, 3)
    m = _clean(Mesh(V, T))
    m.crease[:] = 60
    return unwrap(m)


def _components(n, a, b):
    """Connected groups of n things that are linked pairwise by a[i] - b[i]."""
    par = np.arange(n)
    while True:
        q = par.copy()
        np.minimum.at(q, a, par[b])
        np.minimum.at(q, b, par[a])
        q = q[q]
        if (q == par).all():
            return np.unique(par, return_inverse=True)[1].ravel()
        par = q


def _covered(uv, depth, w, comp, goal=1100):
    """Faces that lie under another face of the same group when the group is seen along its direction (an ear over the head)."""
    n = comp.max() + 1
    q, c = uv.reshape(-1, 2), np.repeat(comp, 3)
    lo, hi = np.full((n, 2), np.inf), np.full((n, 2), -np.inf)
    np.minimum.at(lo, c, q)
    np.maximum.at(hi, c, q)
    k = goal / math.sqrt((hi - lo).prod(1).sum() + 1e-12)  # pixels per unit
    size = np.ceil((hi - lo) * k).astype(int) + 2
    W = max(int(goal * 1.3), size[:, 0].max())
    at, x, y, row = np.zeros((n, 2)), 0, 0, 0
    for i in np.argsort(-size[:, 1]).tolist():  # groups side by side in one picture
        if x + size[i, 0] > W:
            x, y, row = 0, y + row, 0
        at[i] = x + 1, y + 1
        x, row = x + size[i, 0], max(row, size[i, 1])
    p = (uv - lo[comp][:, None]) * k + at[comp][:, None]
    P = np.dstack([p, -depth]).reshape(-1, 3)
    zb, tb, _, _ = rasterize(P, np.arange(len(P)).reshape(-1, 3), W, y + row + 1)
    mid = P.reshape(-1, 3, 3).mean(1)
    j = mid[:, 1].astype(int) * W + mid[:, 0].astype(int)
    top = tb[j]
    near = (w[top][:, :, None] == w[:, None, :]).any((1, 2)) | (top < 0)  # neighbours do not count
    return ~near & (comp[top] == comp) & (mid[:, 2] - zb[j] > 2 / k)


def unwrap(m, smooth=3):
    """Automatic UVs: group faces by main direction, flatten each connected group. For sdf_mesh and foreign meshes.
    Where a group would lie on top of itself, the lower part becomes a group of its own."""
    w = m.weld()[m.F]
    n = unit(m.face_normals())
    ax = np.vstack([np.eye(3), -np.eye(3)])
    lab = (n @ ax.T).argmax(1)
    m_ = len(m.F)
    e = np.sort(np.vstack([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1)
    f = np.tile(np.arange(m_), 3)
    k = e[:, 0] * (w.max() + 1) + e[:, 1]
    o = np.argsort(k, kind='stable')
    s = k[o][1:] == k[o][:-1]
    A, B = f[o][1:][s], f[o][:-1][s]
    for _ in range(smooth):
        v = np.zeros((m_, 6))
        np.add.at(v, (A, lab[B]), 1)
        np.add.at(v, (B, lab[A]), 1)
        lab = np.where(n @ ax.T < 0.34, -9, v + 2.2 * (n @ ax.T)).argmax(1)  # steeper than 70 degrees would be squashed
    T = np.array([[2, 1], [0, 2], [0, 1], [2, 1], [0, 2], [0, 1]])
    sg = np.array([[-1, -1], [1, 1], [1, -1], [1, -1], [1, -1], [-1, -1]])
    X = m.V[m.F]
    flat = np.take_along_axis(X, T[lab][:, None], 2) * sg[lab][:, None]
    depth = np.take_along_axis(X, (lab % 3)[:, None, None], 2)[..., 0] * np.where(lab < 3, 1, -1)[:, None]
    layer = np.zeros(m_, int)
    for i in range(6):
        ok = (lab[A] == lab[B]) & (layer[A] == layer[B])
        c = _components(m_, A[ok], B[ok])
        under = _covered(flat, depth, w, c)
        if not under.any() or i == 5:
            break
        a, b = A[ok], B[ok]
        for _ in range(3):  # no holes and no fringe
            v = np.bincount(np.r_[a, b], np.r_[under[b], under[a]], m_)
            under = under | (v > 1.5)
        layer[under] = i + 1
    u = np.unique(c)
    ids = np.array([next(_uid) for _ in u])
    key = m.F.ravel() * len(u) + np.repeat(c, 3)
    uq, inv = np.unique(key, return_inverse=True)
    vi, ci = uq // len(u), uq % len(u)
    r = Mesh(m.V[vi], inv.reshape(-1, 3), None, m.ta[vi], ids[c])
    L = lab[np.unique(c, return_index=True)[1]][ci]
    r.uv = np.take_along_axis(r.V, T[L], 1) * sg[L]
    r.pid = m.pid.copy()
    r.paints = list(m.paints)
    r.den = m.den.copy()
    r.crease = m.crease.copy()
    r.ao = m.ao.copy()
    r.Q = None if m.Q is None else m.Q[vi]
    r.vn = None if m.vn is None else m.vn[vi]
    return r


# ---------------------------------------------------------------- noise and paint canvas

_LAT = {}


def noise(P, freq=1.0, octaves=3, seed=0):
    """Smooth 3D noise, 0..1, average about 0.5."""
    if seed not in _LAT:  # each lattice point stores the 8 corners of its cell side by side
        L = np.random.default_rng(int(seed) + 11).random((32, 32, 32), np.float32)
        _LAT[seed] = np.stack(
            [np.roll(L, (-(c & 1), -(c >> 1 & 1), -(c >> 2)), (0, 1, 2)) for c in range(8)], -1
        ).reshape(-1, 8)
    L = _LAT[seed]
    Q = np.asarray(P, np.float32) * np.float32(freq) + np.float32(100.37)
    out = np.zeros(len(Q), np.float32)
    amp, tot = np.float32(1), 0.0
    for _ in range(octaves):
        g = np.floor(Q)
        f = Q - g
        f *= f * (3 - 2 * f)
        i = g.astype(np.int32) & 31
        v = L[(i[:, 0] * 32 + i[:, 1]) * 32 + i[:, 2]]
        v = v[:, :4] + (v[:, 4:] - v[:, :4]) * f[:, 2:]
        v = v[:, :2] + (v[:, 2:] - v[:, :2]) * f[:, 1:2]
        out += amp * (v[:, 0] + (v[:, 1] - v[:, 0]) * f[:, 0])
        tot += float(amp)
        amp *= np.float32(0.5)
        Q = Q * np.float32(2.03) + np.float32(7.1)
    return np.clip((out / np.float32(tot) - 0.5) * 1.5 + 0.5, 0, 1)


class Canvas:
    """What a paint function receives: one entry per texel. P position, N normal, t along, a angle in degrees."""

    def __init__(c, P, N, t, a):
        c.P, c.N, c.t, c.a, c.n = P, N, t, a, len(P)
        c.x, c.y, c.z = P[:, 0], P[:, 1], P[:, 2]
        c.color = np.full((c.n, 3), 0.7)
        c.rough = np.full(c.n, 0.8)
        c.metal = np.zeros(c.n)
        c.height = np.zeros(c.n)
        c.glow = np.zeros((c.n, 3))
        c.fine = None  # normals of a finer surface, see detail()
        c.rest = P  # places before a cloth simulation moved them, see detail()
        c.bend = np.zeros(c.n)  # > 0 on its ridges, < 0 in its grooves

    def detail(c, source):
        """Bring back what the light mesh lost: normals of the fine surface go into the normal map, c.bend tells ridges from grooves."""
        c.fine, c.bend, c.rest = source.at(c.P, c.N)
        return c

    def fill(c, color, rough=0.8, metal=0.0, vary=0.06, freq=3.0):
        """Base colour with a little large-scale variation so that it does not look like plastic."""
        k = 1 + vary * 2 * (noise(c.P, freq, 3, 5) - 0.5)
        c.color = np.clip(rgb(color)[None] * k[:, None], 0, 1)
        c.rough[:] = rough
        c.metal[:] = metal
        return c

    def over(c, mask, color=None, rough=None, metal=None, height=None, glow=None):
        """Blend new values in where mask (0..1) is high. height in studs shapes the normal map.

        glow makes the spot emit light: a number 0..1 keeps the colour of the spot, a colour also paints it. Roblox
        multiplies emission with the colour map, so a dark spot stays dark however strongly it glows.
        """
        number = isinstance(glow, (int, float))
        color = glow if color is None and not number else color
        m = np.clip(np.asarray(mask, float), 0, 1)
        m = np.broadcast_to(m, c.n)
        if color is not None:
            q = np.asarray(color) if np.ndim(color) == 2 else rgb(color)
            c.color = c.color * (1 - m[:, None]) + q * m[:, None]
        if rough is not None:
            c.rough = c.rough * (1 - m) + rough * m
        if metal is not None:
            c.metal = c.metal * (1 - m) + metal * m
        if height is not None:
            c.height = c.height + np.asarray(height) * m
        if glow is not None:
            own = c.color / np.maximum(c.color.max(1, keepdims=True), 0.05)
            c.glow = c.glow * (1 - m[:, None]) + (own * glow if number else rgb(glow)) * m[:, None]
        return c

    def noise(c, freq=2.0, octaves=3, seed=0, stretch=(1, 1, 1)):
        return noise(c.P * np.asarray(stretch, float), freq, octaves, seed)

    def band(c, x, lo, hi, soft=0.01):
        return ramp(x, lo - soft, lo + soft) * ramp(x, hi + soft, hi - soft)

    def line(c, x, at, width=0.02, soft=None):
        s = soft or width * 0.5
        d = np.min([np.abs(x - q) for q in np.atleast_1d(at)], axis=0)
        return ramp(d, width / 2 + s, width / 2 - s * 0.5)

    def near(c, point, r, soft=0.02):
        r = np.broadcast_to(np.asarray(r, float), 3)
        d = np.linalg.norm((c.P - np.asarray(point, float)) / r, axis=1)
        s = soft / r.min()
        return ramp(d, 1 + s, 1 - s)

    def cloth(c, weave=0.12, freq=34.0, folds_=0.008, fold_freq=2.4):
        """Weave (weave = steepness 0..1) plus soft creases (folds_ in studs) in the normal map."""
        f = 1 - np.exp(-(((noise(c.P * np.array([1, 0.45, 1]), fold_freq, 2, 21) - 0.5) / 0.13) ** 2))
        c.height = c.height + folds_ * f + weave / freq * (noise(c.P, freq, 1, 3) - 0.5)
        c.color = np.clip(c.color * (0.93 + 0.12 * f)[:, None], 0, 1)
        return c

    def stitch(c, x, along, at, pitch=0.07, width=0.016, color=None, height=0.006):
        """Dashed seam where x == at, dashes counted along `along` (both in the same unit)."""
        m = c.line(x, at, width) * ramp(np.abs(((along / pitch) % 1) - 0.5), 0.42, 0.3)
        return c.over(m, color, height=height)

    def stamp(
        c,
        img,
        centre,
        size,
        facing=(0, 0, 1),
        up=(0, 1, 0),
        depth=None,
        rough=None,
        metal=None,
        height=None,
        glow=False,
        turn=0,
    ):
        """Project an RGBA picture onto the surface from `facing`. size = width in studs. depth limits how deep it reaches."""
        im = np.asarray(img.convert('RGBA'), np.float32) / 255
        h, w = im.shape[:2]
        f = unit(facing)
        u = np.asarray(up, float)
        u = unit(u - f * (u @ f))
        r = np.cross(u, f)
        if turn:
            q = rot(f, turn)
            u, r = q @ u, q @ r
        d = c.P - np.asarray(centre, float)
        X = (d @ r) / size + 0.5
        Y = 0.5 - (d @ u) / (size * h / w)
        ok = (X > 0) & (X < 1) & (Y > 0) & (Y < 1) & (c.N @ f > 0.12)
        if depth:
            ok &= np.abs(d @ f) < depth
        if not ok.any():
            return c
        fx, fy = X[ok] * w - 0.5, Y[ok] * h - 0.5
        i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
        a, b = (fx - i)[:, None], (fy - j)[:, None]
        g = lambda y, x: im[y.clip(0, h - 1), x.clip(0, w - 1)]
        s = (g(j, i) * (1 - a) + g(j, i + 1) * a) * (1 - b) + (g(j + 1, i) * (1 - a) + g(j + 1, i + 1) * a) * b
        m = np.zeros(c.n)
        m[ok] = s[:, 3]
        col = np.zeros((c.n, 3))
        col[ok] = s[:, :3]
        c.over(m, col, rough, metal, height)
        if glow:
            c.glow = c.glow * (1 - m[:, None]) + col * m[:, None]
        return c


def picture(w, h, draw, blur=0):
    """RGBA picture for stamp(): draw(d, s) gets an ImageDraw at 4x size, s = scale factor."""
    s = 4
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), s)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur * s))
    return im.resize((w, h), Image.LANCZOS)


# ---------------------------------------------------------------- raster, occlusion


def rasterize(P, F, W, H):
    """Triangle id and barycentrics per pixel. P = (x, y, depth); the smallest depth wins. Big pictures are done in strips to save memory."""
    if W * H > 1500000:
        n = -(-W * H // 1000000)
        e = np.linspace(0, H, n + 1).astype(int)
        T = P[:, 1][F]
        lo, hi = T.min(1), T.max(1)
        out = [np.empty(W * H, d) for d in (np.float32, np.int32, np.float32, np.float32)]
        for a, b in zip(e, e[1:]):
            k = np.nonzero((hi >= a) & (lo <= b))[0]
            r = (
                rasterize(P - [0, a, 0], F[k], W, b - a)
                if len(k)
                else (np.full(W * (b - a), np.inf), np.full(W * (b - a), -1), 0, 0)
            )
            if len(k):
                r[1][r[1] >= 0] = k[r[1][r[1] >= 0]]
            for o, q in zip(out, r):
                o[a * W : b * W] = q
        return out
    T = P[F].astype(np.float64)
    x, y, z = T[..., 0], T[..., 1], T[..., 2]
    d = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    r0 = np.ceil(y.min(1) - 0.5).clip(0, H).astype(np.int64)
    r1 = np.floor(y.max(1) - 0.5).clip(-1, H - 1).astype(np.int64)
    g = np.nonzero((np.abs(d) > 1e-12) & (r1 >= r0))[0]
    n = (r1 - r0 + 1)[g]
    t = np.repeat(g, n)
    row = np.arange(len(t)) - np.repeat(np.cumsum(n) - n, n) + r0[t]
    yc = row + 0.5
    xl, xr = np.full(len(t), np.inf), np.full(len(t), -np.inf)
    for i, j in ((0, 1), (1, 2), (2, 0)):
        ya, yb = y[t, i], y[t, j]
        dy = yb - ya
        on = (np.minimum(ya, yb) <= yc) & (yc <= np.maximum(ya, yb)) & (np.abs(dy) > 1e-12)
        q = x[t, i] + (yc - ya) / np.where(dy == 0, 1, dy) * (x[t, j] - x[t, i])
        xl = np.where(on, np.minimum(xl, q), xl)
        xr = np.where(on, np.maximum(xr, q), xr)
    ok = xr >= xl
    t, row, xl, xr = t[ok], row[ok], xl[ok], xr[ok]
    c0 = np.ceil(xl - 0.5).clip(0, W).astype(np.int64)
    c1 = np.floor(xr - 0.5).clip(-1, W - 1).astype(np.int64)
    n = (c1 - c0 + 1).clip(0)
    t = np.repeat(t, n)
    row = np.repeat(row, n)
    col = np.arange(len(t)) - np.repeat(np.cumsum(n) - n, n) + np.repeat(c0, n)
    fx, fy, D = col + 0.5, row + 0.5, d[t]
    b1 = ((fx - x[t, 0]) * (y[t, 2] - y[t, 0]) - (x[t, 2] - x[t, 0]) * (fy - y[t, 0])) / D
    b2 = ((x[t, 1] - x[t, 0]) * (fy - y[t, 0]) - (fx - x[t, 0]) * (y[t, 1] - y[t, 0])) / D
    Z = z[t, 0] * (1 - b1 - b2) + z[t, 1] * b1 + z[t, 2] * b2
    idx = row * W + col
    o = np.argsort(-Z, kind='stable')
    win = np.full(W * H, -1, np.int64)
    win[idx[o]] = o
    hit = np.nonzero(win >= 0)[0]
    w = win[hit]
    zb = np.full(W * H, np.inf)
    tb = np.full(W * H, -1, np.int64)
    u, v = np.zeros(W * H), np.zeros(W * H)
    zb[hit], tb[hit], u[hit], v[hit] = Z[w], t[w], b1[w], b2[w]
    return zb, tb, u, v


def _tangents(P, N, UV):
    """Tangent and side sign per corner of a triangle soup, averaged over the corners that share place, normal and UV."""
    e1, e2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]
    p1, p2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    d = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    s = np.where(d < 0, -1.0, 1.0)[:, None]
    T, B = (p1 * e2[:, 1:2] - p2 * e1[:, 1:2]) * s, -(p2 * e1[:, :1] - p1 * e2[:, :1]) * s
    K = np.c_[np.round(P.reshape(-1, 3) * 1e5), np.round(N.reshape(-1, 3) * 1e3), np.round(UV.reshape(-1, 2) * 1e6)]
    i = np.unique(K, axis=0, return_inverse=True)[1].ravel()
    n = N.reshape(-1, 3)
    t = unit(T)
    t = np.repeat(t, 3, 0)
    t = t - n * (n * t).sum(1, keepdims=True)
    t = unit(np.stack([np.bincount(i, t[:, k]) for k in range(3)], 1)[i])
    g = np.where((np.cross(n, t) * np.repeat(B, 3, 0)).sum(1) < 0, -1.0, 1.0)
    return t.reshape(-1, 3, 3), g.reshape(-1, 3)


def sphere_dirs(n):
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    p = i * math.pi * (1 + 5**0.5)
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(p), z, r * np.sin(p)], 1)


def visibility(V, F, P, N=None, dirs=40, res=320, ground=None):
    """Share of the sky that each point sees (1 = open, 0 = buried). Used for baked shading and hole checks."""
    lo, hi = V.min(0), V.max(0)
    c = (lo + hi) / 2
    R = np.linalg.norm(hi - lo) / 2 + 1e-9
    s = res / (2 * R)
    bias = 2.2 / s
    num, den = np.zeros(len(P)), np.zeros(len(P)) + 1e-9
    for d in sphere_dirs(dirs):
        w = np.ones(len(P)) if N is None else np.maximum(N @ d, 0)
        if ground is not None and d[1] < -0.05:
            den += w * 0.35
            continue
        u = unit(np.cross(d, [0, 1, 0] if abs(d[1]) < 0.9 else [1, 0, 0]))
        v = np.cross(d, u)
        M = np.stack([u, v, -d], 1)
        A = (V - c) @ M
        A[:, :2] = A[:, :2] * s + res / 2
        z = rasterize(A, F, res, res)[0].reshape(res, res)
        B = (P - c) @ M
        x = (B[:, 0] * s + res / 2).astype(int).clip(0, res - 1)
        y = (B[:, 1] * s + res / 2).astype(int).clip(0, res - 1)
        num += w * (B[:, 2] <= z[y, x] + bias)
        den += w
    return num / den


# ---------------------------------------------------------------- model: atlas, bake, export

R15 = {
    'Root': None,
    'HumanoidRootNode': 'Root',
    'LowerTorso': 'HumanoidRootNode',
    'UpperTorso': 'LowerTorso',
    'Head': 'UpperTorso',
    'LeftUpperArm': 'UpperTorso',
    'LeftLowerArm': 'LeftUpperArm',
    'LeftHand': 'LeftLowerArm',
    'RightUpperArm': 'UpperTorso',
    'RightLowerArm': 'RightUpperArm',
    'RightHand': 'RightLowerArm',
    'LeftUpperLeg': 'LowerTorso',
    'LeftLowerLeg': 'LeftUpperLeg',
    'LeftFoot': 'LeftLowerLeg',
    'RightUpperLeg': 'LowerTorso',
    'RightLowerLeg': 'RightUpperLeg',
    'RightFoot': 'RightLowerLeg',
}


def _pack(sizes, pad):
    """Skyline packing of (w, h) boxes into the unit square. Returns scale, positions, rotated flags."""
    S = np.asarray(sizes, float)
    rotd = S[:, 1] > S[:, 0]
    B = np.where(rotd[:, None], S[:, ::-1], S)
    order = np.lexsort((-B[:, 0], -B[:, 1]))

    def fit(k):
        X, Y, E, pos, D = (
            [0.0],
            [0.0],
            [1.0],
            np.zeros_like(B),
            (B * k + 2 * pad).tolist(),
        )  # skyline steps: start, height, end
        for i in order:
            w, h = D[i]
            best = None
            for j, x in enumerate(X):
                if x + w > 1 + 1e-9:
                    break
                if best and Y[j] >= best[1] - 1e-9:
                    continue
                y, q = Y[j], j + 1
                while q < len(X) and X[q] < x + w - 1e-9:
                    y = max(y, Y[q])
                    q += 1
                if y + h <= 1 + 1e-9 and (best is None or y < best[1] - 1e-9):
                    best = x, y, j, q
            if best is None:
                return None
            x, y, j, q = best
            pos[i] = x + pad, y + pad
            e, z = E[q - 1], Y[q - 1]
            rest = e - x - w > 1e-9
            X[j:q], Y[j:q], E[j:q] = [x, x + w][: 1 + rest], [y + h, z][: 1 + rest], [x + w, e][: 1 + rest]
            if j and abs(Y[j - 1] - Y[j]) < 1e-9:
                E[j - 1] = E[j]
                del X[j], Y[j], E[j]
        return pos

    lo, hi = 0.0, min(1 / max(B.max(), 1e-9), 1 / math.sqrt(B.prod(1).sum()))
    best, k = None, hi * 0.85
    while hi - lo > 0.002 * hi and hi > 1e-6:
        p = fit(k)
        if p is None:
            hi = k
        else:
            lo, best = k, p
        k = (lo + hi) / 2
    if best is None:
        raise ValueError('charts do not fit the atlas: raise the texture size or lower the density')
    return lo, best, rotd


def _bleed(mask, n):
    """For every pixel the flat index of the nearest covered pixel within n steps (itself where covered)."""
    H, W = mask.shape
    ix = np.where(mask, np.arange(H * W, dtype=np.int32).reshape(H, W), -1)
    for _ in range(n):
        src = ix.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(src, (dy, dx), (0, 1))
            ix = np.where(ix < 0, m, ix)
    return np.where(ix < 0, np.arange(H * W, dtype=np.int32).reshape(H, W), ix)


def _even(v, P, N, cell, part):
    """Smooth shading values between neighbours in space. A blur of the picture would mix pieces that only lie side by
    side in the atlas, and single triangles would show up as spots."""
    out = np.zeros(len(v))
    side = ((N > 0) @ [1, 2, 4]) + 8 * part
    for o in ((0.1, 0.2, 0.3), (0.6, 0.2, 0.8), (0.1, 0.7, 0.8), (0.6, 0.7, 0.3)):
        q = np.floor(P / cell + o).astype(np.int64)
        q -= q.min(0)
        d = q.max(0) + 1
        key = ((q[:, 0] * d[1] + q[:, 1]) * d[2] + q[:, 2]) * (side.max() + 1) + side
        _, i = np.unique(key, return_inverse=True)
        i = i.ravel()
        out += (np.bincount(i, v) / np.bincount(i))[i]
    return out / 4


class Model:
    """Named parts plus texture atlases. Every part becomes one mesh (one MeshPart in Studio)."""

    def __init__(s, name='model', solid=None):
        """solid: do visible meshes collide? Default: only if there are no colliders. False for things nobody touches."""
        s.name = name
        s.solid = solid
        s.parts = {}
        s.inst = []
        s.walls = []
        s.joints = None
        s.img = {}
        s.report = {}

    def add(s, name, mesh, bone=None, material='main', soft=0.0, origin=(0, 0, 0), placed=True, shades=True):
        """One mesh of the file. material: parts with the same material share one atlas.

        Characters: bone = R15 bone name, soft = studs around its joint over which it bends with the parent (0 = rigid).
        Props: origin = pivot, e.g. the axle of a wheel or the hinge of a door. placed=False = library part that only
        shows up through copy_of(), modelled around the origin with +Y up and +Z forward. shades=False = throws no baked
        shadow on other parts: for hair, jewellery and everything that swings, or its shadow stays behind as a stripe.
        """
        if name in s.parts:
            s.parts[name]['mesh'] = s.parts[name]['mesh'] + mesh
        else:
            s.parts[name] = dict(
                mesh=mesh,
                bone=bone,
                mat=material,
                soft=soft,
                org=np.asarray(origin, float),
                placed=placed,
                shades=shades,
            )
        return s

    def collider(s, size, centre, turn=0.0):
        """Invisible box that players collide with. Large or walk-through props need a few of these instead of precise mesh collision."""
        s.walls.append((box(size, 0), rot('y', turn), np.asarray(centre, float)))
        return s

    def copy_of(s, name, part, origin=(0, 0, 0), up=(0, 1, 0), forward=(0, 0, 1), scale=1.0):
        """Place a part again at another spot (repeated props). origin is where the pivot of the part goes, forward is its +Z."""
        u = unit(up)
        f = np.asarray(forward, float)
        f = f - u * (f @ u)
        f = unit(f if np.linalg.norm(f) > 1e-6 else np.cross(u, [1, 0, 0]))
        M = np.eye(4)
        M[:3, :3] = np.stack([np.cross(u, f), u, f], 1) * scale
        M[:3, 3] = origin
        s.inst.append(dict(name=name, part=part, M=M))
        return s

    def resize(s, k):
        """Scale the whole model, placed copies and colliders included, for example from radii to studs."""
        for p in s.parts.values():
            p['mesh'].scale(k)
            p['org'] = p['org'] * k
        for i in s.inst:
            i['M'] = i['M'].copy()
            i['M'][:3, 3] *= k
        s.walls = [(b.scale(k), r, c * k) for b, r, c in s.walls]
        return s

    def rig(s, joints):
        s.joints = {k: np.asarray(v, float) for k, v in joints.items()}
        return s

    @property
    def tris(s):
        return sum(p['mesh'].tris for p in s.parts.values() if p['placed']) + sum(
            s.parts[i['part']]['mesh'].tris for i in s.inst
        )

    def _all(s, parts):
        m = [p['mesh'] for p in parts]
        o = np.cumsum([0] + [len(q.V) for q in m])
        return np.vstack([q.V for q in m]), np.vstack([q.F + k for q, k in zip(m, o)])

    def bake(s, size=1024, ao=0.55, draft=False, ss=2, pad=3, dirs=40, ground=None, sizes=None):
        """Pack UVs, run every paint function, add soft contact shading (ao 0..1), make the maps. draft = about 4x faster."""
        if draft:
            ss, dirs = 1, 14
        full_ss = ss
        for mat in dict.fromkeys(p['mat'] for p in s.parts.values()):
            ss = (
                1 if (sizes or {}).get(mat, size) >= 2048 else full_ss
            )  # big maps are sharp enough without oversampling
            n = (sizes or {}).get(mat, size)
            ps = [p for p in s.parts.values() if p['mat'] == mat]

            def charts():
                out = {}
                for p in ps:
                    m = p['mesh']
                    ids, inv = np.unique(m.ch, return_inverse=True)
                    inv = inv.ravel()
                    q = m.uv[m.F].reshape(-1, 2)
                    w = np.repeat(inv, 3)
                    lo, hi, d = np.full((len(ids), 2), np.inf), np.full((len(ids), 2), -np.inf), np.zeros(len(ids))
                    np.minimum.at(lo, w, q)
                    np.maximum.at(hi, w, q)
                    np.maximum.at(d, inv, m.den)
                    for i, c in enumerate(ids.tolist()):
                        out.setdefault(c, (lo[i], np.maximum(hi[i] - lo[i], 1e-4), math.sqrt(max(d[i], 1e-3))))
                return out

            box_ = charts()
            goal = 0.5 * math.sqrt(sum(np.prod(e) * d * d for _, e, d in box_.values()) / 0.75)
            cut = {}
            for p in ps:  # rails and ropes: cut long strips, or one of them would shrink the whole atlas
                m = p['mesh']
                mid = m.uv[m.F].mean(1)
                for c in np.unique(m.ch).tolist():
                    lo, e, d = box_[c]
                    ax = int(e.argmax())
                    q = math.ceil(e[ax] * d / goal)
                    if q > 1:
                        f = m.ch == c
                        m.ch[f] = [
                            cut.setdefault((c, i), next(_uid))
                            for i in np.clip((mid[f, ax] - lo[ax]) / e[ax] * q, 0, q - 1).astype(int).tolist()
                        ]
            box_ = charts()
            ids = list(box_)
            lo, e, d = (np.array([box_[c][i] for c in ids]) for i in range(3))
            sq = np.minimum(1, goal / (e * d[:, None]))
            k, pos, rotd = _pack(e * sq * d[:, None], pad / n)
            used = (e * sq * d[:, None] * k).prod(1).sum()
            order = np.argsort(ids)
            for p in ps:
                m = p['mesh']
                I = order[np.searchsorted(np.array(ids)[order], m.ch)]
                q = (m.uv[m.F] - lo[I][:, None]) * sq[I][:, None]
                r = rotd[I]
                q[r] = np.stack([q[r][..., 1], (e * sq)[I][r][:, None, 0] - q[r][..., 0]], -1)
                p['uv'] = q * (d[I] * k)[:, None, None] + pos[I][:, None]
                p['N'] = m.normals()
            R = n * ss
            seen = set()
            UV, PP, NN, QP, QN, TA, PI, AO, PX, fns = [], [], [], [], [], [], [], [], [], []
            for j, p in enumerate(ps):
                m = p['mesh']
                ids_ = np.unique(m.ch)
                fr = np.isin(m.ch, [c for c in ids_ if c not in seen]) & (m.den > 0)
                same = np.sort(
                    (m.uv[m.F] * 8192).round().astype(np.int64) @ [1, 1 << 30], 1
                )  # a mirrored copy in the same
                once = np.zeros(len(m.F), bool)  # part lies on the same texels: only the first one is painted
                once[np.unique(np.c_[m.ch, same], axis=0, return_index=True)[1]] = True
                fr &= once
                seen |= set(ids_.tolist())
                UV.append(p['uv'][fr])
                PP.append(m.V[m.F][fr])
                NN.append(p['N'][fr])
                q = m.painted_at()
                QP.append(q.V[q.F][fr])
                QN.append((p['N'] if q is m else q.normals())[fr])
                TA.append(m.ta[m.F][fr])
                PI.append(m.pid[fr] + len(fns))
                AO.append(m.ao[fr])
                PX.append(np.full(fr.sum(), j))
                fns += m.paints
            UV, PP, NN, QP, QN, TA, PI, AO, PX = map(np.concatenate, (UV, PP, NN, QP, QN, TA, PI, AO, PX))
            F = np.arange(len(UV) * 3).reshape(-1, 3)
            TG, SG = _tangents(QP, QN, UV)
            fine = None
            ras = lambda r_: rasterize(np.c_[UV.reshape(-1, 2) * r_, np.zeros(len(F) * 3)], F, r_, r_)
            _, tb, b1, b2 = ras(R)
            hit = np.nonzero(tb >= 0)[0]
            t = tb[hit]
            B = np.stack([1 - b1[hit] - b2[hit], b1[hit], b2[hit]], 1).astype(np.float32)[..., None]
            del b1, b2
            col, glow = np.zeros((len(hit), 3), np.float32), np.zeros((len(hit), 3), np.float32)
            ro, me, he = (np.zeros(len(hit), np.float32) for _ in range(3))
            pt = PI[t]
            for i in np.unique(pt):
                for g in np.array_split(
                    np.nonzero(pt == i)[0], (pt == i).sum() // 200000 + 1
                ):  # small batches keep memory low
                    f, w = t[g], B[g]
                    ta = (TA[f] * w).sum(1)
                    c = Canvas((QP[f] * w).sum(1), unit((QN[f] * w).sum(1)), ta[:, 0], ta[:, 1])
                    if fns[i]:
                        fns[i](c)
                    col[g], ro[g], me[g], he[g], glow[g] = c.color, c.rough, c.metal, c.height, c.glow
                    if c.fine is not None:  # slope of the fine surface against the light one
                        if fine is None:
                            fine = np.zeros((len(hit), 2), np.float32)
                        T = unit((TG[f] * w).sum(1))
                        z = np.maximum((c.fine * c.N).sum(1), 0.3)
                        fine[g, 0] = (c.fine * T).sum(1) / z
                        fine[g, 1] = (c.fine * np.cross(c.N, T)).sum(1) * SG[f, 0] / z
            mask = tb.reshape(R, R) >= 0
            near = _bleed(mask, pad * ss + 1)

            def full(v):
                im = np.zeros((R * R,) + v.shape[1:], np.float32)
                im[hit] = v
                return im[near]

            down = lambda im: im.reshape((n, ss, n, ss) + im.shape[2:]).mean((1, 3))
            C, Ro, Me, G = down(full(col)), down(full(ro)), down(full(me)), down(full(glow))
            if ao:
                r_ = max(256, n // 2)
                _, tq, c1, c2 = ras(r_)
                h_ = np.nonzero(tq >= 0)[0]
                f = tq[h_]
                w = np.stack([1 - c1[h_] - c2[h_], c1[h_], c2[h_]], 1)[..., None]
                Nq = unit((NN[f] * w).sum(1))
                Q = (PP[f] * w).sum(1)
                vis = np.ones(len(f))
                on = np.array([p['placed'] for p in ps])[PX[f]]
                if on.any():
                    V, Fv = s._all([p for p in s.parts.values() if p['placed'] and p.get('shades', True)])
                    vis[on] = visibility(V, Fv, Q[on], Nq[on], dirs, ground=ground)
                for j, p in enumerate(ps):  # library parts only shade themselves
                    own = PX[f] == j
                    if not p['placed'] and own.any():
                        vis[own] = visibility(p['mesh'].V, p['mesh'].F, Q[own], Nq[own], max(dirs // 2, 12), 160)
                vis = _even(vis, Q, Nq, 5 / (float(k) * r_), PX[f])
                im = np.zeros(r_ * r_, np.float32)
                im[h_] = 1 - (1 - vis) * AO[f]
                im = im[_bleed(tq.reshape(r_, r_) >= 0, 5)]
                A = (
                    np.asarray(
                        Image.fromarray((im.clip(0, 1) * 255).astype(np.uint8))
                        .filter(ImageFilter.GaussianBlur(0.8))
                        .resize((n, n), Image.BILINEAR)
                    )
                    / 255
                )
                C = (
                    C * (1 - ao * (1 - G.max(-1)) * (1 - np.clip(A * 1.15, 0, 1)) ** 1.1)[..., None]
                )  # glow stays bright
            J = UV * R
            e1, e2 = J[:, 1] - J[:, 0], J[:, 2] - J[:, 0]
            p1, p2 = PP[:, 1] - PP[:, 0], PP[:, 2] - PP[:, 0]
            dt = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
            dt = np.where(np.abs(dt) < 1e-9, 1e-9, dt)[:, None]
            lx = np.linalg.norm((p1 * e2[:, 1:2] - p2 * e1[:, 1:2]) / dt, axis=1)
            ly = np.linalg.norm((p2 * e1[:, :1] - p1 * e2[:, :1]) / dt, axis=1)
            Hm = full(he)
            L = np.ones((2, R * R), np.float32)
            L[0, hit], L[1, hit] = np.maximum(lx[t], 1e-6), np.maximum(ly[t], 1e-6)
            gx = (np.roll(Hm, -1, 1) - np.roll(Hm, 1, 1)) / 2 / L[0].reshape(R, R)
            gy = (np.roll(Hm, -1, 0) - np.roll(Hm, 1, 0)) / 2 / L[1].reshape(R, R)
            gx[~mask] = 0
            gy[~mask] = 0
            if fine is not None:
                q = full(fine)
                gx, gy = gx - q[..., 0], gy + q[..., 1]
            nm = down(np.stack([-np.clip(gx, -2, 2), np.clip(gy, -2, 2), np.ones_like(gx)], -1))
            nm = unit(nm)
            u8 = lambda q: (np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8)
            s.img[mat] = dict(
                color=Image.fromarray(u8(C)),
                normal=Image.fromarray(u8(nm * 0.5 + 0.5)),
                roughness=Image.fromarray(u8(Ro)),
                metalness=Image.fromarray(u8(Me)),
            )
            if G.max() > 0.02:
                s.img[mat]['emissive'] = Image.fromarray(u8(G))
            s.report[mat] = dict(size=n, uv_fill=round(float(used), 2), texels_per_stud=round(float(k) * n, 1))
        return s

    def _weights(s, p, names):
        V, b = p['mesh'].V, p['bone']
        if p.get('W') is not None:  # ready-made weights, see rig.py
            W = np.zeros((len(V), len(names)))
            for i, n in enumerate(
                ['LowerTorso', 'UpperTorso', 'Head']
                + [
                    a + q
                    for a in ('Left', 'Right')
                    for q in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot')
                ]
            ):
                W[:, names.index(n)] = p['W'][:, i]
            o = np.argsort(-W, 1)[:, :4]
            w = np.take_along_axis(W, o, 1)
            return np.where(w > 0, o, 0), w / w.sum(1, keepdims=True)
        W = np.zeros((len(V), len(names)))
        ix = {n: i for i, n in enumerate(names)}
        W[:, ix[b]] = 1
        r = p['soft']
        if r > 0:  # own joint follows the parent; limbs also hand over to the next bone, the torso never does
            nxt = [k for k, q in R15.items() if q == b]
            for ch in [b] + (nxt if len(nxt) == 1 else []):
                pr = R15[ch]
                if pr in (None, 'Root', 'HumanoidRootNode'):
                    continue
                kids = [k for k, q in R15.items() if q == ch]
                tip = (
                    np.mean([s.joints[k] for k in kids], 0)
                    if kids
                    else s.joints[ch] + (s.joints[ch] - s.joints[pr]) * 0.5
                )
                x = (V - s.joints[ch]) @ unit(tip - s.joints[ch])
                w = ramp(x, -r, r)
                if ch == b:
                    W[:, ix[pr]] = 1 - w
                    W[:, ix[b]] = w
                else:
                    W[:, ix[ch]] = w * W[:, ix[b]]
                    W[:, ix[b]] *= 1 - w
        o = np.argsort(-W, 1)[:, :4]
        w = np.take_along_axis(W, o, 1)
        w[w < 0.01] = 0
        return np.where(w > 0, o, 0), w / w.sum(1, keepdims=True)

    def save(s, path, maps=True):
        """Write the .glb, one PNG per map for SurfaceAppearance and, for props, a script that finishes the import in Studio."""
        bn, views, accs = bytearray(), [], []

        def view(raw, target=None):
            while len(bn) % 4:
                bn.append(0)
            views.append(
                {'buffer': 0, 'byteOffset': len(bn), 'byteLength': len(raw), **({'target': target} if target else {})}
            )
            bn.extend(raw)
            return len(views) - 1

        def acc(A, comp, typ, target=None, mm=False):
            d = {'bufferView': view(A.tobytes(), target), 'componentType': comp, 'count': len(A), 'type': typ}
            if mm:
                d['min'], d['max'] = [float(q) for q in A.min(0)], [float(q) for q in A.max(0)]
            accs.append(d)
            return len(accs) - 1

        js = {
            'asset': {'version': '2.0', 'generator': 'meshkit', 'extras': {'unit': 'stud'}},
            'scene': 0,
            'scenes': [{'nodes': []}],
            'nodes': [],
            'meshes': [],
            'materials': [],
            'textures': [],
            'images': [],
            'samplers': [{'magFilter': 9729, 'minFilter': 9987}],
        }
        mats = {}
        stem = os.path.splitext(path)[0]

        def tex(im):
            b = io.BytesIO()
            im.save(b, 'PNG', optimize=True)
            js['images'].append({'bufferView': view(b.getvalue()), 'mimeType': 'image/png'})
            js['textures'].append({'sampler': 0, 'source': len(js['images']) - 1})
            return {'index': len(js['textures']) - 1}

        for mat in dict.fromkeys(p['mat'] for p in s.parts.values()):
            M = {'name': f'{s.name}_{mat}', 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 0.8}}
            I = s.img.get(mat)
            if I:
                z = Image.new('L', I['color'].size, 255)
                M['pbrMetallicRoughness'] = {
                    'baseColorTexture': tex(I['color']),
                    'metallicRoughnessTexture': tex(Image.merge('RGB', (z, I['roughness'], I['metalness']))),
                    'metallicFactor': 1.0,
                    'roughnessFactor': 1.0,
                }
                M['normalTexture'] = tex(I['normal'])
                if 'emissive' in I:
                    M['emissiveTexture'] = tex(I['emissive'])
                    M['emissiveFactor'] = [1, 1, 1]
                if maps:
                    for k, im in I.items():
                        if k == 'emissive':  # Roblox wants a grey mask here, the colour comes from the colour map
                            im = Image.fromarray(np.asarray(im).max(-1))
                        im.save(f"{stem}{'' if mat == 'main' else '_' + mat}_{k}.png")
            mats[mat] = len(js['materials'])
            js['materials'].append(M)
        names = list(R15) if s.joints else []
        shift = s.joints['LowerTorso'] if s.joints else np.zeros(3)
        mi = {}
        if s.joints:
            J = {k: (s.joints.get(k, shift) - shift) for k in names}
            base = len(js['nodes'])
            for k in names:
                q = J[k] - (J[R15[k]] if R15[k] else 0)
                js['nodes'].append(
                    {
                        'name': k,
                        'translation': [float(x) for x in q],
                        **(
                            {'children': [base + names.index(c) for c in names if R15[c] == k]}
                            if any(R15[c] == k for c in names)
                            else {}
                        ),
                    }
                )
            js['scenes'][0]['nodes'].append(base)
            ibm = np.tile(np.eye(4, dtype=np.float32), (len(names), 1, 1))
            ibm[:, 3, :3] = [-J[k] for k in names]
            js['skins'] = [
                {
                    'name': 'R15',
                    'joints': [base + i for i in range(len(names))],
                    'skeleton': base,
                    'inverseBindMatrices': acc(ibm.reshape(-1, 16).astype('<f4'), 5126, 'MAT4'),
                }
            ]
        for nm, p in s.parts.items():
            m = p['mesh']
            org = shift if s.joints else p['org']
            N = p.get('N') if p.get('N') is not None else m.normals()
            uv = p.get('uv') if p.get('uv') is not None else m.uv[m.F]
            w = m.F.ravel()
            K = np.c_[np.round(m.V[w] * 1e5), np.round(N.reshape(-1, 3) * 1e3), np.round(uv.reshape(-1, 2) * 1e5)]
            _, first, inv = np.unique(K, axis=0, return_index=True, return_inverse=True)
            A = {
                'POSITION': acc((m.V[w][first] - org).astype('<f4'), 5126, 'VEC3', 34962, True),
                'NORMAL': acc(N.reshape(-1, 3)[first].astype('<f4'), 5126, 'VEC3', 34962),
                'TEXCOORD_0': acc(uv.reshape(-1, 2)[first].astype('<f4'), 5126, 'VEC2', 34962),
            }
            if s.img.get(p['mat']):
                tg, sg = _tangents(m.V[m.F], N, uv)
                A['TANGENT'] = acc(np.c_[tg.reshape(-1, 3), sg.reshape(-1)][first].astype('<f4'), 5126, 'VEC4', 34962)
            if s.joints and p['bone']:
                jt, wt = s._weights(p, names)
                A['JOINTS_0'] = acc(jt[w][first].astype('<u2'), 5123, 'VEC4', 34962)
                A['WEIGHTS_0'] = acc(wt[w][first].astype('<f4'), 5126, 'VEC4', 34962)
            js['meshes'].append(
                {
                    'name': nm + ('_Geo' if s.joints else '_Mesh'),
                    'primitives': [
                        {
                            'attributes': A,
                            'indices': acc(inv.ravel().astype('<u4'), 5125, 'SCALAR', 34963),
                            'material': mats[p['mat']],
                        }
                    ],
                }
            )
            mi[nm] = len(js['meshes']) - 1
            if not p['placed']:
                continue
            js['nodes'].append(
                {
                    'name': nm + ('_Geo' if s.joints else ''),
                    'mesh': mi[nm],
                    **({'skin': 0} if 'JOINTS_0' in A else {}),
                    **({'translation': [float(x) for x in p['org']]} if np.any(p['org']) else {}),
                }
            )
            js['scenes'][0]['nodes'].append(len(js['nodes']) - 1)
        for i, (m, M, c) in enumerate(s.walls):
            if not i:
                js['materials'].append(
                    {
                        'name': 'collider',
                        'pbrMetallicRoughness': {'baseColorFactor': [1, 0.2, 0.2, 1], 'metallicFactor': 0},
                    }
                )
            js['meshes'].append(
                {
                    'name': f'Collider_{i + 1}_Mesh',
                    'primitives': [
                        {
                            'attributes': {
                                'POSITION': acc(m.V.astype('<f4'), 5126, 'VEC3', 34962, True),
                                'NORMAL': acc(
                                    np.repeat(unit(m.face_normals())[::2], 4, 0).astype('<f4'), 5126, 'VEC3', 34962
                                ),
                            },
                            'indices': acc(m.F.ravel().astype('<u4'), 5125, 'SCALAR', 34963),
                            'material': len(js['materials']) - 1,
                        }
                    ],
                }
            )
            T = np.eye(4)
            T[:3, :3] = M
            T[:3, 3] = c
            js['nodes'].append(
                {'name': f'Collider_{i + 1}', 'mesh': len(js['meshes']) - 1, 'matrix': [float(x) for x in T.T.ravel()]}
            )
            js['scenes'][0]['nodes'].append(len(js['nodes']) - 1)
        for q in s.inst:
            js['nodes'].append(
                {'name': q['name'], 'mesh': mi[q['part']], 'matrix': [float(x) for x in q['M'].T.ravel()]}
            )
            js['scenes'][0]['nodes'].append(len(js['nodes']) - 1)
        if not js['images']:
            [js.pop(k) for k in ('textures', 'images', 'samplers')]
        while len(bn) % 4:
            bn.append(0)
        js.update(accessors=accs, bufferViews=views, buffers=[{'byteLength': len(bn)}])
        raw = json.dumps(js, separators=(',', ':')).encode()
        raw += b' ' * (-len(raw) % 4)
        with open(path, 'wb') as f:
            f.write(
                struct.pack('<4sIIII', b'glTF', 2, 28 + len(raw) + len(bn), len(raw), 0x4E4F534A)
                + raw
                + struct.pack('<II', len(bn), 0x004E4942)
                + bytes(bn)
            )
        if not s.joints:
            with open(stem + '_finish.luau', 'w', encoding='utf-8', newline='\n') as f:
                f.write(FINISH.replace('@SOLID@', str(not s.walls if s.solid is None else s.solid).lower()))
        return path


FINISH = """-- Import the .glb in Studio, select the imported model, then run this once in the command bar.
-- Anchors everything, turns Collider_* boxes into invisible walls and lets repeated props share one mesh.
local root = game:GetService("Selection"):Get()[1]
assert(root, "Select the imported model first")
local SOLID = @SOLID@ -- true: the visible meshes collide, false: only Collider_* boxes do (if there are any)
local first, walls, shared = {}, 0, 0
for _, part in root:QueryDescendants("MeshPart") do
	local key = part.Name:gsub("_Mesh$", ""):gsub("_%d+$", "")
	part.Anchored = true
	if key == "Collider" then
		walls += 1
		part.Transparency, part.CastShadow, part.CanCollide = 1, false, true
		part.CollisionFidelity = Enum.CollisionFidelity.Hull
	else
		if first[key] and first[key].MeshId ~= part.MeshId then
			part:ApplyMesh(first[key])
			shared += 1
		end
		first[key] = first[key] or part
		part.CanCollide = SOLID
		part.CanTouch = SOLID
		part.CanQuery = SOLID
		part.CollisionFidelity = if SOLID then Enum.CollisionFidelity.Default else Enum.CollisionFidelity.Box
		part.RenderFidelity = Enum.RenderFidelity.Automatic
	end
end
print(`{root.Name}: {walls} colliders, {shared} repeated meshes now share one asset`)
"""

# ---------------------------------------------------------------- reading GLB / glTF


def read_model(path, pose='rest'):
    """Read .glb or .gltf -> (json, parts, images). parts: name, mat, V, F, N, UV, W, J, skin.

    pose: 'rest' = bind pose, 'scene' = as the nodes stand, or {'LeftLowerArm': 3x3 matrix, ...} to test the joints.
    """
    raw = open(path, 'rb').read()
    bufs = []
    home = os.path.dirname(os.path.realpath(path))

    def beside(u):
        """Bytes of a data URI, or of a file next to the model. A foreign file must not reach anything else on the disk."""
        if u.startswith('data:'):
            return base64.b64decode(u.split(',', 1)[1])
        f = os.path.realpath(os.path.join(home, u))
        if os.path.commonpath([home, f]) != home:
            raise SystemExit(f'the model refers to a file outside its folder: {u}')
        return open(f, 'rb').read()

    if raw[:4] == b'glTF':
        o, js, bn = 12, None, b''
        while o < len(raw):
            n, k = struct.unpack_from('<II', raw, o)
            c = raw[o + 8 : o + 8 + n]
            js, bn = (json.loads(c.decode()), bn) if k == 0x4E4F534A else (js, c if k == 0x004E4942 else bn)
            o += 8 + n
    else:
        js, bn = json.loads(raw.decode()), b''
    for b in js.get('buffers', []):
        u = b.get('uri')
        bufs.append(beside(u) if u else bn)
    bad = [e for e in js.get('extensionsRequired', []) if 'draco' in e or 'meshopt' in e or 'quant' in e]
    if bad:
        raise SystemExit(f'compressed file ({", ".join(bad)}): export it again without compression')
    CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
    NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

    def acc(i):
        a = js['accessors'][i]
        dt = np.dtype(CT[a['componentType']])
        n = NC[a['type']]
        if 'bufferView' not in a:
            return np.zeros((a['count'], n))
        v = js['bufferViews'][a['bufferView']]
        w = dt.itemsize * n
        st = v.get('byteStride') or w
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        r = np.frombuffer(bufs[v['buffer']], np.uint8, st * (a['count'] - 1) + w, o)
        r = r if st == w else r[(np.arange(a['count'])[:, None] * st + np.arange(w)).ravel()]
        A = r.view(dt).reshape(-1, n)
        return A / np.iinfo(dt).max if a.get('normalized') else A

    for sk in js.get('skins', []):
        if 'inverseBindMatrices' in sk:  # joint positions that belong to the rest pose
            sk['bind'] = np.linalg.inv(acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1))[:, :3, 3]
    N = js.get('nodes', [])
    parts = []
    Wm = {}

    def trs(n):
        if 'matrix' in n:
            return np.array(n['matrix'], float).reshape(4, 4).T
        M = np.eye(4)
        x, y, z, w = n.get('rotation', (0, 0, 0, 1))
        M[:3, :3] = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
            ]
        ) * np.asarray(n.get('scale', (1, 1, 1)), float)
        M[:3, 3] = n.get('translation', (0, 0, 0))
        return M

    def walk(i, M):
        Wm[i] = M = M @ trs(N[i])
        if isinstance(pose, dict) and N[i].get('name') in pose:
            Q = np.eye(4)
            Q[:3, :3] = pose[N[i]['name']]
            G = M.copy()
            G[:3, 3] = 0
            Wm[i] = M = M @ np.linalg.inv(G) @ Q @ G  # turn about world axes at the joint
        [walk(c, M) for c in N[i].get('children', [])]

    for r in js['scenes'][js.get('scene', 0)]['nodes']:
        walk(r, np.eye(4))
    for i, M in Wm.items():
        n = N[i]
        if 'mesh' not in n:
            continue
        for k, p in enumerate(js['meshes'][n['mesh']]['primitives']):
            if p.get('mode', 4) != 4:
                continue
            A = p['attributes']
            V = acc(A['POSITION']).astype(float)
            F = (
                acc(p['indices']).reshape(-1, 3).astype(np.int64)
                if 'indices' in p
                else np.arange(len(V)).reshape(-1, 3)
            )
            d = dict(
                name=n.get('name') or js['meshes'][n['mesh']].get('name') or f'mesh{n["mesh"]}',
                mesh=n['mesh'],
                prim=k,
                mat=p.get('material'),
                F=F,
                skin=n.get('skin'),
            )
            d['UV'] = acc(A['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in A else None
            Nn = acc(A['NORMAL']).astype(float) if 'NORMAL' in A else None
            d['COLOR'] = acc(A['COLOR_0']).astype(float) if 'COLOR_0' in A else None
            if 'JOINTS_0' in A:
                d['J'], d['W'] = acc(A['JOINTS_0']).astype(int), acc(A['WEIGHTS_0']).astype(float)
            if d['skin'] is not None and pose != 'rest' and 'J' in d:
                sk = js['skins'][d['skin']]
                ib = acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
                G = np.stack([Wm[j] @ q for j, q in zip(sk['joints'], ib)])
                X = np.einsum('nk,nkij->nij', d['W'], G[d['J']])
                V = np.einsum('nij,nj->ni', X, np.c_[V, np.ones(len(V))])[:, :3]
            elif d['skin'] is None:
                V = V @ M[:3, :3].T + M[:3, 3]
                Nn = unit(Nn @ np.linalg.inv(M[:3, :3])) if Nn is not None else None
                d['F'] = F[:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else F
            d['V'], d['N'] = V, Nn
            parts.append(d)
    ims = []
    for im in js.get('images', []):
        if 'bufferView' in im:
            v = js['bufferViews'][im['bufferView']]
            o = v.get('byteOffset', 0)
            b = bufs[v['buffer']][o : o + v['byteLength']]
        else:
            b = beside(im['uri'])
        ims.append(Image.open(io.BytesIO(b)))
    return js, parts, ims


def open_edges(V, F):
    """Edges that belong to only one triangle after welding equal positions (0 = watertight)."""
    k = np.round((V - V.min(0)) / max(np.ptp(V, axis=0).max(), 1e-9) * 2e5).astype(np.int64)
    _, w = np.unique(k, axis=0, return_inverse=True)
    G = w.ravel()[F]
    E = np.sort(np.vstack([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]), 1)
    q = E[:, 0] * (G.max() + 1) + E[:, 1]
    _, i, c = np.unique(q, return_inverse=True, return_counts=True)
    raw = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    return raw[c[i.ravel()] == 1]


def _selftest():
    s = loft([(0, 0.5, 0.4), (1, 0.6, 0.5, 0.4, 3), (2, 0.3, 0.3)], disp=folds(1), sides=18)
    shapes = dict(
        loft=s,
        flat=loft([(0, 0.5), (1, 0.4)], caps=('flat', ('fold', 0.05, 0.2))),
        panel=panel(s.surface, (0.3, 0.6), (-40, 40)),
        vest=panel(s.surface, (0.1, 0.8), (25, 335), na=14),
        band=band(s.surface),
        cap=shell_cap(s.surface, lambda a: 0.6 - 0.1 * np.cos(np.radians(a))),
        tube=tube([(0, 0, 0), (1, 1, 0), (2, 0, 1)], 0.1),
        ring=tube([(1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1)], 0.1, closed=True, rows=20),
        lathe=lathe([(0.5, 0), (0.7, 0.5), (0, 1)]),
        ball=ball(1),
        box=box((1, 2, 3), 0.1, 2),
        cape=panel(s.surface, (0.1, 0.9), (100, 260), na=12, sink=-0.05, free=True),
        sdf=sdf_mesh(
            lambda P: smax(sd_ball(P, (0, 0, 0), 1), -sd_capsule(P, (0, 0, -2), (0, 0, 2), 0.4), 0.1),
            (-1, -1, -1),
            (1, 1, 1),
            tris=3000,
        ),
    )
    bad = 0
    for k, m in shapes.items():
        o = len(open_edges(m.V, m.F))
        v = m.volume()
        ok = o == 0 and v > 0
        bad += not ok
        print(f'{k:6s} tris {m.tris:5d}  open edges {o:3d}  volume {v:7.3f}  {"ok" if ok else "FAIL"}')
    print('self-test', 'FAILED' if bad else 'passed')
    return bad


if __name__ == '__main__':
    sys.exit(1 if _selftest() else 0)
