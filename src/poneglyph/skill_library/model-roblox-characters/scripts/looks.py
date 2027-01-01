"""looks - paint for skin, eyes, hair and cloth in figure coordinates (studs). Uses the fine surface for cavities."""

from anatomy import *


def mixc(a, b, m):
    m = np.clip(np.asarray(m, float), 0, 1)
    m = m[:, None] if m.ndim else m
    return a * (1 - m) + (rgb(b) if isinstance(b, str) else b) * m


# hairline seen from the side: at height y (head heights) hair grows behind this z. High in the middle of the forehead, then a
# straight slope down to behind the ear: the sides above the ear are bare
HAIRLINE = (
    [0.37, 0.54, 0.64, 0.72, 0.786, 0.817, 0.85, 0.88, 0.90, 0.92],
    [-0.25, -0.20, -0.124, -0.02, 0.109, 0.235, 0.275, 0.297, 0.50, 0.70],
)


def cavity(c, dark=0.55, light=0.25, size=0.10):
    """Grooves darker, ridges lighter: the hand-painted depth of game textures. Uses c.bend from detail()."""
    g = np.clip(-c.bend / size, 0, 1) ** 0.8
    r = np.clip(c.bend / size, 0, 1) ** 0.8
    c.color = np.clip(c.color * (1 - dark * g)[:, None] * (1 + light * r)[:, None], 0, 1)
    return c


def skin_paint(
    fn,
    fine,
    groove=0.15,
    tone='#9b5c46',
    warm='#a8432e',
    deep='#45201a',
    glow='#c47c58',
    lips_='#542e2a',
    lip_low='#663a39',
    stubble=0.35,
    brow='#120b09',
    hair=0.0,
    beard=0.0,
    brows=1.0,
    fade=1.0,
    parts=None,
    extra=None,
):
    """Skin with blood under it: redder where bone and cartilage lie below, darker in every groove, lips, lids, brows, stubble.

    The light is painted in: a soft lamp from the front and above. That broad, clean gradient makes a face look finished;
    noise makes it look dirty."""
    ho, h = fn.head, fn.h

    def paint(c):
        c.detail(fine)
        c.fill(
            tone, rough=0.95, vary=0.02, freq=1.2
        )  # matt: every bit of shine on skin reads as plastic in a PBR renderer
        q = (c.P - ho) / h  # head coordinates
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        S = np.c_[x, y, z]
        face = ramp(y, -0.25, 0.0) * (x < 0.5)
        n1, n2, n3 = c.noise(5, 3, 1), c.noise(28, 2, 2), c.noise(90, 1, 3)
        c.color = np.clip(c.color * (0.98 + 0.04 * n1)[:, None], 0, 1)
        blob = lambda p, r: np.exp(-0.5 * (((S - np.asarray(p)) / np.asarray(r)) ** 2).sum(1))
        # light from the front and above
        k = c.N @ unit([0, 0.62, 0.78])
        lit = 0.905 + 0.04 * ramp(
            k, -0.55, 0.95
        )  # almost flat: the renderer brings its own light, painted light doubles every shadow
        body_ = 0.72 + 0.34 * ramp(c.N @ unit([0, 0.70, 0.42]), -0.85, 0.95)
        c.color = np.clip(c.color * (body_ * (1 - face) + lit * face)[:, None], 0, 1)
        g = (
            0.06 * blob((0, 0.70, 0.40), (0.15, 0.09, 0.12))
            + 0.00 * blob((0.125, LID[1] - 0.060, 0.34), (0.060, 0.020, 0.06))
            + 0.00 * blob((0.160, 0.415, 0.33), (0.060, 0.048, 0.09))
        )
        g += 0.0 * blob((0, 0.065, 0.40), (0.05, 0.035, 0.06))
        c.color = mixc(c.color, glow, g)
        red = 0.08 * blob((0, 0.365, 0.47), (0.07, 0.045, 0.08)) + 0.06 * blob((0.18, 0.37, 0.31), (0.08, 0.07, 0.09))
        red += 0.45 * blob((0.32, 0.42, -0.06), (0.05, 0.14, 0.09))
        hand_ = (np.c_[np.abs(c.P[:, 0]), c.P[:, 1:]] - fn.wrist) @ fn.R.T / fn.L
        kn = ramp(hand_[:, 1], 0.0, 0.4) * (np.abs(c.P[:, 0]) > 0.17 * fn.H)
        red += kn * 0.16
        c.color = mixc(c.color, warm, np.clip(red, 0, 0.6))
        palm = kn * ramp(-hand_[:, 2], 0.03, 0.07) * (hand_[:, 1] > 0.02)
        c.color = mixc(c.color, np.clip(rgb(tone) * 1.25 + 0.04, 0, 1), palm * 0.40)
        c.color = np.clip(c.color * (1 - 0.10 * kn)[:, None], 0, 1)
        # sockets, sides of the nose, nostrils, temples, under the lip and chin
        sh = 0.56 * blob(
            (0.125, LID[1] + 0.040, 0.35), (0.075, 0.024, 0.07)
        )  # the lid under the brow lies in its shadow
        sh += 0.36 * blob(
            (0.125, LID[1] - 0.045, 0.34), (0.070, 0.030, 0.07)
        )  # under the lower lid: one broad soft smudge
        sh += 0.10 * blob((0.060, 0.430, 0.40), (0.030, 0.060, 0.06)) + 0.08 * blob(
            (0.160, 0.400, 0.32), (0.070, 0.070, 0.10)
        )  # side of the nose, cheek: a hint
        sh += 0.0 * blob((0, 0.350, 0.43), (0.060, 0.011, 0.04)) + 0.05 * blob(
            (0, 0.158, 0.38), (0.07, 0.022, 0.06)
        )  # underside of the nose: one soft shadow, no holes
        sh += 0.0 * blob((0.088, 0.362, 0.39), (0.012, 0.026, 0.05)) + 0.04 * ramp(x, 0.17, 0.31) * ramp(y, 0.05, 0.2)
        c.color = mixc(
            c.color, np.clip(rgb(tone) * 0.42, 0, 1), np.clip(sh, 0, 0.7) * face
        )  # a darker skin tone, not a redder one: painted shade keeps the hue
        c.color = mixc(
            c.color,
            np.clip(rgb(deep) * 0.35, 0, 1),
            np.clip(0.12 * blob((0.0390, 0.3470, 0.42), (0.0150, 0.0085, 0.03)), 0, 0.5),
        )
        # lips
        m, u, l = lip_lines(x)
        W = LIP[-1, 0]
        e = 0.0040
        a = (
            ramp(y, l - 0.005, l + 0.007)  # the lip differs from the skin in hue, not only in tone
            * ramp(y, u + 0.004, u - 0.008)  # a clear edge about 0.01 wide; above it runs a light rim
            * ramp(x, W + 0.006, W - 0.012)
            * (z > 0.24)
        )
        lip = mixc(
            np.broadcast_to(rgb(lip_low), (c.n, 3)),
            np.clip(rgb(lips_), 0, 1),
            ramp(y, m + 0.002, m + 0.014),  # the colour of the lower lip reaches up into the line of the mouth
        )
        lip = mixc(
            lip,
            np.clip(rgb(lip_low) * 1.25 + 0.03, 0, 1),
            0.0 * np.exp(-(((y - (m * 0.45 + l * 0.55)) / 0.026) ** 2)) * ramp(x, 0.10, 0.02) * (y < m),
        )
        lip = lip * (0.98 + 0.04 * c.noise(60, 2, 4, (1, 0.25, 1)))[:, None]
        lip = (
            lip * (1 - 0.0 * np.exp(-(((m - y) / 0.011) ** 2)) * (y < m))[:, None]
        )  # the top of the lower lip catches the light: keep it bright
        lip = (
            lip * (1 - 0.0 * ramp(y, m + 0.040, m + 0.012) * (y > m))[:, None]
        )  # each lip is ONE flat colour: the form makes the line of the mouth dark  # and is itself darker toward the line of the mouth
        c.color = mixc(c.color, lip, a * 0.88)
        c.rough = c.rough * (1 - a) + 0.86 * a
        c.color = mixc(
            c.color,
            np.clip(rgb(lips_) * 0.50, 0, 1),
            np.exp(-(((y - m - 0.010) / 0.0060) ** 2))
            * ramp(x, W - 0.004, W - 0.03)
            * (z > 0.24)
            * 0.0,  # the shadow lies on the underside of the upper lip
        )
        # stubble
        if stubble:
            edge = np.maximum(1.083 * x - 0.059, 0.06)  # height of the line of the jaw seen from the front
            b = np.maximum(
                1.40
                * ramp(y - edge, 0.14 - 0.07 * ramp(x, 0.08, 0.20), 0.03)
                * ramp(y, 0.36, 0.26)
                * ramp(y, 0.01, 0.06)
                * (
                    1 - 0.50 * ramp(x, 0.10, 0.19)
                ),  # strongest on chin and jaw, fading upward; ends at the jaw: the neck stays clean
                0.80
                * ramp(y, u + 0.062, u + 0.022)
                * ramp(y, u + 0.002, u + 0.012)
                * ramp(
                    x, 0.170, 0.105
                ),  # moustache: a soft band that follows the arch of the upper lip and fades toward the nose
            )
            b = np.clip(
                b
                + 0.20
                * ramp(y, 0.31, 0.26)
                * ramp(y, 0.03, 0.09)
                * ramp(x, 0.23, 0.16)
                * (0.3 + 0.7 * ramp(x, 0.02, 0.09)),
                0,
                1.4,
            )  # beside mouth and chin
            b *= ramp(z + 1.5 * np.clip(y - 0.08, 0, 0.2), 0.08, 0.16) * ramp(
                z, -0.03, 0.04
            )  # on the face only: the neck under the jaw stays clean
            b *= (1 - a) * ramp(z, -0.04, 0.05)
            b *= 1 - 0.45 * blob((0, 0.150, 0.39), (0.06, 0.022, 0.06))  # lighter right under the lower lip
            dots = np.clip(
                (c.noise(1500, 1, 9) - 0.40) * 3.0, 0, 1
            )  # stubble is very fine dots on an even shade: coarse dots read as dirt
            c.color = mixc(
                c.color, np.clip(rgb(tone) * 0.40, 0, 1), np.clip(b * stubble * (0.74 + 0.46 * dots), 0, 1)
            )  # a darker skin tone: stubble keeps the hue of the skin
        rim = (
            0.16 * np.exp(-(((y - u - 0.008) / 0.0065) ** 2)) * ramp(x, 0.100, 0.050) * (z > 0.24)
        )  # the light rim above the upper lip gives it its edge
        c.color = mixc(c.color, np.clip(rgb(tone) * 1.16, 0, 1), rim)
        ink = np.clip(rgb(brow), 0, 1)
        if (
            hair
        ):  # scalp under braids: clean soft fade at the sides, even colour on top, thin partings between the braids
            zl = np.interp(
                y,
                HAIRLINE[0],
                HAIRLINE[1],
            )
            low = np.interp(z, [-0.40, -0.20, -0.10, -0.03, 0.02, 0.10], [0.220, 0.235, 0.32, 0.42, 0.44, 0.46])
            m = ramp(zl - z, -0.010, 0.022 + 0.030 * ramp(y, 0.74, 0.58)) * ramp(y - low, -0.02, 0.18)
            m *= 1 - ramp(x, 0.298, 0.304) * ramp(y, 0.27, 0.30) * ramp(y, 0.58, 0.55)  # not on the ears
            dens = m * (1 - fade * np.interp(y, [0.20, 0.40, 0.52, 0.64, 0.74], [0.80, 0.64, 0.40, 0.12, 0.04])) * hair
            if parts is not None:  # parts = roots of the braids as directions seen from the middle of the skull
                d = np.sort(np.degrees(np.arccos(np.clip(unit(q - [0, 0.62, -0.03]) @ parts.T, -1, 1))), 1)
                w = 1.6 * (noise(q, 26, 2, 21) - 0.5)
                gap = ramp(d[:, 1] - d[:, 0] + w, 1.5, 0.3) * ramp(d[:, 0], 24, 17) * ramp(y, 0.60, 0.72)
                dens = dens * (
                    1 - 0.34 * gap
                )  # partings are thin lines: wide bright ones turn the scalp into a football
                c.height -= gap * 0.0016 * m
            c.color = mixc(c.color, ink, np.clip(dens, 0, 0.96))
            c.rough = c.rough * (1 - dens) + 0.80 * dens
        if beard:  # short, with a clean but soft edge on the cheek, hairs run downwards
            st = noise(q * [120, 20, 120], 1.0, 2, 23)
            j = 0.030 * (st - 0.5)
            cheek = np.interp(
                x,
                [0.10, 0.135, 0.17, 0.205, 0.235, 0.262, 0.285, 0.31],
                [0.205, 0.215, 0.215, 0.232, 0.275, 0.365, 0.45, 0.47],
            )
            m = (
                ramp(cheek - y + j, -0.010, 0.026)
                * ramp(y - (0.004 + 0.42 * (0.36 - z)) + j, -0.095, -0.030)
                * ramp(z, -0.012, 0.04)
                * ramp(x, 0.303, 0.297)
            )
            m *= 1 - ramp(np.hypot(x / 0.100, (y - 0.158) / 0.058), 1.15, 0.80) * (
                1 - ramp(np.hypot(x / 0.026, (y - 0.100) / 0.034), 1.25, 0.75)
            )
            yc = np.interp(x, [0, 0.03, 0.07, 0.105, 0.135, 0.155], [0.300, 0.301, 0.291, 0.264, 0.226, 0.190])
            th = np.interp(x, [0, 0.012, 0.035, 0.08, 0.12, 0.155], [0.004, 0.010, 0.019, 0.017, 0.016, 0.018])
            stache = ramp(np.abs(y - yc + j * 0.5) / th, 1.25, 0.55) * ramp(x, 0.170, 0.150) * (z > 0.2) * 0.96
            m = np.maximum(m, stache) * (1 - a)
            c.color = mixc(c.color, ink, m * beard * (0.90 + 0.16 * (st - 0.5)))
            c.rough = c.rough * (1 - m) + 0.80 * m
            c.height += (st - 0.5) * 0.0024 * m
        if brows:  # one clean shape with a soft inner end, a few hairs only in the relief
            bx, by, bw = np.array(BROW).T  # a little narrower than the strip that lies on it
            yc, th = np.interp(x, bx, by), 0.0150 * np.interp(x, bx, bw)
            t = (y - yc) / th
            u, v = x * 0.80 + y * 0.60, -x * 0.60 + y * 0.80
            st = noise(np.c_[u * 14, v * 110, 0 * u], 1.0, 2, 25)
            m = (
                ramp(np.abs(t) + 0.10 * (st - 0.5), 1.10, 0.80)
                * ramp(x, bx[0] - 0.004, bx[0] + 0.008)
                * ramp(x, bx[-1] + 0.002, bx[-1] - 0.010)
                * (z > 0.1)
                * brows
            )
            c.color = mixc(c.color, ink, m * 0.92)
            c.height += m * (0.0040 + 0.0035 * (st - 0.5))
        # lids: dark rim, lash line, thicker on the outside
        lid = almond(S.astype(F32), EYE_SIZE).astype(float)
        near = (z > 0.25) * (np.abs(y - LID[1]) < 0.09) * (x < 0.24)
        up = y > LID[1]  # a thin dark edge above, less below: a broad black band reads as eyeliner
        rim = (
            np.where(up, ramp(lid, 0.008, 0.001), 0.50 * ramp(lid, 0.007, 0.001))
            * near
            * ramp(x, LID[0] + 0.066, LID[0] + 0.052)
        )
        c.color = mixc(c.color, np.clip(rgb(deep) * 0.30, 0, 1), rim * 0.45)
        # pores and fine creases for the normal map
        c.height += (n3 - 0.5) * 0.00020 + (n2 - 0.5) * 0.0002
        soft = np.exp(-0.5 * (((np.c_[x, y] - [0, 0.300]) / [0.03, 0.04]) ** 2).sum(1)) * (
            z > 0.2
        )  # groove under the nose
        c.bend = c.bend * (1 - 0.8 * soft)
        c.bend = c.bend * (
            1 - 1.0 * np.exp(-(((y - m) / 0.026) ** 2)) * ramp(x, W + 0.07, W + 0.035) * (z > 0.2)
        )  # the mouth is a soft dark band, not a slit
        if (
            c.fine is not None
        ):  # and the normal map stays out of the line of the mouth: there it draws a hard crease with a bright rim
            w = (0.75 * np.exp(-(((y - m) / 0.014) ** 2)) * ramp(x, W + 0.035, W + 0.005) * (z > 0.2))[:, None]
            f = c.fine * (1 - w) + c.N * w
            c.fine = f / np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
        c.bend = (
            c.bend * (1 - ramp(z, 0.05, 0.16) * ramp(y, -0.03, 0.03) * ramp(y, 0.80, 0.70) * (x < 0.5))
        )  # no groove darkening on the face: on fine forms it paints blotches beside the nose, under the eyes and a dark stroke into the mouth
        cavity(c, groove, 0.05, 0.10)
        c.rough = np.clip(c.rough - 0.04 * ramp(c.bend, 0.0, 0.06) + 0.02 * (n2 - 0.5), 0.3, 1)
        if extra:
            extra(c)

    return paint


def eye_axis(side):
    """Where one eye looks: nearly straight ahead, a touch outward and up."""
    return unit([0.035 * np.sign(side), 0.04, 1])


def eyeball(r, c0, iris=29.0, dish=0.26, sides=20, rows=16):
    """Eyeball with its pole at the pupil, so iris and pupil lie on rings, and with a hollow iris.
    The hollow catches the shadow of the upper lid and gives the eye depth from the side; a plain ball looks like a marble."""
    m, ax = ball(r, sides, rows), eye_axis(c0[0])
    v, c = np.cross([0, 1.0, 0], ax), ax[1]
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    V = m.V @ (np.eye(3) + K + K @ K / (1 + c)).T  # the pole of the ball goes from +Y to the line of sight
    g = np.degrees(np.arccos(np.clip(V @ ax / r, -1, 1)))
    m.V = V - ax * (dish * r * np.clip(1 - (g / iris) ** 2, 0, 1))[:, None] + np.asarray(c0, float)
    return m


def eye_paint(c0, r, iris='#2e120a'):
    c0 = np.asarray(c0, float)

    def paint(c):
        q, ax = c.P - c0, eye_axis(c0[0])
        d, lat = unit(q), q - (q @ ax)[:, None] * ax
        g = np.degrees(
            np.arcsin(np.clip(np.linalg.norm(lat, axis=1) / r, 0, 1))
        )  # by distance from the line of sight: the hollow does not shift it
        g = np.where(q @ ax < 0, 180 - g, g)
        c.fill('#717469', rough=0.90, vary=0.02)  # greyish, not white, and not glossy: the light point is painted
        c.color = mixc(c.color, '#8a5a4c', ramp(g, 40, 66) * 0.50)
        t = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
        st = noise(np.c_[np.cos(np.radians(t)) * 5, np.sin(np.radians(t)) * 5, g * 0.05], 2.2, 2, 3)
        ir = rgb(iris) * (0.88 + 0.22 * st)[:, None] * (0.82 + 0.36 * ramp(d[:, 1], 0.10, -0.25))[:, None]
        c.color = mixc(c.color, np.clip(ir, 0, 1), ramp(g, 29.9, 28.1))
        c.color = mixc(c.color, '#120a07', ramp(np.abs(g - 28.3), 2.6, 0.4) * 0.80)
        c.color = mixc(c.color, '#050303', ramp(g, 13.8, 12.0))
        off = (
            np.array([-0.222, 0.0, 0]) * r
        )  # one small soft point of light at the edge of the pupil, on the same side in both eyes
        off = off - ax * (off @ ax)
        c.color = mixc(
            c.color, '#8f736b', ramp(np.degrees(np.linalg.norm(lat - off, axis=1) / r), 4.5, 3.5) * 0.85 * (q @ ax > 0)
        )
        c.color = c.color * (0.30 + 0.70 * ramp(d[:, 1], 0.36, 0.02))[:, None]  # shadow of the upper lid

    return paint


def calm_cloth(c, base, dark=0.26, light=0.12, rough=0.90, seed=0, broad=0.05):
    """Cloth of a stylised figure: one colour, soft light from above, dark folds, light edges. No visible weave, no dirt."""
    c.fill(base, rough=rough, vary=broad, freq=0.7)
    N = c.fine if c.fine is not None else c.N
    k = ramp(N @ unit([0, 0.62, 0.50]), -0.80, 0.95)
    c.color = np.clip(c.color * (0.78 + 0.34 * k)[:, None], 0, 1)
    c.height += (c.noise(110, 1, 13 + seed) - 0.5) * 0.0005
    return cavity(c, dark, light, 0.11)


def soft_seam(c, d, along, ok=None, off=0.020, dark='#1c130c', lit=0.10, width=0.0055, stitch=0.30):
    """Seam where d = 0: a thin soft shadow with a light lip beside it and one row of stitches in the colour of the cloth."""
    m = np.ones(c.n) if ok is None else np.asarray(ok, float)
    base = c.color
    c.over(np.exp(-((d / width) ** 2)) * m * 0.42, dark, height=-0.003)
    c.color = np.clip(
        c.color * (1 + lit * np.exp(-(((np.abs(d) - 2.1 * width) / (1.2 * width)) ** 2)) * m)[:, None], 0, 1
    )
    if stitch:
        t = ramp(np.abs(d - off), 0.0042, 0.0018) * ramp(np.abs(((along / 0.034) % 1) - 0.5), 0.42, 0.30) * m
        c.color = mixc(c.color, np.clip(base * 1.55 + 0.02, 0, 1), t * stitch)
        c.height += 0.0014 * t
    return c


def soft_pocket(c, q, snap=None):
    """Painting that belongs to a Pocket: soft shadow around its foot, light rim, shadow under the flap, one seam."""
    u, v, w, d, ok = q.on(c.P, c.N, 0.12)
    i = np.nonzero(ok & (c.N @ q.p.n > -0.35))[0]
    if not len(i):
        return c
    s = Canvas(c.P[i], c.N[i], c.t[i], c.a[i])
    s.color, s.rough, s.metal, s.height, s.glow, s.bend = (
        c.color[i],
        c.rough[i],
        c.metal[i],
        c.height[i],
        c.glow[i],
        c.bend[i],
    )
    u, v = u[i], v[i]
    a, f = q.body(u, v), q.lid(u, v)
    foot = np.minimum(a, f)
    low = 0.65 + 0.35 * ramp(-v / q.h, -0.2, 0.5)  # light comes from above, so the shadow lies below
    s.color = s.color * (1 - 0.24 * np.exp(-((np.maximum(foot, 0) / 0.030) ** 2)) * low * (foot > -0.010))[:, None]
    rim_ = np.exp(-(((foot + 0.55 * q.edge) / (0.30 * q.edge)) ** 2))
    s.color = np.clip(s.color * (1 + 0.08 * rim_)[:, None], 0, 1)
    run = np.where(np.abs(u) / q.w > np.abs(v) / q.h, v, u)
    if q.flap:
        s.color = s.color * (1 - 0.34 * ramp(f, 0.060, 0.0) * (f > 0) * (a < 0))[:, None]
        soft_seam(s, -f, run, ok=(f < 0.02), off=0.75 * q.edge, width=0.004)
        if snap:
            r = np.hypot(u, v - (q.h / 2 - q.flap * 0.62))
            s.over(np.exp(-(((r - 0.026) / 0.007) ** 2)) * 0.45, '#0c0a08')
            s.over(ramp(r, 0.024, 0.020), snap, rough=0.42, metal=0.6, height=0.005)
    else:
        soft_seam(s, q.h / 2 - 0.055 - v, u, ok=(a < -0.3 * q.edge), off=0.016, width=0.0045)  # hem of the opening
    soft_seam(s, -a, run, ok=(f > 0.004), off=0.75 * q.edge, width=0.004)
    c.color[i], c.rough[i], c.metal[i], c.height[i], c.glow[i] = s.color, s.rough, s.metal, s.height, s.glow
    return c


def band_paint(c, d, width, color, ok, rough=0.85, ribs=None):
    """A strap or waistband in its own colour: round light across it, soft shadow on the cloth beside it."""
    m = ramp(np.abs(d), width / 2 + 0.006, width / 2 - 0.006) * ok
    k = 1 - 0.30 * np.clip(np.abs(d) / (width / 2), 0, 1) ** 2
    N = c.fine if c.fine is not None else c.N
    col = rgb(color)[None] * (k * (0.78 + 0.42 * ramp(N[:, 1], -0.8, 0.8)))[:, None]
    if ribs is not None:
        w = 0.5 + 0.5 * np.sin(ribs * 2 * np.pi / 0.030)
        col = col * (0.88 + 0.14 * w)[:, None]
    c.color = (
        c.color * (1 - 0.45 * np.exp(-((np.maximum(np.abs(d) - width / 2, 0) / 0.022) ** 2)) * ok * (1 - m))[:, None]
    )
    c.over(
        m,
        np.clip(col, 0, 1),
        rough=rough,
        height=None if ribs is None else 0.002 * (0.5 + 0.5 * np.sin(ribs * 2 * np.pi / 0.030)),
    )
    return c


def seam(
    c, d, along, base=None, thread='#d8c9a4', ok=None, off=0.018, two=True, pitch=0.027, width=0.0062, groove=0.006
):
    """Sewn edge where d = 0: dark groove, pulled cloth beside it, one or two rows of stitches at d = off."""
    m = np.ones(c.n) if ok is None else np.asarray(ok, float)
    c.over(np.exp(-((d / groove) ** 2)) * m * 0.62, '#120e0a', height=-0.004)
    c.over(np.exp(-(((np.abs(d) - 1.6 * groove) / groove) ** 2)) * m * 0.14, '#ffffff')
    pull = noise(np.c_[along * 1.0, d * 0.2, 0 * d], 22, 1, 5) - 0.5
    c.height += pull * 0.006 * np.exp(-((d / 0.035) ** 2)) * m
    for k, o in enumerate((off, off + 0.016) if two else (off,)):
        s = ramp(np.abs(d - o), width * 0.75, width * 0.35) * m
        c.over(s * 0.45, '#120e0a', height=-0.0015)  # the hole line under the thread
        t = s * ramp(np.abs(((along / pitch + 0.37 * k) % 1) - 0.5), 0.40, 0.30)
        c.over(t * 0.75, thread, height=0.0025)
    return c


def trousers_paint(T, fine, base='#5d5444', strap_='#2b2a28', under='#8b8d90', roll='#34363a', snap='#4a4640'):
    H = T.H

    def paint(c):
        c.detail(fine)
        calm_cloth(c, base)
        y = c.y / H
        c.color = c.color * (1 - 0.20 * ramp(y, 0.20, 0.06))[:, None]  # darker toward the shoe
        inner = np.exp(-(((np.abs(c.x) / H) / 0.035) ** 2)) * ramp(y, 0.34, 0.44) * ramp(y, 0.52, 0.485)
        c.color = c.color * (1 - 0.34 * inner)[:, None]
        for k, r in zip((1, -1), T.leg):
            t, a, R = r(c.P)
            mine = k * c.x > 0
            a = a * k
            for at in (93, -88):  # outer and inner seam
                q = np.radians(a - at)
                ok = mine * (np.cos(q) > 0) * (y < (0.556 if at > 0 else 0.478)) * ((y > 0.274) | (y < 0.220))
                soft_seam(c, R * np.sin(q), t, ok=ok, stitch=0.22)
            for yy, tilt in ((0.357, 0.010), (0.279, -0.006)):  # cut across above and below the knee
                soft_seam(
                    c,
                    y * H - (yy + tilt * np.cos(np.radians(a))) * H,
                    R * np.radians(a),
                    ok=mine,
                    off=-0.020,
                    stitch=0.22,
                )
        f = (c.N[:, 2] > 0) * (y > 0.488) * (y < 0.560)
        soft_seam(c, c.x, c.y, ok=f, stitch=0)
        v = c.y - 0.515 * H
        j = np.where(v > 0, c.x - 0.105, np.hypot(np.maximum(c.x, 0), v) - 0.105)
        soft_seam(c, j, c.y, ok=f * (c.x > 0), off=0.014, stitch=0.35, width=0.004)
        soft_seam(c, c.x, c.y, ok=(c.N[:, 2] < 0) * (y > 0.460) * (y < 0.560), stitch=0.22)
        for q in T.pockets:
            soft_pocket(c, q, snap)
        for k, at in T.strap_at:
            t, a, R = T.leg[0 if k > 0 else 1](c.P)
            band_paint(c, t - at - 0.012 * np.cos(np.radians(a)), 0.068, strap_, (k * c.x > 0) * (y > 0.2) * (y < 0.3))
        t, a, R = T.waist(c.P)
        for (yy, w, _, _), col, rib in zip(T.bands, (None, under, roll), (0, 0, 1)):
            d = t - (yy - 0.52) * H - 0.010 * np.cos(np.radians(a))
            if col is None:
                soft_seam(c, d + w / 2, R * np.radians(a), ok=(y > 0.54), off=0.018, stitch=0.35)
                c.color = c.color * (1 - 0.35 * np.exp(-(((d - w / 2) / 0.02) ** 2)) * (d > w / 2))[:, None]
            else:
                band_paint(
                    c, d, w if rib == 0 else 0.075, col, (y > 0.55) * 1.0, ribs=R * np.radians(a) if rib else None
                )
        c.over((c.t > 0.6) * (y > 0.5), rgb(roll) * 0.6)
        c.over((c.t > 0.6) * (y < 0.2), rgb(base) * 0.45)

    return paint


def top_paint(T, fine, base='#7d8f86', rib=None, lining=None, zipper=None, sleeve=None, extra=None):
    """Paint for outfit.Top. rib = colour of cuffs and waistband, sleeve = other colour for the arms (raglan),
    zipper = colour of the teeth down the open front, extra(c) = your own print or badge on top."""
    H = T.H

    def paint(c):
        c.detail(fine)
        calm_cloth(c, base)
        x, y, t = np.abs(c.x) / H, c.y / H, T.along(c.P)
        P = np.c_[np.abs(c.x), c.y, c.z]
        u = 0.80 * H - c.y
        d = P[:, 0] - 0.108 * H - 0.21 * (u + np.sqrt(u * u + (0.05 * H) ** 2)) + 0.010 * H  # armhole
        if sleeve:
            keep = c.color
            calm_cloth(c, sleeve)
            c.color = mixc(keep, c.color, ramp(d, -0.004, 0.004))
        soft_seam(c, d, c.y + c.z, ok=(y > 0.70), off=-0.020, stitch=0.25)
        q = c.z + 0.012 * H
        soft_seam(c, q, c.y, ok=(x < 0.13) * (y < 0.74) * (y > T.hem + 0.03), stitch=0)  # side seam
        under = T.arm(P)[1]
        soft_seam(c, np.radians((under + 90 + 180) % 360 - 180) * 0.16, t, ok=(x > 0.13), stitch=0)
        for kind, a, w in T.rib:
            if kind == 'arm':
                r = T.arm(P)
                band_paint(c, r[0] - a, w, rib or base, (x > 0.12) * 1.0, ribs=np.radians(r[1]) * 0.16)
            else:
                r = T.trunk(c.P)
                band_paint(c, r[0] - a, w, rib or base, (x < 0.14) * 1.0, ribs=np.radians(r[1]) * 0.46)
        v = T.collar(c.P) * H
        if not T.hood:
            band_paint(
                c,
                v + 0.034,
                0.060,
                rib or base,
                (y > 0.76) * (x < 0.10) * 1.0,
                ribs=np.arctan2(c.x, c.z + 0.02 * H) * 0.28,
            )
        for p in T.pockets:
            soft_pocket(c, p)
        if zipper and T.gap:
            g = T.front(c.P) * H
            on = (y > T.hem) * (c.z > 0)
            band_paint(c, g - 0.022, 0.034, '#1d1d20', on * 1.0)
            c.over(
                ramp(np.abs(g - 0.010), 0.008, 0.005) * ramp(np.abs(((c.y / 0.020) % 1) - 0.5), 0.36, 0.28) * on,
                zipper,
                rough=0.35,
                metal=0.8,
                height=0.004,
            )
        if extra:
            extra(c)
        c.over(c.t > 0.6, np.clip(rgb(lining or base) * 0.55, 0, 1))

    return paint


def layer(
    c,
    sd,
    color,
    along,
    rough=None,
    thread=None,
    wear=None,
    seed=0,
    lift=0.004,
    stitch=0.022,
    two=False,
    scale=1.0,
    tex=0.0,
):
    """A sewn-on piece: own colour inside sd < 0, dark line around it, stitches along its edge, rubbed rim."""
    m = ramp(sd, 0.002 * scale, -0.002 * scale)
    n = c.noise(14 / scale, 3, 41 + seed)
    up = c.fine[:, 1] if c.fine is not None else c.N[:, 1]
    col = (
        rgb(color)[None]
        * (0.90 + 0.20 * n)[:, None]
        * (1 + 0.14 * up)[:, None]
        * (1 + tex * (c.noise(110 / scale, 1, 42 + seed) - 0.5))[:, None]
    )
    c.over(m, np.clip(col, 0, 1), rough=rough, height=lift * scale)
    c.over(np.exp(-(((sd - 0.004 * scale) / (0.006 * scale)) ** 2)) * 0.60, '#0c0a09')
    if wear:
        c.over(np.exp(-(((sd + 0.007 * scale) / (0.005 * scale)) ** 2)) * ramp(n, 0.45, 0.70) * 0.7, wear)
    if thread:
        for k, o in enumerate((stitch, stitch + 0.014) if two else (stitch,)):
            t = ramp(np.abs(sd + o * scale), 0.0042 * scale, 0.002 * scale) * ramp(
                np.abs(((along / (0.021 * scale) + 0.4 * k) % 1) - 0.5), 0.41, 0.31
            )
            c.over(ramp(np.abs(sd + o * scale), 0.006 * scale, 0.002 * scale) * 0.35, '#0c0a09')
            c.over(t * 0.85, thread, height=0.003 * scale)
    return c


def shoe_paint(
    shoe,
    M,
    o,
    L,
    fine,
    side=1,
    main='#99948a',
    over='#35302d',
    suede='#5f5142',
    strap_='#5e3526',
    sole='#a39481',
    rubber='#1b1816',
    lace='#26231f',
):
    """M, o, L = placement from footwear.place(). side = -1 for the right shoe."""

    def paint(c):
        q = (c.P - o) @ M / L * [side, 1, 1]
        c.detail(fine)
        c.P, keep = q, c.P  # everything below is drawn in shoe units
        q = q.copy()
        q[:, 1] -= 0.30 * np.maximum(q[:, 2] - 0.46, 0) ** 2
        x, y, z = q.T
        calm_cloth(c, main, rough=0.60, seed=3)
        n = c.noise(12, 3, 7)
        # small holes on the toe box
        a, b = (x / 0.026) % 1 - 0.5, ((z + 0.5 * np.floor(x / 0.026) * 0.026) / 0.026) % 1 - 0.5
        hole = (
            ramp(np.hypot(a, b) * 0.026, 0.0062, 0.0042)
            * ramp(shoe.toe(q), 0.030, 0.045)
            * ramp(np.abs(x), 0.085, 0.075)
            * ramp(z, 0.22, 0.25)
            * (c.N[:, 1] > 0.2)
        )
        c.over(hole * 0.8, '#1a1613', height=-0.006)
        line = lambda P: np.where(np.abs(c.N[:, 0]) > 0.5, P[:, 2] + P[:, 1], P[:, 0])
        run = y * 0.8 + z * 0.8
        # own emblem on the side: two slanted bars and a ring
        for k, w in ((0.0, 0.026), (0.075, 0.018)):
            d = np.maximum(
                np.abs((z - 0.115 - k) * 0.80 + (y - 0.22) * 0.60) - w, np.maximum(0.128 - y, y - 0.330 - 0.4 * k)
            )
            layer(
                c, np.where(np.abs(x) > 0.05, d, 1), strap_, run, 0.5, '#b87a55', seed=k * 10, lift=0.003, stitch=0.010
            )
        layer(c, shoe.toe(q), suede, x + z, 0.92, '#93806a', None, 1, two=True, tex=0.10)
        layer(c, shoe.counter(q), over, z + y, 0.60, '#6a615a', None, 2, two=True, tex=0.05)
        layer(c, shoe.eyestay(q), over, y * 0.7 - z * 0.7, 0.60, '#6a615a', None, 3, tex=0.05)
        for p in shoe.rows:  # eyelets
            for e in (p[0], p[-1]):
                r = np.linalg.norm(q - e, axis=1)
                c.over(ramp(r, 0.020, 0.016), '#b98a4a', rough=0.3, metal=0.9, height=0.004)
                c.over(ramp(r, 0.011, 0.007), '#0c0a09')
        t = np.maximum(np.abs(x) - 0.075, 0.500 - y)
        tongue = (c.N[:, 2] > -0.4) * (z > 0.055 - 0.0 * y) * (y > 0.48) * (np.abs(x) < 0.09)
        layer(c, np.where(tongue > 0, t, 1), main, x, 0.8, None, None, 5)
        layer(c, shoe.strap(q), over, z + x, 0.62, '#6a615a', None, 6, stitch=0.012, tex=0.04)
        v = np.maximum(np.abs(z - 0.075) - 0.028, shoe.strap(q) + 0.004)  # closing tab on the outer side
        layer(c, np.where(x > 0.02, v, 1), over, y, 0.7, '#6a615a', None, 7, stitch=0.008)
        for p in shoe.rows:  # laces lie on top of everything
            A = np.array(p)
            d = np.full(c.n, 9.0)
            for a0, b0 in zip(A, A[1:]):
                e = b0 - a0
                h = np.clip((q - a0) @ e / (e @ e), 0, 1)
                d = np.minimum(d, np.linalg.norm(q - a0 - h[:, None] * e, axis=1))
            m = ramp(d, 0.021, 0.016) * (c.N[:, 2] + c.N[:, 1] > 0.3)
            wv = 0.5 + 0.5 * np.sin((x + 0.8 * (y - z)) * 2 * np.pi / 0.012)
            c.over(np.exp(-(((d - 0.021) / 0.006) ** 2)) * 0.6, '#0c0a09')
            c.over(m, rgb(lace)[None] * (0.82 + 0.18 * wv)[:, None], rough=0.85, height=wv * 0.002)
        # sole
        s = ramp(y, 0.124, 0.120) * ramp(np.abs(c.N[:, 1]), 0.75, 0.55) + ramp(y, 0.02, 0.01)
        s = np.clip(s * (shoe.counter(q) > 0.0), 0, 1)
        d = 0.90 + 0.2 * n
        c.over(s, rgb(sole)[None] * d[:, None], rough=0.7)
        c.over(np.exp(-(((y - 0.124) / 0.006) ** 2)) * 0.6, '#0c0a09')
        st = ramp(np.abs(y - 0.112), 0.0035, 0.002) * ramp(np.abs(((run / 0.018) % 1) - 0.5), 0.40, 0.30) * s
        c.over(st, '#a08a62', height=0.003)
        w = shoe.wave(q)
        c.over(s * ramp(y, w + 0.003, w - 0.003) * (z < 0.46) * (y > 0.036), rgb(strap_)[None] * d[:, None])
        c.over(np.clip(ramp(y, 0.037, 0.033), 0, 1), rubber, rough=0.9)
        gr = ramp(np.abs(((z / 0.045) % 1) - 0.5), 0.36, 0.46) * ramp(y, 0.036, 0.030)
        c.over(gr * 0.7, '#0c0a09', height=-0.006)
        c.color = mixc(c.color, '#5a4a36', ramp(y, 0.16, 0.00) * 0.22)  # darker toward the ground
        c.P = keep
        c.height = c.height * L

    return paint


def lock_paint(length, turns, base='#15100e', light='#372a23', tip='#b5652f', seed=0):
    """Two-strand twist: t along the tube, a around it."""

    def paint(c):
        c.fill(base, rough=0.62, vary=0.12, freq=6)
        s = c.t * length
        w = np.radians(c.a) + s * turns * 2 * np.pi
        r = np.abs(np.cos(w))  # two strands
        fibre = noise(np.c_[np.cos(w) * 2, np.sin(w) * 2, s * 30], 3.0, 2, 30 + seed)
        c.height += 0.012 * r**0.6 + 0.004 * (fibre - 0.5)
        k = r**1.5 * (0.45 + 0.9 * fibre)
        c.color = np.clip(c.color * (0.45 + 0.75 * r)[:, None], 0, 1)
        c.color = mixc(c.color, light, np.clip(k - 0.35, 0, 1) * 0.55)
        c.color = mixc(c.color, rgb(tip)[None] * (0.45 + 0.65 * r)[:, None], ramp(c.t, 0.42, 0.80) * 0.88)  # dyed ends
        up = ramp(c.N[:, 1], -0.2, 0.9)
        c.color = np.clip(c.color * (0.75 + 0.45 * up)[:, None], 0, 1)

    return paint


def strand_paint(base='#3b2417', light='#7a5236', tip=None, seed=0):
    """Flat strand of loose hair: fine lines along it, light on the upper side, dark at the root."""

    def paint(c):
        c.fill(base, rough=0.50, vary=0.08, freq=5)
        a = np.radians(c.a)
        f = noise(np.c_[np.cos(a) * 3.2, np.sin(a) * 3.2, c.t * 1.3 + seed], 2.4, 3, 30 + seed)
        c.height += 0.010 * (f - 0.5)
        up = ramp(c.N[:, 1] + 0.35 * c.N[:, 2], -0.4, 1.0)
        c.color = mixc(c.color, light, np.clip(ramp(f, 0.42, 0.85) * 0.55 + 0.30 * up * f, 0, 0.8))
        c.color = np.clip(c.color * ((0.50 + 0.50 * ramp(c.t, 0.0, 0.22)) * (0.72 + 0.42 * up))[:, None], 0, 1)
        if tip:
            c.color = mixc(c.color, tip, ramp(c.t, 0.50, 0.95) * 0.85)

    return paint


def metal_paint(color='#c8963e', dark='#4a2f12', rough=0.28, seed=0):
    def paint(c):
        c.fill(color, rough=rough, metal=1.0, vary=0.10, freq=20)
        n = c.noise(60, 2, 50 + seed)
        c.color = mixc(c.color, dark, ramp(n, 0.60, 0.80) * 0.35)
        c.rough = np.clip(rough + 0.25 * (n - 0.4), 0.15, 0.8)

    return paint


def hood_paint(T, fine, base='#7d8f86', lining=None):
    """The same cloth as the top, dark where the hood opens, a seam along the middle of the bag."""

    def paint(c):
        c.detail(fine)
        calm_cloth(c, base)
        soft_seam(c, c.x, c.y, ok=(c.z < -0.060 * T.H) * (c.N[:, 2] < 0.2), off=0.022, stitch=0.3)
        deep = (
            ramp(np.hypot(c.x, c.z + 0.045 * T.H), 0.055 * T.H, 0.030 * T.H)
            * ramp(c.N[:, 1], -0.2, 0.5)
            * (c.y > (T.neck + 0.002) * T.H)
        )
        c.over(deep * 0.8, np.clip(rgb(lining or base) * 0.45, 0, 1))

    return paint
