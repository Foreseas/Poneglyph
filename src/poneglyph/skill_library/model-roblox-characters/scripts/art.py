"""art - ink drawings made from code (own designs: planets, moons, stars), as grey pictures 0..1 for tattoos and prints."""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


class Ink:
    """Canvas in units of its own width; everything is drawn 3x larger and scaled down, so lines stay smooth."""

    def __init__(s, w, h, seed=0, k=3, bold=1.0):
        s.w, s.h, s.k, s.bold = w, h, k, bold  # bold = factor for every line; thin lines vanish at game distance
        s.im = Image.new('L', (w * k, h * k), 0)
        s.d = ImageDraw.Draw(s.im)
        s.r = np.random.default_rng(seed)
        s.u = w * k

    def p(s, q):
        return [tuple(v) for v in (np.asarray(q, float) * s.u)]

    def line(s, q, w=0.004, v=255, taper=False):
        q = np.asarray(q, float)
        if taper:
            n = len(q) - 1
            for i in range(n):
                s.d.line(
                    s.p(q[i : i + 2]),
                    v,
                    max(1, int(w * s.bold * s.u * (0.35 + 0.65 * math.sin(math.pi * (i + 0.5) / n)))),
                )
        else:
            s.d.line(s.p(q), v, max(1, int(w * s.bold * s.u)), joint='curve')

    def circle(s, c, r, w=0.004, a0=0, a1=360, sq=1.0, turn=0, v=255):
        t = np.radians(np.linspace(a0, a1, max(12, int(abs(a1 - a0) / 4))))
        x, y = r * np.cos(t), r * sq * np.sin(t)
        b = math.radians(turn)
        s.line(np.c_[c[0] + x * math.cos(b) - y * math.sin(b), c[1] + x * math.sin(b) + y * math.cos(b)], w, v)

    def disc(s, c, r, v=255):
        c = np.asarray(c, float)
        s.d.ellipse([*(s.p([c - r])[0]), *(s.p([c + r])[0])], fill=v)

    def fill(s, q, v=255):
        s.d.polygon(s.p(q), fill=v)

    def star(s, c, r, n=4, inner=0.22, turn=0, v=255):
        a = np.radians(turn + np.arange(2 * n) * 180 / n - 90)
        q = np.where(np.arange(2 * n) % 2, inner * r, r)
        s.fill(np.c_[c[0] + q * np.cos(a), c[1] + q * np.sin(a)], v)

    def dots(s, c, r, n, size=0.002, side=(-0.6, 0.6)):
        """Stippled shade: denser toward one side of a disc."""
        q = s.r.uniform(-1, 1, (n * 4, 2))
        q = q[(q**2).sum(1) < 0.92]
        k = (q @ np.asarray(side)) * 0.6 + 0.35
        for x in q[s.r.random(len(q)) < k][:n]:
            s.disc(np.asarray(c) + x * r, size)

    def planet(s, c, r, ring=1.75, tilt=-22, bands=4):
        n = 60
        s.circle(c, r, 0.0050)
        for i in range(bands):
            y = -0.7 + 1.4 * (i + 0.5) / bands
            w = math.sqrt(1 - y * y)
            x = np.linspace(-w, w, n)
            b = math.radians(tilt)
            q = np.c_[x, y + 0.16 * (1 - (x / w) ** 2)] * r * 0.97
            s.line(
                np.c_[
                    c[0] + q[:, 0] * math.cos(b) - q[:, 1] * math.sin(b),
                    c[1] + q[:, 0] * math.sin(b) + q[:, 1] * math.cos(b),
                ],
                0.0026,
                taper=True,
            )
        s.dots(c, r, 160)
        if ring:
            for k, w in ((1.0, 0.0050), (0.86, 0.0026), (0.78, 0.0034)):
                m = Image.new('L', s.im.size, 0)
                e, s.d = s.d, ImageDraw.Draw(m)
                s.circle(c, r * ring * k, w, 0, 360, 0.26, tilt)
                b = math.radians(tilt)  # the far half of the ring runs behind the planet
                yy, xx = np.mgrid[0 : s.im.size[1], 0 : s.im.size[0]]
                X, Y = xx / s.u - c[0], yy / s.u - c[1]
                back = (-X * math.sin(b) + Y * math.cos(b)) < 0
                a = np.asarray(m).copy()
                a[back & (np.hypot(X, Y) < r * 1.03)] = 0
                near = (~back) & (a > 0)
                g = np.asarray(s.im).copy()
                g = np.maximum(g, a)
                s.im = Image.fromarray(g)
                s.d = ImageDraw.Draw(s.im)

    def moons(s, a, b, r, n=5):
        a, b = np.asarray(a, float), np.asarray(b, float)
        for i in range(n):
            c = a + (b - a) * i / (n - 1)
            f = i / (n - 1) * 2 - 1
            R = r * (1 - 0.30 * abs(f))
            s.circle(c, R, 0.0036)
            t = np.linspace(-math.pi / 2, math.pi / 2, 30)
            k = 1 - 2 * abs(f) * 0.86
            q = np.r_[np.c_[np.cos(t), np.sin(t)], np.c_[k * np.cos(t[::-1]), np.sin(t[::-1])]] * R * 0.90
            if f > 0:
                q[:, 0] *= -1
            if abs(f) > 0.05:
                s.fill(q + c)
            else:
                s.disc(c, R * 0.86)

    def constellation(s, pts, size=0.012, w=0.0024, links=None):
        pts = np.asarray(pts, float)
        for i, j in links or zip(range(len(pts) - 1), range(1, len(pts))):
            d = pts[j] - pts[i]
            L = np.linalg.norm(d)
            e = d / L * size * 1.3
            s.line([pts[i] + e, pts[j] - e], w)
        for i, q in enumerate(pts):
            k = size * (1.35 if i % 3 == 0 else 0.85)
            s.star(q, k, 4, 0.24)
            if i % 3 == 0:
                s.circle(q, k * 1.45, w * 0.8)

    def sun(s, c, r, rays=18, a0=0, a1=360):
        s.circle(c, r, 0.0048)
        s.circle(c, r * 0.80, 0.0022)
        for i in range(rays):
            a = math.radians(a0 + (a1 - a0) * i / rays)
            u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
            k = 1.95 if i % 2 == 0 else 1.55
            if i % 2 == 0:
                s.fill([c + u * r * 1.16 + v * r * 0.10, c + u * r * k, c + u * r * 1.16 - v * r * 0.10])
            else:
                s.line([c + u * r * 1.2, c + u * r * k], 0.0030)

    def comet(s, c, d, size=0.05, tails=5):
        d = np.asarray(d, float) / np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        s.star(c, size * 0.75, 5, 0.42, 12)
        for i in range(tails):
            f = i - (tails - 1) / 2
            t = np.linspace(0.9, 5.2 - abs(f) * 0.9, 24)[:, None]
            s.line(
                np.asarray(c) - d * size * t + n * size * (f * 0.30 + 0.12 * np.sin(t * 1.3 + f)), 0.0034, taper=True
            )

    def peaks(s, c, w, h, tone=0):
        """Mountain range with hatched shadows."""
        x = np.linspace(-1, 1, 9)
        y = np.array([0, 0.45, 0.25, 0.85, 0.5, 1.0, 0.4, 0.6, 0])
        q = np.c_[c[0] + x * w, c[1] - y * h]
        if tone:
            s.fill(q, tone)
        s.line(q, 0.0046)
        for i in (1, 3, 5, 7):
            top, right = q[i], q[i + 1]
            for k in np.linspace(0.12, 0.95, 7):
                a = top + (right - top) * k
                s.line([a, a + [(-0.10) * w * (1 - k), 0.30 * h * (1 - k * 0.6)]], 0.0022)

    def moth(s, c, r, tone=0):
        """Night moth: wings mirrored, eye spots, ribs. tone = grey 0..255 that fills the wings."""
        up = np.array(
            [
                (0.02, -0.10),
                (0.20, -0.55),
                (0.70, -0.92),
                (1.05, -0.86),
                (0.98, -0.45),
                (0.72, -0.12),
                (0.30, 0.02),
                (0.02, 0.02),
            ]
        )
        lo = np.array(
            [(0.02, 0.02), (0.40, 0.05), (0.72, 0.22), (0.70, 0.55), (0.45, 0.80), (0.22, 0.62), (0.05, 0.25)]
        )
        for m in (1, -1):
            for w in (up, lo):
                q = _spline(w, 60) * [m * r, r] + c
                if tone:
                    s.fill(q, tone)
                s.line(np.r_[q, q[:1]], 0.0048)
                q2 = (_spline(w, 60) - w.mean(0)) * 0.80 + w.mean(0)
                s.line(q2 * [m * r, r] + c, 0.0022)
                for i in range(6, 54, 8):
                    a = w[0] * [m * r, r] + c
                    s.line([a + (q[i] - a) * 0.35, a + (q[i] - a) * 0.80], 0.0020)
            e = np.array([m * 0.70 * r, -0.56 * r]) + c
            s.circle(e, 0.13 * r, 0.0040)
            s.disc(e, 0.070 * r)
        s.line(np.c_[np.zeros(20) + c[0], c[1] + np.linspace(-0.30, 0.55, 20) * r], 0.085 * r, taper=True)
        for m in (1, -1):
            t = np.linspace(0, 1, 16)
            s.line(np.c_[c[0] + m * r * (0.03 + 0.30 * t**1.6), c[1] - r * (0.30 + 0.42 * t)], 0.0030)

    def band(s, y, h=0.03, kind=0):
        """Ring around an arm: the picture is as wide as the arm is around, so it closes on itself."""
        x = np.linspace(0, 1, 121)
        s.line(np.c_[x, 0 * x + y - h / 2], 0.0042)
        s.line(np.c_[x, 0 * x + y + h / 2], 0.0042)
        n = 16
        for i in range(n):
            a = (i + 0.5) / n
            if kind == 0:
                s.fill([(a - 0.45 / n, y + h * 0.36), (a, y - h * 0.36), (a + 0.45 / n, y + h * 0.36)])
            elif kind == 1:
                s.disc((a, y), h * 0.20)
                s.circle((a, y), h * 0.33, 0.0022)
            else:
                s.line([(a - 0.5 / n, y - h * 0.40), (a, y + h * 0.40), (a + 0.5 / n, y - h * 0.40)], 0.0050)

    def out(s, blur=0.35):
        im = s.im.resize((s.w, s.h), Image.LANCZOS)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255


def _spline(p, n):
    p = np.asarray(p, float)
    k = len(p)
    t = np.linspace(0, k, n, endpoint=False)
    i = t.astype(int)
    f = (t - i)[:, None]
    a, b, c, d = p[(i - 1) % k], p[i % k], p[(i + 1) % k], p[(i + 2) % k]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)


def sleeve_left(w=900, h=1800):
    """Upper arm to wrist, x = once around the arm (0.5 = outside), y = from the shoulder (0) to the wrist (2).
    Few large motifs with bare skin between them read better than a sleeve full of thin lines."""
    s = Ink(w, h, 1, bold=1.9)
    s.moth(np.array([0.50, 0.33]), 0.30, 96)
    s.star((0.09, 0.42), 0.055)
    s.star((0.95, 0.20), 0.040)
    s.disc((0.52, 1.06), 0.135, 84)
    s.planet((0.52, 1.06), 0.135, 1.75)
    s.star((0.24, 0.86), 0.050)
    s.comet((0.12, 1.30), (-0.35, 1.0), 0.060, 4)
    s.fill([(0, 1.50), (1, 1.50), (1, 1.555), (0, 1.555)], 235)
    s.fill([(0, 1.585), (1, 1.585), (1, 1.600), (0, 1.600)], 235)
    return s.out()


def sleeve_right(w=900, h=1800):
    s = Ink(w, h, 2, bold=1.9)
    s.disc((0.50, 0.30), 0.135, 84)
    s.sun(np.array([0.50, 0.30]), 0.140, 20)
    s.star((0.12, 0.46), 0.050)
    s.peaks((0.51, 1.12), 0.30, 0.20, 84)
    s.moons((0.50, 1.26), (0.50, 1.62), 0.050, 4)
    s.constellation([(0.06, 1.02), (0.16, 1.14), (0.08, 1.28), (0.20, 1.40)], 0.026)
    return s.out()


def chest(w=900, h=1100):
    """Breastbone to navel, x = 0.5 is the middle line. Off the middle on purpose: a body looks less like a doll."""
    s = Ink(w, h, 3, bold=1.7)
    s.disc((0.80, 0.24), 0.085, 84)
    s.planet((0.80, 0.24), 0.085, 1.8, 24, 3)
    s.constellation([(0.13, 0.62), (0.22, 0.74), (0.14, 0.88), (0.25, 0.99)], 0.028)
    s.moth(np.array([0.50, 0.74]), 0.115, 96)
    return s.out()


def back(w=900, h=1300):
    s = Ink(w, h, 4)
    s.sun(np.array([0.5, 0.42]), 0.17, 32)
    s.moth(np.array([0.5, 0.86]), 0.24)
    s.moons((0.5, 1.16), (0.5, 1.40), 0.03, 3)
    return s.out()


def sample(im, u, v):
    """Smooth lookup, u 0..1 across, v in widths downward."""
    h, w = im.shape
    x, y = u * w - 0.5, v * w - 0.5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = x - i, y - j
    ok = (j >= 0) & (j < h - 1) & (u >= 0) & (u <= 1)
    i0, i1, j = i.clip(0, w - 1), (i + 1).clip(0, w - 1), j.clip(0, h - 2)
    r = (im[j, i0] * (1 - a) + im[j, i1] * a) * (1 - b) + (im[j + 1, i0] * (1 - a) + im[j + 1, i1] * a) * b
    return np.where(ok, r, 0)


if __name__ == '__main__':
    q = [sleeve_left(), sleeve_right(), chest(), back()]
    h = max(a.shape[0] for a in q)
    out = np.ones((h, sum(a.shape[1] + 20 for a in q)))
    x = 0
    for a in q:
        out[: a.shape[0], x : x + a.shape[1]] = 1 - a
        x += a.shape[1] + 20
    Image.fromarray((out * 255).astype(np.uint8)).resize((out.shape[1] // 2, out.shape[0] // 2), Image.LANCZOS).save(
        'art.png'
    )
