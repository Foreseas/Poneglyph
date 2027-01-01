"""rig - weights for the 15 joints of an R15 body from smooth fields, and the cut into its 15 parts.

Every joint has one field: a distance in studs, above 0 on the side of the child. Its zero line is the cut, and the weight
changes softly around it. Points on a cut therefore have the same weights on both sides, so no gap opens when it moves.
"""

from sculpt import *
from meshkit import R15, Model

ORDER = ['UpperTorso', 'Head'] + [
    a + b for a in ('Left', 'Right') for b in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot')
]
SOFT = dict(
    UpperTorso=0.038, Head=0.020, UpperArm=0.034, LowerArm=0.030, Hand=0.014, UpperLeg=0.040, LowerLeg=0.034, Foot=0.010
)


class Fields:
    """J = skeleton(). crotch, pit, waist, ankle in shares of the height; neck(P) > 0 in the head."""

    def __init__(s, J, neck, crotch=0.470, pit=(0.102, 0.735), waist=0.600, ankle=0.080, soft=None):
        s.J, s.H, s.neck = J, float(J['H'][0]), neck
        s.crotch, s.pit, s.waist, s.ankle = crotch, pit, waist, ankle
        s.soft = {**SOFT, **(soft or {})}

    def __call__(s, bone, P):
        H, J = s.H, s.J
        if bone == 'UpperTorso':
            return np.maximum(
                P[:, 1] - s.waist * H, np.abs(P[:, 0]) - 0.165 * H
            )  # hands hang below the waist but belong to the arms
        if bone == 'Head':
            return s.neck(P)
        k, part = (1, bone[4:]) if bone.startswith('Left') else (-1, bone[5:])
        Q = P * [k, 1, 1]  # the right side is worked out as a left one
        x, y = Q[:, 0], Q[:, 1]
        a = {n: J['Left' + n] for n in ('UpperArm', 'LowerArm', 'Hand', 'UpperLeg', 'LowerLeg', 'Foot')}
        if part == 'UpperArm':  # upright plane down to the armpit, then half way between arm and trunk
            v = x - s.pit[0] * H - 0.55 * np.maximum(s.pit[1] * H - y, 0)
        elif part == 'LowerArm':
            v = (Q - a['LowerArm']) @ unit(unit(a['LowerArm'] - a['UpperArm']) + unit(a['Hand'] - a['LowerArm']))
        elif part == 'Hand':
            v = (Q - a['Hand']) @ unit(a['Hand'] - a['LowerArm'])
        elif part == 'UpperLeg':  # slanted plane from the crotch up to the outer hip
            v = np.where(x > 0, 0.70 * x - 0.714 * (y - s.crotch * H), -1.0)
        elif part == 'LowerLeg':
            v = (Q - a['LowerLeg']) @ unit(unit(a['LowerLeg'] - a['UpperLeg']) + unit(a['Foot'] - a['LowerLeg']))
        else:
            v = s.ankle * H - y
        return v

    def width(s, bone):
        return s.soft[bone.replace('Left', '').replace('Right', '')] * s.H


def _root(only):
    """Bone nearest to the hips among the allowed ones."""
    up = lambda b: 0 if b == 'LowerTorso' else 1 + up(R15[b])
    return min(only, key=up)


def weights(P, F, only=None):
    """(points, 15 bones) in the order LowerTorso + ORDER. only = bones this piece may follow: a shoe only the foot."""
    names = ['LowerTorso'] + ORDER
    only = set(only or names)
    W = np.zeros((len(P), len(names)))
    r = _root(only)
    W[:, names.index(r)] = 1
    for b in ORDER:
        if b in only and b != r and R15[b] in only:
            i, j = names.index(b), names.index(R15[b])
            f = F(b, P) / F.width(b)
            w = np.clip(0.5 + 0.5 * f, 0, 1)
            w = w * w * (3 - 2 * w)
            W[:, i] = W[:, j] * w
            W[:, j] *= 1 - w
    o = np.argsort(-W, 1)[:, 4:]  # four bones per point are allowed
    np.put_along_axis(W, o, 0, 1)
    W[W < 0.01] = 0
    return W / W.sum(1, keepdims=True)


def cut(m, F, only=None):
    """Splits one mesh along the fields -> {bone: mesh}."""
    only = set(only or ['LowerTorso'] + ORDER)
    r = _root(only)
    out = {r: m}
    for b in ORDER:
        if b in only and b != r and R15[b] in only and R15[b] in out:
            q = out[R15[b]]
            v = np.asarray(F(b, q.V), float).copy()
            i = np.abs(v) < 1e-4 * F.H  # already cut here: such points go to the side where their faces are
            if i.any():
                t = np.bincount(q.F.ravel(), np.repeat(np.where(i, 0, v)[q.F].sum(1), 3), len(v))
                t = np.where(t == 0, v[~i].sum() if (~i).any() else 1, t)
                v[i] = (np.where(t > 0, 1e-4, -1e-4) * F.H)[i]
            if (v > 0).any():
                a, c = split(out[R15[b]], v)
                out[R15[b]], out[b] = a, c
    return {k: q for k, q in out.items() if len(q.F)}


def _flat(p):
    """Mesh as the file will hold it: one point per place, normal and atlas position."""
    m = p['mesh']
    N = p['N'] if p.get('N') is not None else m.normals()
    uv = p['uv'] if p.get('uv') is not None else m.uv[m.F]
    V, N, uv = m.V[m.F].reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2)
    K = np.c_[np.round(V * 1e5), np.round(N * 1e3), np.round(uv * 1e6)]
    _, i, inv = np.unique(K, axis=0, return_index=True, return_inverse=True)
    r = Mesh(V[i], inv.reshape(-1, 3), uv[i])
    r.vn = N[i]
    return r


def r15(model, F, only, name=None):
    """Baked model -> model with 15 parts and smooth weights. only = {part name: bones it may follow, or one bone}."""
    out = Model(name or model.name).rig(F.J)
    out.img, out.report = model.img, model.report
    box_ = {}
    for n, p in model.parts.items():
        o = only.get(n)
        o = [o] if isinstance(o, str) else o
        for b, q in cut(_flat(p), F, o).items():
            q.w = weights(q.V, F, o)
            box_.setdefault((b, p['mat']), []).append(q)
    first = {}
    for (b, mat), ms in sorted(box_.items(), key=lambda q: (list(R15).index(q[0][0]), -sum(m.tris for m in q[1]))):
        o = np.cumsum([0] + [len(m.V) for m in ms])
        g = Mesh(
            np.vstack([m.V for m in ms]), np.vstack([m.F + k for m, k in zip(ms, o)]), np.vstack([m.uv for m in ms])
        )
        g.vn = np.vstack([m.vn for m in ms])
        nm = b if b not in first else f'{b}_{mat}'  # one atlas per mesh: a second one needs its own mesh
        first[b] = 1
        out.add(nm, g, bone=b, material=mat)
        out.parts[nm].update(uv=g.uv[g.F], N=g.vn[g.F], W=np.vstack([m.w for m in ms]))
    return out
