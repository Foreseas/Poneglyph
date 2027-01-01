#!/usr/bin/env python3
"""anatomy - human body as one soft volume. All numbers are shares of the body height, left side at +X, front at +Z."""

from meshkit import _pchip
from sculpt import *


def skeleton(
    H=5.7, heads=7.5, arm=(0.1595, 0.139), angles=(48.3, 45.3), shoulder=0.105, hip=0.045, stance=0.091, neck=0.001
):
    """Joints of the standing figure in studs. Seen from the side a relaxed figure is no straight pole: the shoulder lies behind the
    middle of the trunk, the forearm swings forward to the hand, the thigh stands in front of the lower leg."""
    chin = 1 - 1 / heads + neck
    d = lambda g, f: unit([math.sin(math.radians(g)), -math.cos(math.radians(g)), f])
    a = np.array([shoulder, 0.808, -0.030])
    b = a + arm[0] * d(angles[0], 0.03)
    c = b + arm[1] * d(angles[1], 0.594)  # the hand hangs well in front of the shoulder
    P = {'LowerTorso': (0, 0.545, 0), 'UpperTorso': (0, 0.605, 0.002), 'Head': (0, chin - 0.012, -0.006)}
    P.update(
        LeftUpperArm=a,
        LeftLowerArm=b,
        LeftHand=c,
        LeftUpperLeg=(hip, 0.545, 0),
        LeftLowerLeg=((hip + stance) / 2 + 0.005, 0.313, -0.006),
        LeftFoot=(stance, 0.055, -0.022),
    )
    P = {k: np.asarray(v, float) for k, v in P.items()}
    P.update({k.replace('Left', 'Right'): v * [-1, 1, 1] for k, v in P.items() if k.startswith('Left')})
    P = {k: v * H for k, v in P.items()}
    P.update({k: np.full(3, float(v)) for k, v in dict(H=H, h=H / heads, chin=chin * H, B=H).items()})
    return P


def body(J, muscle=1.0, bulk=1.0, shoulders=1.0, chest=1.0, waist=1.0, hips=1.0, bust=0.0):
    """Whole body without head and hands as a Sculpt in shares of H. The trunk is a table of outlines, the limbs are tubes
    with measured radii, the muscles are only pressed in and out softly on top - that keeps the body clean.

    muscle 0 = smooth, 1 = athletic. bulk = thickness of arms and legs. shoulders, chest, waist, hips = width of the trunk
    there (0.85..1.2), bust 0..1. Pass the same shoulders value to skeleton(shoulder=0.105 * shoulders)."""
    H = J['H'][0]
    j = {k: v / H for k, v in J.items()}
    sh, el, wr = j['LeftUpperArm'], j['LeftLowerArm'], j['LeftHand']
    hp, kn, an = j['LeftUpperLeg'], j['LeftLowerLeg'], j['LeftFoot']
    m, b = muscle, bulk
    s = Sculpt(mirror=True, k=0.018)
    wide = lambda y: np.interp(
        y, [0.50, 0.555, 0.620, 0.665, 0.740, 0.795, 0.850], [hips, hips, waist, waist, chest, chest * shoulders, 1]
    )
    fit = lambda rows: [(y, w * wide(y), f_ * wide(y) ** 0.5, b_ * wide(y) ** 0.5, *q) for y, w, f_, b_, *q in rows]
    s.slices(
        fit(
            [  # height, half width, front, back, middle z, power front, power back
                (0.485, 0.066, 0.054, 0.044, 0, 2.2, 2.2),
                (0.515, 0.077, 0.058, 0.052, 0, 2.3, 2.2),
                (0.550, 0.079, 0.057, 0.058, 0, 2.3, 2.2),
                (0.585, 0.0745, 0.0600, 0.060, 0, 2.3, 2.2),
                (0.620, 0.0705, 0.0570, 0.052, 0, 2.3, 2.2),
                (0.655, 0.0715, 0.0555, 0.050, 0, 2.3, 2.2),
                (0.690, 0.0765, 0.0555, 0.057, 0, 2.3, 2.3),
                (0.725, 0.0865, 0.0570, 0.069, 0, 2.3, 2.4),
                (
                    0.760,
                    0.0975,
                    0.0555,
                    0.080,
                    0,
                    2.0,
                    2.5,
                ),  # the upper back is deep: the rib cage reaches far behind the middle line
                (0.790, 0.0990, 0.0470, 0.083, 0, 1.9, 2.5),
                (0.815, 0.0820, 0.0340, 0.078, 0, 1.8, 2.3),
                (0.835, 0.0520, 0.0215, 0.068, 0, 2.0, 2.0),
                (0.860, 0.0290, 0.0100, 0.053, 0, 2.0, 2.0),
                (0.885, 0.0160, 0.0080, 0.030, 0, 2.0, 2.0),
            ]
        ),
        soft=0.018,
    )
    # --- shoulders, neck
    s.chain(
        [
            (
                0.010,
                0.856,
                -0.027,
            ),  # the muscle from neck to shoulder ends below the chin: higher, and the neck reads as wide as the jaw
            (0.034, 0.8440, -0.031),
            (0.062 * shoulders, 0.8335, -0.029),
            (0.098 * shoulders, 0.8180, -0.024),
        ],
        [0.0130, 0.0165, 0.0180, 0.0175],
        k=0.024,
    )  # neck to shoulder, one even slope
    s.limb(
        (0, 0.8313, -0.0335), (0, 0.9063, -0.0010), 0.0520, 0.0250, flat=0.70, k=0.012
    )  # neck: a broad column that leans forward, widest behind the ears
    s.limb(
        (0, 0.7963, -0.0090), (0, 0.8763, 0.0020), 0.0200, 0.0205, flat=0.72, front=(1, 0, 0), k=0.008
    )  # throat: in front the neck runs to a blunt point
    s.limb((0.0175, 0.8833, -0.014), (0.007, 0.816, 0.010), 0.0075, 0.0068, k=0.018)  # cord from ear to breastbone
    s.limb((0.006, 0.8125, 0.0135), (0.094 * shoulders, 0.8235, -0.016), 0.0056, 0.0054, k=0.022)  # collar bone
    s.push(
        (0.030, 0.865, -0.006), (0.010, 0.017, 0.016), -0.0047
    )  # the neck is a wedge seen from above: narrow at the throat, widest behind the ears
    # --- arm
    u, f = unit(el - sh), unit(wr - el)
    low = np.array([-0.0027, -0.0030, 0])
    at = lambda a, c, t: a + (c - a) * t
    s.chain(
        [
            at(sh, el, t) + low * min(1, 4 * t) for t in (0.0, 0.25, 0.55, 0.85)
        ]  # the arm hangs a little below the line of its joints
        + [
            at(el, wr, t) + [0, 0, z]
            for t, z in ((0.0, -0.004), (0.16, -0.007), (0.34, -0.008), (0.62, -0.004), (0.88, 0), (1.02, 0))
        ],
        np.array([0.0300, 0.0310, 0.0252, 0.0270, 0.0270, 0.0275, 0.0255, 0.0200, 0.0160, 0.0155]) * b,
        k=0.014,  # small, or the melt fills the armpit and the arm grows out of the chest like a wing
        n=15,
    )
    s.limb(at(el, wr, 0.50), at(el, wr, 1.02), 0.0150 * b, 0.0156, flat=1.25, front=(0, 0.3, 1), k=0.016)
    s.ball(
        at(sh, el, 0.10) + [0.002, -0.004, 0], (0.0290 * b, 0.050, 0.0300 * b), axis=u, k=0.016
    )  # deltoid: it does not stand above the line from neck to arm
    out = unit(np.cross(u, [0, 0, 1])) * [1, 1, 1]
    out = out * np.sign(out[0])
    s.push(at(sh, el, 0.60) + [-0.010, -0.010, 0.020], (0.018, 0.036, 0.018), 0.0075 * m, axis=u)  # biceps
    s.push(at(sh, el, 0.48) + [-0.008, -0.010, -0.024], (0.020, 0.040, 0.018), 0.0070 * m, axis=u)  # triceps
    s.push(at(sh, el, 0.60) + out * 0.030, (0.014, 0.026, 0.020), -0.0050 * m, axis=u)  # end of the deltoid
    s.push(at(sh, el, 0.93) - out * 0.028, (0.012, 0.020, 0.018), -0.0045 * m, axis=u)  # crook of the arm
    s.push(el + [0.004, 0.0, -0.026], (0.011, 0.014, 0.010), 0.0035)  # elbow
    s.push(at(el, wr, 0.16) + out * 0.026, (0.014, 0.034, 0.020), 0.0040 * m, axis=f)  # forearm, outside
    s.push(at(el, wr, 0.30) - out * 0.024, (0.013, 0.036, 0.018), 0.0040 * m, axis=f)  # forearm, inside
    # --- leg
    d = unit(kn - hp)
    s.chain(
        [
            hp + [0.001, 0, 0],
            hp + (kn - hp) * 0.35 + [0.002, 0, 0.009],  # the thigh stands in front of the line from hip to knee,
            hp + (kn - hp) * 0.75 + [0, 0, 0.013],
            kn,
            kn
            + (an - kn) * 0.30
            + [0, 0, -0.016],  # the calf behind the line from knee to ankle: a straight leg looks like a post
            kn + (an - kn) * 0.65 + [0, 0, -0.010],
            an,
        ],
        np.array([0.0410, 0.0375, 0.0295, 0.0310, 0.0310, 0.0235, 0.0185]) * b,
        k=0.030,
    )
    s.ball(
        (0.043 * hips, 0.531, -0.020 * hips**0.5), (0.044 * hips, 0.046, 0.030), k=0.026
    )  # seat: flat, it does not stand out behind the back
    if bust:
        s.ball((0.041 * chest, 0.752, 0.036), (0.036, 0.034, 0.030 * (0.6 + 0.5 * bust)), k=0.022)
    s.push(kn + [0, 0.004, 0.030], (0.016, 0.022, 0.012), 0.002)  # knee
    # --- muscles
    s.push((0.052, 0.772, 0.050), (0.030, 0.022, 0.020), 0.0080 * m)  # chest
    s.push((0.080, 0.792, 0.030), (0.020, 0.020, 0.020), 0.0020 * m)
    s.push(
        (0.088, 0.770, 0.022), (0.012, 0.040, 0.026), -0.0160
    )  # fold between chest and arm: a real gap, seen from the front as a dark line
    s.push((0.046, 0.738, 0.056), (0.030, 0.0080, 0.014), -0.0026 * m)  # its lower edge
    s.push((0, 0.768, 0.056), (0.0110, 0.032, 0.012), -0.0030 * m)  # groove over the breastbone
    s.push((0, 0.672, 0.056), (0.0100, 0.046, 0.012), -0.0018 * m)  # line of the belly
    s.push(
        (0.020, 0.690, 0.056), (0.014, 0.046, 0.012), 0.0014 * m
    )  # belly muscles as one soft band, no single buttons
    s.push((0.042, 0.668, 0.048), (0.0110, 0.046, 0.014), -0.0018 * m)
    s.push((0, 0.633, 0.054), (0.0050, 0.0060, 0.008), -0.0040)  # navel
    s.push((0.052, 0.600, 0.040), (0.010, 0.022, 0.016), -0.0028 * m, axis=(0.7, 1, 0))  # groin line
    s.push((0, 0.695, -0.060), (0.0100, 0.080, 0.016), -0.0056 * m)  # groove of the spine
    s.push((0.021, 0.655, -0.052), (0.012, 0.050, 0.014), 0.0036 * m)  # cords beside it
    s.push(
        (0.052, 0.775, -0.078), (0.032, 0.042, 0.020), 0.0080 * m
    )  # shoulder blade: it stands out clearly beside the groove of the spine
    s.push((0.078, 0.728, -0.030), (0.014, 0.040, 0.024), 0.0080 * m)  # broad back muscle
    s.push((0, 0.822, 0.012), (0.0075, 0.0075, 0.010), -0.0060)  # pit of the throat
    return s


EYE = np.array([0.1215, 0.527, 0.2880])  # middle of the eyeball, radius EYE_R * eye
LID = np.array([0.1216, 0.5190])  # middle of the opening between its two corners
LID_W = 0.0470  # half width of the opening
EYE_R = 0.0540  # a larger ball shows beside the outer corner as soon as that corner turns back into the head
EYE_SIZE = 1.00
BROW = (  # x, y of the middle line, width (1 = full): blunt inner end, straight rise, peak at two thirds, then down to a point
    (0.055, 0.5933, 0.85),
    (0.070, 0.5985, 0.93),
    (0.100, 0.6092, 1.00),
    (0.125, 0.6170, 1.00),
    (0.155, 0.6222, 0.99),
    (0.170, 0.6213, 0.91),
    (0.190, 0.6138, 0.80),
    (0.200, 0.6062, 0.63),
    (0.210, 0.5964, 0.44),
    (0.2175, 0.5895, 0.12),
)


SHAPE = dict(
    wide=1.0,  # width of the whole head, 0.94 narrow to 1.08 broad
    long=0.0,  # lower face longer (+) or shorter (-): -0.03 to 0.05
    eyes_apart=0.0,  # each eye outward (+) or inward: -0.012 to 0.015
    eye_tilt=0.0,  # outer corners up (+) or down: -0.008 to 0.010
    nose_long=0.0,  # tip and wings lower (+): -0.015 to 0.025
    nose_out=0.0,  # how far the nose stands out: -0.020 to 0.025
    bridge=0.0,  # bridge between the eyes higher (+) or flatter: -0.012 to 0.015
    mouth_wide=0.0,  # corners of the mouth outward: -0.010 to 0.015
    mouth_high=0.0,  # mouth closer to the nose (+) or to the chin: -0.012 to 0.012
    chin_out=0.0,  # chin forward (+) or receding: -0.025 to 0.030
    chin_wide=0.0,  # -0.015 pointed to 0.020 square
    jaw_corner=0.0,  # corner of the jaw below the ear outward: -0.020 to 0.025
    cheekbones=0.0,  # -0.015 to 0.025
    forehead=0.0,  # forehead fuller (+) or flatter: -0.020 to 0.025
    ears_out=0.0,  # -0.010 to 0.030
)


def split_face(face):
    """Settings of a face -> (those that sculpt the head, those that reshape the finished head)."""
    face = dict(face or {})
    shape = {k: face.pop(k) for k in list(face) if k in SHAPE}
    return face, shape


def face_shape(q, **k):
    """Moves points of a finished head to a face of other proportions. q in head heights (chin 0, crown 1, ears z = 0).

    Every setting of SHAPE is one wide, soft shift, so skin, eyes, brows and hair move together and nothing tears. The
    values are lengths in head heights, `wide` is a factor. Identity comes from proportions: change three or four of
    them clearly. Two faces that differ only in skin colour look like the same person."""
    k = {**SHAPE, **k}
    q = np.asarray(q, float)
    x, y, z = q.T
    a = np.c_[np.abs(x), y, z]
    G = lambda c, r: np.exp(-0.5 * (((a - c) / r) ** 2).sum(1))
    side = np.tanh(x / 0.03)  # -1 on the right, +1 on the left, soft across the middle
    d = np.zeros_like(q)
    d[:, 0] += (k['wide'] - 1) * x * ramp(y, -0.20, 0.05)
    d[:, 1] -= k['long'] * ramp(y, 0.50, 0.12) * ramp(z, -0.02, 0.16) * ramp(y, -0.30, -0.02)
    eye = G((0.128, 0.515, 0.33), (0.075, 0.060, 0.10))
    d[:, 0] += k['eyes_apart'] * side * eye
    d[:, 1] += (
        k['eye_tilt'] * np.clip((a[:, 0] - 0.128) / 0.06, -1.2, 1.2) * G((0.128, 0.515, 0.33), (0.085, 0.045, 0.10))
    )
    d[:, 1] -= k['nose_long'] * G((0, 0.385, 0.43), (0.085, 0.045, 0.07))
    d[:, 2] += k['nose_out'] * G((0, 0.400, 0.44), (0.065, 0.070, 0.07))
    d[:, 2] += k['bridge'] * G((0, 0.535, 0.37), (0.045, 0.060, 0.05))
    d[:, 0] += k['mouth_wide'] * side * np.clip(a[:, 0] / 0.085, 0, 1) * G((0.06, 0.235, 0.37), (0.09, 0.045, 0.09))
    d[:, 1] += k['mouth_high'] * G((0, 0.235, 0.38), (0.12, 0.050, 0.08))
    d[:, 2] += k['chin_out'] * G((0, 0.070, 0.30), (0.11, 0.075, 0.10))
    d[:, 0] += k['chin_wide'] * side * G((0.07, 0.060, 0.28), (0.08, 0.070, 0.10))
    d[:, 0] += k['jaw_corner'] * side * G((0.215, 0.100, 0.10), (0.06, 0.090, 0.12))
    d[:, 0] += k['cheekbones'] * side * G((0.215, 0.400, 0.22), (0.07, 0.090, 0.12))
    d[:, 2] += k['forehead'] * G((0, 0.780, 0.34), (0.20, 0.130, 0.14))
    d[:, 0] += k['ears_out'] * side * G((0.315, 0.440, 0.02), (0.045, 0.110, 0.08))
    return q + d


def head(eye=EYE_SIZE, jaw=1.0, nose=1.0, lips=1.30, brow=1.3, cheek=1.0, neck=None):
    """Head in head heights: chin 0, crown 1, ears at z = 0. eye, jaw, nose, lips scale the features."""
    s = Sculpt(mirror=True, k=0.05)
    J, N, L, e = jaw, nose, lips, EYE
    s.slices(
        [  # height, half width, front, back, middle z, power front, power back
            (-0.10, 0.090 * J, 0.275, 0.170, 0, 1.70, 2.0),
            (
                0.020,
                0.128 * J,
                0.306,
                0.200,
                0,
                2.00,
                2.0,
            ),  # the lower face is a broad hull; the planes below cut its lower corners
            (0.060, 0.156 * J, 0.330, 0.222, 0, 2.00, 2.0),
            (0.080, 0.173 * J, 0.338, 0.230, 0, 2.00, 2.0),
            (0.100, 0.190 * J, 0.345, 0.234, 0, 2.00, 2.0),
            (0.140, 0.212 * J, 0.355, 0.240, 0, 2.00, 2.0),
            (0.190, 0.228 * J, 0.360, 0.250, 0, 1.90, 2.0),
            (0.240, 0.243, 0.365, 0.256, 0, 1.78, 2.05),
            (0.320, 0.260, 0.371, 0.268, 0, 1.98, 2.05),
            (0.420, 0.278, 0.366, 0.312, 0, 2.10, 2.05),
            (0.500, 0.288, 0.372, 0.350, 0, 2.10, 2.05),
            (0.580, 0.299, 0.403, 0.376, 0, 2.12, 2.05),
            (0.660, 0.307, 0.411, 0.404, 0, 2.18, 2.05),
            (0.740, 0.296, 0.396, 0.398, 0, 2.08, 2.05),
            (0.820, 0.260, 0.346, 0.368, 0, 2.00, 2.05),
            (0.890, 0.206, 0.262, 0.306, 0, 2.00, 2.0),
            (0.945, 0.122, 0.150, 0.198, 0, 2.0, 2.0),
            (0.975, 0.050, 0.055, 0.075, 0, 2.0, 2.0),
        ],
        soft=0.016,
    )
    s.ball((0, 0.752, -0.012), (0.246, 0.250, 0.318), k=0.08)  # crown
    s.ball((0, 0.080, 0.268), (0.084 * J, 0.070, 0.088), k=0.08)  # chin
    s.plane((0, 0.030, 0.330), (0, -0.98, -0.18), k=0.06)  # underside of the chin: nearly level
    s.plane((0, 0.046, 0.165), (0, -0.80, -0.60), k=0.045)  # then up to the corner of the jaw and the ear
    s.plane(
        (0.125, 0.082, 0.25), (0.731, -0.682, 0.125), k=0.018
    )  # seen from the front the jaw rises from the corner of the chin at about 47 degrees
    s.ball((0, 0.38, -0.12), (0.200, 0.16, 0.170), k=0.08)  # back of the skull
    s.push((0.200, 0.420, 0.270), (0.075, 0.050, 0.080), 0.003 * cheek)  # cheek bone
    s.push(
        (0.205, 0.285, 0.235), (0.065, 0.085, 0.080), 0.007 - 0.005 * cheek
    )  # full below it; cheek > 1.4 makes a hollow
    s.push((0.290, 0.600, 0.150), (0.05, 0.09, 0.10), -0.016)  # temple
    s.push((0.236, 0.440, 0.215), (0.050, 0.075, 0.085), 0.003 * cheek)  # the cheek bone runs back to the ear
    s.push((0.225, 0.200, 0.130), (0.030, 0.045, 0.060), 0.012)  # and the jaw stays full halfway back
    s.push((0.135, 0.170, 0.310), (0.030, 0.070, 0.050), 0.010)  # full beside mouth and chin
    s.push(
        (0.195, 0.510, 0.300), (0.030, 0.040, 0.060), -0.012
    )  # outer edge of the socket lies far back, or the face is a flat mask
    s.push((0.172, 0.578, 0.335), (0.030, 0.022, 0.050), -0.011)  # and it runs up under the outer half of the brow
    s.push((0.245, 0.615, 0.250), (0.030, 0.045, 0.070), -0.012)  # the forehead turns to the temple early
    s.push((0.235, 0.480, 0.245), (0.030, 0.050, 0.060), 0.006)
    s.push(
        (0.062, 0.580, 0.390), (0.035, 0.026, 0.05), 0.014 * brow
    )  # brow ridge: strongest beside the root of the nose
    s.push((0.170, 0.604, 0.335), (0.075, 0.040, 0.07), 0.011 * brow)
    if neck:  # only to look at the head alone, otherwise the neck of the body does it
        s.limb((0, -0.42, -0.190), (0, 0.24, -0.075), neck * 1.03, neck * 0.96, k=0.06)
    # --- eyes: a hollow, then the lids as a thin ball, then the fold of the upper lid
    s.ball(e + [-0.018, 0.030, 0.122], (0.078 * eye, 0.036 * eye, 0.050), k=0.07, op='-')
    s.ball(e, (EYE_R + 0.0020) * eye, k=0.054)  # the lids: a thin shell on the eyeball
    s.push(
        (0.128, 0.482, 0.340), (0.050, 0.022, 0.05), -0.008
    )  # the lower lid lies in a shallow bowl: the eye sits IN the head
    s.push((0.060, 0.560, 0.385), (0.030, 0.016, 0.05), 0.021)  # the brow bone comes down beside the root of the nose
    s.push((0.085, 0.590, 0.395), (0.035, 0.016, 0.05), 0.010)
    s.push((0.090, 0.540, 0.350), (0.020, 0.010, 0.04), -0.012)  # hollow between it and the inner half of the lid
    s.push((0.052, 0.505, 0.360), (0.022, 0.030, 0.04), -0.0115)
    s.push((0.184, 0.528, 0.305), (0.015, 0.018, 0.04), -0.009)  # the outer corner turns back into the head
    s.push((0.222, 0.557, 0.285), (0.012, 0.018, 0.05), 0.003)  # outer rim of the socket
    s.push((0.052, 0.512, 0.365), (0.018, 0.022, 0.04), -0.012)  # valley between the inner corner and the nose
    s.push((0.050, 0.422, 0.375), (0.013, 0.030, 0.040), 0.0020)  # the side of the nose runs straight into the cheek
    s.push(e + [0.010, 0.066, 0.072], (0.060, 0.018, 0.04), 0.007)  # skin between fold and brow
    x = np.array([-0.058, -0.040, -0.015, 0.012, 0.040, 0.066]) * eye
    y = (
        np.array([0.012, 0.024, 0.0295, 0.0295, 0.023, 0.010]) * eye
    )  # the fold lies close above the lid: a high fold makes a heavy lid
    s.chain(
        [s.on(*(e[:2] + q), 0.0022) for q in zip(x, y)], [0.003, 0.0050, 0.0060, 0.0060, 0.0055, 0.003], k=0.010, op='-'
    )
    bag = [
        (0.070, 0.495),
        (0.095, 0.483),
        (0.125, 0.477),
        (0.155, 0.481),
        (0.178, 0.494),
    ]  # soft fold under the lower lid
    s.chain([s.on(x, y, 0.0030) for x, y in bag], [0.0006, 0.0012, 0.0015, 0.0012, 0.0006], k=0.012, op='-')
    # --- nose: ONE form from cross-sections, bridge to tip. Parts melted together always look like parts
    s.slices(
        [  # height, half width, depth in front of c, behind, c, power
            (
                0.358,
                0.030 * N,
                0.060,
                0.05,
                0.350,
                2.00,
                2.0,
            ),  # the base of the nose ends well above the lip: the melt below it fills that corner by itself
            (0.366, 0.055 * N, 0.094, 0.05, 0.350, 2.00, 2.0),
            (0.375, 0.068 * N, 0.110, 0.05, 0.350, 2.20, 2.0),
            (
                0.379,
                0.070 * N,
                0.121,
                0.05,
                0.349,
                2.20,
                2.0,
            ),  # the wing ends in a steep wall: a nose that fades into the cheek looks swollen
            (0.392, 0.069 * N, 0.124, 0.05, 0.346, 2.20, 2.0),
            (0.420, 0.064 * N, 0.118, 0.05, 0.341, 2.30, 2.0),
            (0.460, 0.058 * N, 0.097, 0.05, 0.336, 2.30, 2.0),
            (0.500, 0.056, 0.077, 0.05, 0.336, 2.20, 2.0),
            (0.540, 0.048, 0.058, 0.05, 0.345, 2.10, 2.0),
            (0.610, 0.046, 0.020, 0.05, 0.370, 1.80, 2.0),
        ],
        k=0.024,
        soft=0.03,
    )
    s.ball(
        (0.0560 * N, 0.3810, 0.397), (0.0235 * N, 0.0205, 0.044), axis=(-0.28, 1, 0.10), k=0.019
    )  # wing: a ball of its own with a steep outer wall
    s.ball((0, 0.3810, 0.436), (0.0420 * N, 0.0310, 0.0360), k=0.024)  # the tip hangs a little lower than the wings
    s.push(
        (0.0540 * N, 0.3900, 0.435), (0.0090, 0.0180, 0.022), -0.0005, axis=(0.45, 1, 0)
    )  # shallow groove between tip and wing
    s.limb((0, 0.367, 0.444), (0, 0.352, 0.420), 0.0110, 0.010, k=0.012)  # middle wall
    s.push(
        (0.0390 * N, 0.3500, 0.425), (0.0140, 0.0080, 0.020), -0.0060
    )  # nostril: a soft dent, the paint makes it dark
    # --- mouth
    s.ball((0, 0.258, 0.298), (0.138, 0.098, 0.121), k=0.080)  # teeth arch
    s.push((0, 0.318, 0.430), (0.010, 0.010, 0.03), 0.0030)
    s.push((0.032, 0.326, 0.420), (0.012, 0.012, 0.03), 0.0055)
    s.push((0.020, 0.304, 0.430), (0.034, 0.016, 0.03), 0.0035)
    s.push((0.062, 0.180, 0.400), (0.018, 0.014, 0.03), 0.0045)  # the lower lip stays full toward the corners
    s.push((0.118, 0.410, 0.350), (0.026, 0.045, 0.05), 0.0050)
    s.push(
        (0.086, 0.428, 0.360), (0.013, 0.034, 0.04), 0.0050
    )  # the cheek beside the nose is full: the nose stands on it as a narrow form  # the skin under the nose lies nearly as far forward as the lip: the groove there is faint
    s.push((0.062, 0.298, 0.410), (0.014, 0.016, 0.03), 0.0085)  # the muzzle stays full above the lip
    s.push((0.092, 0.280, 0.390), (0.016, 0.014, 0.03), 0.0080)
    s.push((0.128, 0.300, 0.340), (0.030, 0.050, 0.05), 0.0015)  # and beside the mouth: no fold there on a young face
    s.push(
        (0, 0.141, 0.390), (0.050, 0.012, 0.03), -0.0065
    )  # fold between lip and chin: short and clear, the lip hangs over it
    s.push((0.085, 0.295, 0.385), (0.030, 0.030, 0.04), 0.0060)  # the upper lip stays full beside the middle
    s.relief(lambda P: lip_height(P, L), (0, 0.232, 0.39), 0.16)
    s.push((0.127, 0.2340, 0.330), (0.014, 0.018, 0.03), -0.002)
    ear(s, 0.93, (0.300, 0.466, -0.050))
    return s


LIP = np.array(  # x, line of the mouth, upper edge, lower edge
    [
        (
            0,
            0.2375,
            0.2965,
            0.1710,
        ),  # the upper lip is a broad arch with a shallow dip, not a pointed M  # the lower lip is wide and even: its edge stays low until close to the corner
        (0.028, 0.2410, 0.3005, 0.1740),
        (0.055, 0.2410, 0.2910, 0.1820),
        (0.078, 0.2385, 0.2760, 0.1970),
        (0.094, 0.2340, 0.2570, 0.2100),
        (0.104, 0.2330, 0.2345, 0.2315),
    ]
)


def lip_lines(x):
    x = np.clip(np.abs(x), 0, LIP[-1, 0])
    return _pchip(LIP[:, 0], LIP[:, 1:], np.asarray(x, float)).astype(F32).T


def _step(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _round(t, top, end, p=0.5):
    """Cross-section of a lip: a quarter circle up from the line of the mouth (p > 0.5 = a gentler start), then a soft way down."""
    a = np.clip(1 - (1 - np.clip(t / F32(top), 0, 1)) ** 2, 0, 1) ** F32(p)
    return np.where(t < 0, 0, a * (1 - _step((t - F32(top)) / F32(end - top))))


def lip_height(P, L=1.0):
    """Relief of the lips: both roll in at the line of the mouth and end with a fine edge."""
    x, y, z = P.T
    W = F32(LIP[-1, 0])
    m, u, l = lip_lines(x)
    a = np.clip(1 - (np.abs(x) / W) ** 2.2, 0, 1) ** F32(0.9) * _step((z - F32(0.24)) * 20)
    t, b = (
        (y - m) / (u - m + F32(1e-3)),
        (m - y) / (m - l + F32(0.034) * np.clip(1 - (np.abs(x) / W) ** 1.6, 0, 1).astype(F32) + F32(1e-3)),
    )  # the roll of the lower lip reaches well below its painted edge
    up = _round(t, 0.72, 1.60) * F32(0.0165 * L)
    side = np.clip(1 - (np.abs(x) / W) ** 1.6, 0, 1) ** F32(1.2) * _step((z - F32(0.24)) * 20)  # fullest in the middle
    lo = _round(b, 0.60, 0.98, 1.2) * F32(
        0.0195 * L
    )  # the lower lip rolls in gently: a steep start is a shelf that catches the light as a bright line
    edge = F32(0.0006) * np.exp(-(((y - u) / F32(0.0080)) ** 2))
    ax = np.abs(x)
    wide = (
        np.where(y > m, F32(0.0080), F32(0.0140)) * (1 - F32(0.35) * np.clip((ax - F32(0.05)) / F32(0.04), 0, 1))
    )  # steep above (the underside of the upper lip), gentle below: a steep lower wall catches the light as a bright line
    line = (F32(0.0095) + F32(0.0100) * np.clip((ax - F32(0.03)) / F32(0.05), 0, 1)) * np.exp(-(((y - m) / wide) ** 2))
    line = (
        line * _step((F32(0.122) - ax) / F32(0.030)) * _step((z - F32(0.24)) * 20)
    )  # the groove is deepest halfway to the corner
    return (up + edge) * a + lo * side - line


def profile(s, x=0.14, ys=np.arange(0.62, 0.28, -0.02)):
    """Depth of the face along a vertical line - numbers show dents that a picture only hints at."""
    return ' '.join(f'{y:.2f}:{s.on(x, y)[2]:.3f}' for y in ys)


def almond(P, eye=1.0):
    """Opening between the lids seen from the front: negative inside. Both lids meet in a point at each corner."""
    x, y = (P[:, 0] - F32(LID[0])) / F32(eye), (P[:, 1] - F32(LID[1])) / F32(eye)
    u = np.clip((x + F32(LID_W)) / F32(2 * LID_W), 0, 1)
    base = F32(0.0091) * (u - F32(0.5))  # the outer corner lies higher than the inner one

    def bow(
        q, inner, outer
    ):  # 0 at both corners, 1 where u**q = 0.5; inner/outer: how round each half is (small = stays high, drops late)
        v = u**q
        return (1 - (2 * v - 1) ** 2) ** np.where(v < 0.5, F32(inner), F32(outer))

    up = base + F32(0.0201) * bow(1.0, 0.76, 0.45)  # upper lid: stays high toward the outer corner
    lo = base - F32(0.0194) * bow(1.31, 0.75, 0.50)  # lower lid: deepest a little outside the middle
    return np.maximum.reduce([y - up, lo - y, np.abs(x) - F32(LID_W)]) * F32(eye)


def ear(s, size=1.0, at=(0.302, 0.445, -0.045)):
    c = np.asarray(at, float)
    A = unit([0.10, 1.0, -0.20])  # long axis, leans back
    n = np.array([0.95, 0.02, 0.30])  # it opens to the side and to the front
    n = unit(n - A * (n @ A))
    b = np.cross(A, n)
    b = b * (-np.sign(b[2]))  # toward the back of the head
    p = lambda up, back, out=0.0: c + (A * up + b * back + n * out) * size
    ea = lambda q, r, k, op='+': s.ball(q, np.array(r) * size, axis=A, front=n, k=k, op=op)
    ea(p(0.000, 0.026, 0.004), (0.060, 0.112, 0.021), 0.018)  # shell
    rim = [
        (-0.004, -0.018),
        (0.040, -0.032),
        (0.086, -0.022),
        (0.116, 0.014),
        (0.112, 0.056),
        (0.076, 0.083),
        (0.024, 0.085),
        (-0.030, 0.066),
        (-0.072, 0.036),
        (-0.098, 0.008),
    ]
    q = curve([p(u, v, 0.014 - 0.05 * abs(v - 0.03)) for u, v in rim], 22)
    s.chain(q, [0.0105 * size if i < 16 else 0.0125 * size for i in range(22)], k=0.007)  # rolled rim
    ea(p(-0.104, 0.000, 0.006), (0.024, 0.028, 0.012), 0.014)  # lobe
    ea(p(-0.014, 0.008, 0.026), (0.026, 0.038, 0.022), 0.012, '-')  # bowl
    s.chain(
        curve([p(0.082, 0.040, 0.004), p(0.040, 0.050, 0.010), p(-0.008, 0.050, 0.012), p(-0.052, 0.024, 0.010)], 7),
        0.0085 * size,
        k=0.010,
    )  # inner fold
    ea(p(-0.022, -0.030, 0.012), (0.011, 0.018, 0.010), 0.012)  # flap in front of the canal
    s.limb(p(-0.040, -0.040, -0.030), p(0.050, -0.030, -0.030), 0.034 * size, 0.030 * size, k=0.03)  # root


def polish(m, rounds=3, where=None):
    """Takes the saw teeth out of sharp creases (lids, line of the mouth) without shrinking the shape."""
    m = join(m)
    e = np.vstack([m.F[:, [0, 1]], m.F[:, [1, 2]], m.F[:, [2, 0]]])
    a, b = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
    n = np.bincount(a, minlength=len(m.V))[:, None] + 1e-9
    w = 1.0 if where is None else where(m.V)[:, None]
    V = m.V.astype(float)
    for _ in range(rounds):
        for k in (0.50, -0.52):
            V = V + k * w * (np.stack([np.bincount(a, V[b, i], len(V)) for i in range(3)], 1) / n - V)
    m.V = V
    return m


def head_fn(s, eye=EYE_SIZE):
    """Head with opened lids. The hole ends on a flat ball behind the front of the eyeball: the lids close the corners, not a wall."""
    e, r = F32(EYE), F32([0.085, 0.066, 0.028]) * F32(eye)

    def fn(P):
        d = s(P)
        Q = P * F32([1, 1, 1])
        Q[:, 0] = np.abs(Q[:, 0])
        near = np.abs(Q - F32([LID[0], LID[1], 0.38])).max(1) < 0.13
        if near.any():
            q = Q[near]
            w = (q - e) / r
            floor = (np.sqrt((w * w).sum(1)) - 1) * r[2]
            o = np.maximum(np.maximum(almond(q, eye), F32(0.27) - q[:, 2]), -floor)
            h = np.clip(0.5 - 0.5 * (d[near] + o) / 0.010, 0, 1)
            d[near] = d[near] * (1 - h) - o * h + 0.010 * h * (1 - h)
        return d

    return fn


FINGERS = dict(  # thumb side, distance of the knuckle, length, radius at the base, spread in degrees, how far each of the three joints bends
    index=(0.142, 0.500, 0.405, 0.0580, 5, (14, 22, 12)),
    middle=(0.047, 0.520, 0.440, 0.0595, 1, (18, 26, 14)),
    ring=(-0.049, 0.500, 0.410, 0.0565, -4, (21, 29, 16)),
    little=(-0.138, 0.455, 0.330, 0.0500, -9, (24, 31, 18)),
)


def hand(bend=1.0):
    """Relaxed left hand. Unit = wrist to middle fingertip. X toward the thumb, Y along the hand, Z = back of the hand."""
    p = Sculpt(k=0.05)
    p.limb((0.0, -0.05, 0.0), (0.0, 0.08, 0.004), 0.126, 0.128, flat=0.84, k=0.05)  # wrist
    for x, y in ((0.128, 0.46), (0.045, 0.48), (-0.043, 0.465), (-0.120, 0.42)):
        p.limb((x * 0.55, 0.10, 0.010), (x, y, 0.012), 0.066, 0.054, k=0.055)  # bones of the palm
    p.ball((-0.095, 0.21, -0.030), (0.050, 0.150, 0.045), k=0.05)  # heel of the hand
    p.ball((0.105, 0.185, -0.045), (0.066, 0.135, 0.050), axis=(0.45, 1, 0), k=0.05)  # ball of the thumb
    p.push((0.0, 0.30, -0.085), (0.055, 0.10, 0.05), -0.014)  # hollow of the palm
    for x, y in ((0.140, 0.495), (0.047, 0.515), (-0.047, 0.495), (-0.133, 0.450)):
        p.push((x, y - 0.01, 0.070), (0.026, 0.032, 0.03), 0.010)  # knuckles
        p.push((x * 0.8, y - 0.17, 0.070), (0.012, 0.12, 0.03), 0.0045)  # tendons
    for x, y in ((0.093, 0.50), (0.0, 0.50), (-0.09, 0.47)):
        p.push((x, y, 0.066), (0.013, 0.05, 0.03), -0.006)
    F = []
    rx = lambda g: np.array([[1, 0, 0], [0, math.cos(g), math.sin(g)], [0, -math.sin(g), math.cos(g)]])
    rz = lambda g: np.array([[math.cos(g), math.sin(g), 0], [-math.sin(g), math.cos(g), 0], [0, 0, 1]])
    for x, y, L, r, sp, cu in FINGERS.values():
        M, q, pts = rz(math.radians(sp)), np.array([x, y - 0.05, 0.006]), []
        pts.append(q)
        q = np.array([x, y, 0.004])
        for l, g in zip((0.44, 0.31, 0.25), cu):
            M = M @ rx(math.radians(g * bend))
            pts.append(q)
            q = q + M @ [0, l * L - (r * 0.75 if l == 0.25 else 0), 0]
        pts.append(q)
        F.append((pts, [r * 1.02, r, r * 0.93, r * 0.87, r * 0.76], M, r))
    # thumb: turned against the fingers
    a = np.array([0.085, 0.085, -0.035])
    d1, d2, d3 = unit([0.66, 0.72, -0.36]), unit([0.42, 0.88, -0.28]), unit([0.20, 0.96, -0.24])
    T = [a, a + d1 * 0.235, a + d1 * 0.235 + d2 * 0.170, a + d1 * 0.235 + d2 * 0.170 + d3 * 0.105]
    side = unit(np.cross(d3, [0.75, 0, 0.66]))
    F.append((T, [0.082, 0.067, 0.062, 0.053], None, 0.062))
    single = []
    for pts, rad, M, r in F:
        s = Sculpt(k=0.012).chain(pts, rad, flat=0.94)
        if M is not None:
            for q, w in zip(pts[2:4], (0.965, 0.885)):
                s.ball(q, (r * w, r * 0.95, r * w), k=0.03)  # joints
            s.ball(
                pts[4] - M @ [0, r * 0.10, 0], (r * 0.80, r * 1.10, r * 0.72), axis=M[:, 1], front=M[:, 2], k=0.02
            )  # fingertip
        single.append(s)

    def fn(P):
        d = p(P)
        o = None
        for i, s in enumerate(single):  # every finger melts into the palm, but never into its neighbour
            v = s(P)
            k = F32(0.045 if i == 4 else 0.030)
            h = np.clip(0.5 + 0.5 * (d - v) / k, 0, 1)
            v = d * (1 - h) + v * h - k * h * (1 - h)
            o = v if o is None else np.minimum(o, v)
        return o

    fn.fingers = [(np.array(q), r) for q, r, _, _ in F]  # index, middle, ring, little, thumb
    return fn


def hand_frame(J):
    """Origin, size and axes (thumb side, along, back of the hand) of the left hand in studs."""
    w, e = J['LeftHand'], J['LeftLowerArm']
    d = unit(
        unit(w - e) * [1, 1, 0.12] + [-0.03, -0.18, 0]
    )  # the relaxed hand hangs down from the wrist, it does not go on along the forearm
    t = np.array([0.10, 0, 1.0])
    t = unit(t - d * (t @ d))
    return w, 0.124 * J['H'][0], np.stack([t, d, np.cross(t, d)])


def _melt(a, b, k):
    g = np.clip(0.5 + 0.5 * (a - b) / F32(k), 0, 1)
    return a * (1 - g) + b * g - F32(k) * g * (1 - g)


def figure(J, body_=None, head_=None, hand_=None):
    """Distance to the whole skin in studs: body, head and hands melted together."""
    H, h = J['H'][0], J['h'][0]
    B, hf, ha = body_ or body(J), head_fn(head_ or head()), hand_ or hand()
    c = F32([0, J['chin'][0], J['Head'][2] + 0.045 * h])
    o, L, R = hand_frame(J)
    o, R = F32(o), F32(R)

    def fn(P):
        d = B(P / F32(H)) * F32(H)
        if P[:, 1].max() > c[1] - 0.6 * h and np.abs(P[:, 0]).min() < 0.6 * h:
            d = _melt(
                d, hf((P - c) / F32(h)) * F32(h), 0.022 * h
            )  # small: the line of the jaw stays clear above the neck
        if np.abs(P[:, 0]).max() > 0.5 * abs(float(o[0])):
            Q = np.c_[np.abs(P[:, 0]), P[:, 1:]] - o
            d = _melt(d, ha((Q @ R.T) / F32(L)) * F32(L), 0.06 * L)
        return d

    fn.head, fn.h, fn.wrist, fn.L, fn.R, fn.H, fn.hand = c, h, o, L, R, H, ha
    return fn


def skin(fn, fine=1.0):
    """The whole skin as one dense mesh: head and hands get a finer grid than the body and are zipped to it."""
    H, h, c, o, L, R = fn.H, fn.h, fn.head, fn.wrist, fn.L, fn.R
    lim = 0.17 * H
    wrist = lambda sx: lambda V: np.where(V[:, 0] * sx > lim, (V * [sx, 1, 1] - o) @ R[1] + 0.12 * L, -1.0)
    neck = lambda V: np.where(
        np.abs(V[:, 0]) < lim, V[:, 1] - c[1] + 0.05 * h + 0.36 * (V[:, 2] - c[2]), -1.0
    )  # below the chin, higher at the back
    b = surface(fn, np.array([-0.42, 0.02, -0.13]) * H, np.array([0.42, 0.90, 0.13]) * H, 0.0042 * H * fine)
    b = polish(b, 6)  # no ripples along the arms
    hd = surface(fn, np.array([-0.48, -0.45, -0.52]) * h + c, np.array([0.48, 1.06, 0.56]) * h + c, 0.0085 * h * fine)
    hd = polish(refine(hd, fn, 0.0030 * h * fine, bend=9), 4)
    P = (
        o
        + (np.stack(np.meshgrid((-0.30, 0.44), (-0.26, 1.10), (-0.60, 0.22), indexing='ij'), -1).reshape(-1, 3) * L) @ R
    )
    ha = surface(fn, P.min(0), P.max(0), 0.0125 * L * fine)
    for sx in (1, -1):
        b = zipped(b, ha if sx > 0 else ha.mirror(), wrist(sx))
    m = zipped(b, hd, neck)
    near = lambda V: np.where(
        np.abs(V[:, 0]) < lim,
        ramp(np.abs(neck(V)), 0.07 * h, 0.02 * h),
        ramp(np.abs((np.c_[np.abs(V[:, 0]), V[:, 1:]] - o) @ R[1] + 0.12 * L), 0.10 * L, 0.03 * L),
    )
    return polish(m, 6, near)  # the seams between coarse and fine parts must not show


def in_studs(s, H):
    return lambda P: s(P / F32(H)) * F32(H)


if __name__ == '__main__':
    import time

    t = time.time()
    if 'head' in sys.argv:
        s = head(neck=0.255)
        m = surface(head_fn(s), (-0.45, -0.30, -0.5), (0.45, 1.05, 0.56), 0.0085)
        print(m.tris, round(time.time() - t, 2))
        m = polish(refine(m, head_fn(s), 0.0030, bend=9), 4)
        eye = ball(EYE_R * 1.04, 24, 16).move(*EYE)
        M = (
            Model('h')
            .add('Head', m.painted(lambda c: c.fill('#b9b9b9')))
            .add('Eyes', (eye + eye.mirror()).painted(lambda c: c.fill('#d9d9d9')))
        )
        M.save('head.glb', maps=False)
    elif 'hand' in sys.argv:
        m = surface(hand(), (-0.32, -0.30, -0.60), (0.45, 1.10, 0.20), 0.011)
        m.V = m.V @ np.array([[0, 0, 1], [0, -1, 0], [1, 0, 0]])
        m.F = m.F[:, ::-1]
        if m.volume() < 0:
            m.F = m.F[:, ::-1]
        Model('h').add('Hand', m.painted(lambda c: c.fill('#b9b9b9'))).save('hand.glb', maps=False)
    elif 'skin' in sys.argv:
        J = skeleton(5.7)
        fn = figure(J)
        m = skin(fn)
        print('fine', m.tris, 'open', len(open_edges(m.V, m.F)), round(time.time() - t, 2))
        np.savez('skin.npz', V=m.V, F=m.F)
        Model('h').add('Skin', m.painted(lambda c: c.fill('#b9b9b9'))).save('skin.glb', maps=False)
    else:
        H = 5.7
        J = skeleton(H)
        b = body(J)
        b.ball((0, 0.935, 0.012), (0.046, 0.066, 0.056), k=0.012)
        m = surface(in_studs(b, H), np.array([-0.40, 0.0, -0.12]) * H, np.array([0.40, 1.02, 0.12]) * H, 0.005 * H)
        Model('b').add('Body', m.painted(lambda c: c.fill('#b9b9b9'))).save('body.glb', maps=False)
    print(m.tris, round(time.time() - t, 2), 's', 'open', len(open_edges(m.V, m.F)))
