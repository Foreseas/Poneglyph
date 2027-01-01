"""footwear - a chunky high-top as one sculpt. Left shoe, unit = its length, heel at z -0.27, toe at 0.73, sole on y = 0."""

from meshkit import _pchip
from sculpt import *


def _sole(grow=0.0, n=72):
    """Outline of the sole seen from above: narrow heel, wide ball, big toe on the inner side (-x)."""
    z = np.array([-0.27, -0.255, -0.20, -0.08, 0.08, 0.25, 0.40, 0.52, 0.62, 0.69, 0.722, 0.73])
    o = np.array([0.0, 0.060, 0.118, 0.146, 0.150, 0.170, 0.196, 0.192, 0.158, 0.103, 0.050, 0.0]) + grow
    i = np.array([0.0, 0.060, 0.118, 0.142, 0.132, 0.142, 0.172, 0.182, 0.168, 0.122, 0.062, 0.0]) + grow
    c = np.array([0, 0, 0, 0, 0, 0.002, 0.004, 0.0, -0.006, -0.016, -0.022, -0.024])
    t = (1 - np.cos(np.linspace(0, np.pi, n))) / 2 * 1.0 - 0.27
    v = _pchip(z, np.c_[o, i, c], t)
    z2 = (t - 0.23) * (1 + grow / 0.5) + 0.23
    v[0, :2] = v[-1, :2] = 0.004
    return np.vstack([np.c_[v[:, 2] + v[:, 0], z2], np.c_[v[:, 2] - v[:, 1], z2][::-1]])


SPRING = lambda z: 0.30 * np.maximum(z - 0.46, 0) ** 2  # the toe lifts off the ground


class Shoe:
    """Panels are drawings in side view: used to raise the surface and to paint it."""

    def __init__(s, height=0.64, loop=True):
        s.height = height
        k = Sculpt(k=0.05)
        k.prism(_sole(0.022), (0, 0.052, 0), 0.052, r=0.018, lean=0.10)
        k.prism(_sole(0.012)[:], (0, 0.085, 0), 0.050, r=0.026, k=0.02)
        k.ball((0.0, 0.150, -0.085), (0.150, 0.045, 0.180), k=0.03)
        k.ball((0.004, 0.142, 0.455), (0.166, 0.138, 0.236), k=0.035)  # toe box
        k.ball((0.002, 0.190, 0.210), (0.140, 0.160, 0.260), k=0.07)
        k.ball((0, 0.230, -0.085), (0.132, 0.230, 0.158), k=0.07)  # heel
        k.chain(
            [(0, 0.200, 0.300), (0, 0.300, 0.130), (0, 0.420, 0.010), (0, 0.560, -0.040), (0, height + 0.03, -0.055)],
            [0.105, 0.128, 0.138, 0.140, 0.150],
            k=0.07,
            n=9,
        )
        k.plane((0, height, 0), (0, 1, 0.10), k=0.02)
        a = np.radians(np.arange(0, 361, 24))
        k.chain(
            np.c_[0.128 * np.sin(a), height - 0.030 - 0.012 * np.cos(a), -0.055 + 0.128 * np.cos(a)], 0.030, k=0.018
        )  # padded collar
        k.chain(
            [
                (0, height - 0.16, 0.070),
                (0, height - 0.04, 0.086),
                (0, height + 0.030, 0.100),
                (0, height + 0.066, 0.122),
            ],
            [0.070, 0.078, 0.080, 0.066],
            k=0.016,
            flat=0.30,
            front=(0, 0.2, 1),
            n=10,
        )  # tongue
        if loop:
            k.chain(
                [(0, 0.44, -0.225), (0, 0.50, -0.262), (0, 0.575, -0.258), (0, 0.615, -0.215)],
                0.015,
                k=0.012,
                flat=1.0,
                n=10,
            )  # pull loop at the heel
        k.plane((0, 0.002, 0.2), (0, -1, 0), k=0.012)
        s.base = k
        s.solid = Sculpt(k=0.01)
        s.solid.shape(k, (0, 0.3, 0.2), 0.9)
        for f, h in ((s.toe, 0.010), (s.eyestay, 0.010), (s.counter, 0.012), (s.strap, 0.018)):
            s.solid.relief(lambda P, f=f, h=h: F32(h) * ramp(f(P), 0.004, -0.008).astype(F32), (0, 0.3, 0.2), 0.9)
        side = lambda P: F32(1) * ramp(P[:, 1], 0.115, 0.095).astype(F32)
        s.solid.relief(
            lambda P: (
                -0.0085 * np.exp(-(((P[:, 1] - 0.036) / 0.0065) ** 2))
                - 0.006 * np.exp(-(((P[:, 1] - s.wave(P)) / 0.006) ** 2)) * ramp(P[:, 2], 0.50, 0.44)
            ).astype(F32),
            (0, 0.05, 0.2),
            0.7,
        )
        s.rows = []
        for t in np.linspace(0, 1, 6):  # laces
            y, z = 0.262 + 0.225 * t, 0.300 - 0.225 * t
            d = np.array([0, -0.72, -0.70])
            p = [k.on(x, y, 0.010, toward=d, z=z) for x in (-0.066, -0.035, 0, 0.035, 0.066)]
            s.solid.chain(p, 0.0125, k=0.006)
            s.rows.append(p)

    def wave(s, P):
        """Line on the side of the sole: rises toward the heel."""
        return 0.066 + 0.026 * ramp(P[:, 2], 0.25, -0.10) + 0.006 * np.sin(P[:, 2] * 9)

    # side view: z to the front, y up. Every drawing is a signed distance, negative inside.
    def toe(s, P):
        return np.maximum((0.400 - 0.40 * (P[:, 1] - 0.13) + 0.10 * P[:, 0] ** 2 / 0.02) - P[:, 2], 0.125 - P[:, 1])

    def throat(s, P):
        """Distance from the lacing line, measured sideways."""
        return np.abs(P[:, 0]) - 0.052 - 0.020 * ramp(P[:, 1], 0.24, 0.50)

    def eyestay(s, P):
        x = np.abs(P[:, 0])
        front = P[:, 1] * 0.70 + P[:, 2] * 0.72
        return np.maximum(np.maximum(s.throat(P) - 0.052, -s.throat(P)), np.maximum(0.300 - front, P[:, 2] - 0.330))

    def counter(s, P):
        return np.maximum(
            P[:, 2] + 0.040 + 0.55 * np.maximum(P[:, 1] - 0.20, 0) - 0.10 * ramp(P[:, 1], 0.22, 0.12),
            np.maximum(P[:, 1] - 0.400, 0.13 - P[:, 1]),
        )

    def strap(s, P):
        c = 0.470 + 0.24 * (P[:, 2] + 0.05)
        return np.maximum(np.abs(P[:, 1] - c) - 0.043, -0.20 - P[:, 2])

    def __call__(s, P):
        P = np.asarray(P, F32)
        q = P.copy()
        q[:, 1] -= SPRING(P[:, 2]).astype(F32)
        return s.solid(q)

    def mesh(s, cell=0.011):
        return surface(s, (-0.26, -0.03, -0.34), (0.27, 0.82, 0.80), cell)


def place(J, side=1, yaw=9.0, length=0.171):
    """Turns shoe units into studs under the foot of a skeleton: returns (matrix, origin, scale)."""
    H = J['H'][0]
    f = J['LeftFoot'] * [side, 0, 1]
    return rot((0, 1, 0), yaw * side), f, length * H


if __name__ == '__main__':
    import time

    t0 = time.time()
    S = Shoe()
    f = S.mesh()
    np.savez('shoe.npz', V=f.V, F=f.F)
    print(
        f'{time.time() - t0:.1f} s', f.tris, 'open', len(open_edges(f.V, f.F)), f.V.min(0).round(3), f.V.max(0).round(3)
    )
    l = reduce(f, 1300)
    g = lambda c: c.fill('#b9b9b9')
    Model('s').add('Shoe', f.painted(g, crease=180)).add('Light', l.painted(g, crease=40).move(0.75, 0, 0)).save(
        'shoe.glb', maps=False
    )
