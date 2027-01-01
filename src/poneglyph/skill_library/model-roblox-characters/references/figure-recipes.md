# Figure recipes

Everything a figure file can set, with the range that still looks good. Lengths without a unit are shares of the body height; face values are in head heights (chin 0, crown 1). The character's own left is +X, up is +Y, the front is +Z, 1 unit is 1 stud.

**Contents:** [Skeleton and proportions](#skeleton-and-proportions) · [Body](#body) · [Face](#face) · [Clothes](#clothes) · [Skin](#skin) · [Hair](#hair) · [Jewellery and loose parts](#jewellery-and-loose-parts) · [A part the toolkit lacks](#a-part-the-toolkit-lacks) · [Your own drawings on skin and cloth](#your-own-drawings-on-skin-and-cloth) · [Triangle budgets](#triangle-budgets) · [How the pipeline works](#how-the-pipeline-works)

## Skeleton and proportions

```python
C = Character('name', H=5.7, heads=7.5, frame=dict(...), build=dict(...), face=dict(...), detail=1.0)
```

| Setting | Meaning | Range |
| --- | --- | --- |
| `H` | height in studs | 5.25 to 6.5; 5.7 matches Roblox avatars |
| `heads` | body height divided by head height | 7.5 hero, 7.0 slim adult, 6.5 cartoon, 5 cute |
| `detail` | factor on every triangle budget | 1.0 NPC seen up close, 0.6 crowd |
| `frame=dict(arm=(0.1595, 0.139))` | length of upper arm and forearm | change both by the same factor |
| `frame=dict(angles=(48.3, 45.3))` | how far upper arm and forearm stand off the body, in degrees from straight down | 40 to 50 is an A-pose that rigs well |
| `frame=dict(shoulder=0.105, hip=0.045, stance=0.091)` | half distance of shoulder joints, hip joints, feet | shoulder 0.09 to 0.12 |

Measured posture of a relaxed game figure, built into `anatomy.skeleton`. Keep it unless you have a reason: these are the numbers that make a figure stand like a person and not like a pole.

| Joint | x (to the side) | y (height) | z (front) |
| --- | --- | --- | --- |
| shoulder | 0.105 | 0.808 | -0.030 (behind the middle of the trunk) |
| elbow | 0.224 | 0.702 | -0.025 |
| wrist | 0.309 | 0.618 | +0.046 (the forearm swings forward) |
| hip | 0.045 | 0.545 | 0 |
| knee | 0.072 | 0.313 | slightly back; the thigh bulges in front of this line, the calf behind it |
| ankle | 0.090 | 0.060 | -0.022 |
| chin | 0 | 0.868 at 7.576 heads | |

The hand hangs down from the wrist and turns a little inward. The armpit is a clear crease. The upper back is deep, the seat is flat.

## Body

```python
build=dict(muscle=1.0, bulk=1.0, shoulders=1.0, chest=1.0, waist=1.0, hips=1.0, bust=0.0)
```

| Setting | Meaning | Range |
| --- | --- | --- |
| `muscle` | 0 smooth, 1 athletic | 0 to 1.2 |
| `bulk` | thickness of arms and legs | 0.85 to 1.2 |
| `shoulders`, `chest`, `waist`, `hips` | width of the trunk at that height | 0.85 to 1.2 |
| `bust` | 0 to 1 | |

The trunk is a table of outlines (height, half width, front, back), the limbs are single chains of tubes with measured radii, and muscles are only pressed in and out softly on top. That order keeps a body clean: forms first, then a few wide, soft pushes. Many small pushes make a body lumpy.

## Face

```python
face=dict(jaw=1.0, nose=1.0, lips=1.30, brow=1.3, cheek=1.0, eye=1.0)
```

| Setting | Meaning | Range |
| --- | --- | --- |
| `jaw` | width of the lower face | 0.90 narrow to 1.06 broad |
| `nose` | width of nose and wings | 0.84 to 1.12 |
| `lips` | height of both lips | 1.0 thin to 1.35 full |
| `brow` | how far the brow bone stands out | 0.6 soft to 1.4 heavy |
| `cheek` | fullness of the cheeks | 1.0 to 1.6 |
| `eye` | size of the opening | 0.9 to 1.1 |

These six sculpt the features. The proportions of the face are a second set in the same `face=dict(...)`. They move the finished head softly, so skin, eyes, brows and hair go along:

| Setting | Meaning | Range (head heights) |
| --- | --- | --- |
| `wide` | width of the whole head, a factor | 0.94 narrow to 1.08 broad |
| `long` | lower face longer or shorter | -0.03 to 0.05 |
| `eyes_apart` | each eye outward or inward | -0.012 to 0.015 |
| `eye_tilt` | outer corners up or down | -0.008 to 0.010 |
| `nose_long` | tip and wings lower | -0.015 to 0.025 |
| `nose_out` | how far the nose stands out | -0.020 to 0.025 |
| `bridge` | bridge between the eyes higher or flatter | -0.012 to 0.015 |
| `mouth_wide` | corners of the mouth outward | -0.010 to 0.015 |
| `mouth_high` | mouth closer to the nose or to the chin | -0.012 to 0.012 |
| `chin_out` | chin forward or receding | -0.025 to 0.030 |
| `chin_wide` | pointed to square | -0.015 to 0.020 |
| `jaw_corner` | corner of the jaw below the ear | -0.020 to 0.020 |
| `cheekbones` | width at the cheek bones | -0.015 to 0.025 |
| `forehead` | fuller or flatter | -0.020 to 0.025 |
| `ears_out` | ears standing off | -0.010 to 0.030 |

```python
face=dict(jaw=0.92, nose=0.88, cheek=1.4, wide=0.95, long=0.04, nose_long=0.02, bridge=0.012, chin_wide=-0.012)   # narrow, long
face=dict(jaw=1.06, nose=1.12, wide=1.07, long=-0.03, eyes_apart=0.012, chin_wide=0.02, jaw_corner=0.02)          # broad, square
```

Without any of these, every head is the same neutral head, and two figures look like one person in two outfits. A person is recognised by proportions first: set at least four of them for every figure, clearly, in directions that fit the brief (age, weight, character). Skin tone, brows and hair come on top. Try them on `quick_head.py`, half a minute per head. More in `face-and-skin.md`.

## Clothes

Each garment is the body volume made larger and cut open; then it falls and creases by simulation, and pockets and straps are pressed on. Call them from the inside out: every layer lies on what was worn before.

```python
C.shoes(height=0.64, main='#d8d4c8', over='#35302d', suede='#5f5142', strap_='#5e3526', sole='#a39481', rubber='#1b1816', lace='#26231f')
C.trousers(pockets=('front', 'back', 'cargo', 'pouch'), straps=(0.262, 0.232), wide=0.0, layers=True, hem=0.070,
           paint=dict(base='#5d5444', strap_='#2b2a28', under='#8b8d90', roll='#34363a', snap='#4a4640'))
C.top('hoodie', paint=dict(base='#c2703a', rib='#a85c2a', lining='#7a4a22', zipper=None, sleeve=None))
```

| Call | Setting | Meaning |
| --- | --- | --- |
| `trousers` | `pockets` | any of `front`, `back`, `cargo` (on the thigh), `pouch` (small, lower leg) |
| | `straps` | heights of bands around the leg, `()` for none |
| | `wide` | extra width, -0.003 slim to 0.004 loose |
| | `layers` | True shows a second waistband above the belt line |
| | `hem` | height of the lower edge; 0.070 sits on the shoe |
| `top` | kind | `tee`, `tank`, `sweater`, `hoodie`, `jacket` (open front) |
| | cut values | `sleeve` 0 to 0.97 of the arm, `loose` 0.005 tight to 0.014 baggy, `hem` height of the lower edge, `hood=True`, `pocket='kangaroo'`, `gap` width of the open front, `bands=True` for cuffs |
| | paint | `base`, `rib` (cuffs, waistband), `lining`, `zipper`, `sleeve` (other colour for the arms), `extra(c)` your own print |
| `shoes` | `height` | 0.64 high-top; lower values give a low shoe |

Rules that came out of the comparisons:

- **Calm cloth.** A few long folds where the cloth is pulled (knee, crotch, elbow, above the shoe). Many small folds look like crumpled paper.
- **Pockets are pressed onto the cloth**, they are not boxes glued on. Shape and paint share one drawing, so the seam sits exactly on the edge.
- **One base colour per garment**, a slightly darker tone in the folds, a soft seam, a little wear on edges. No pattern noise.
- **Shoes** are one sculpt with a clear sole, a toe cap and a heel counter; their shape reads from far away, laces barely do.
- A top that is not there (bare torso) simply is not called.

## Skin

```python
C.skin(tone='#9b5c46', warm='#a8432e', deep='#45201a', glow='#c47c58', lips_='#542e2a', lip_low='#663a39',
       eyes='#3a2114', hair=1.0, fade=0.3, stubble=0.35, brow='#120b09', brows=0.35, parts=None, draw=None)
C.brows('#0f0a09', thick=0.0182, arch=1.0)
```

| Setting | Meaning |
| --- | --- |
| `tone` | base skin colour; choose `warm` (redder, for ears, nose, knuckles), `deep` (shade) and `glow` (lighter) from the same family |
| `lips_`, `lip_low` | upper and lower lip, each ONE flat colour; the lower lip is a little lighter |
| `eyes` | iris colour |
| `hair` | 1 paints the scalp in hair colour under modelled hair, 0 leaves skin (bald, or hair that covers everything) |
| `fade` | 0 = full hair to the hairline, 1 = faded sides |
| `stubble` | 0 none, 0.25 shadow, 0.45 clear |
| `brows` | strength of the painted brow shadow under the modelled brows |
| `parts` | root directions from `roots(count, spread)`: thin parting lines are painted between them |
| `draw` | your function `draw(c)` that paints on top, for tattoos, scars, face paint |

When you change `tone`, change the lips with it: lips are the skin tone shifted toward red-brown and darker (upper lip about 0.65 of the cheek's brightness, lower about 0.78).

## Hair

Hair is modelled, not a painted cap. Every lock starts on the scalp, is combed, falls under gravity and is pushed out of the head.

```python
C.hair(tied(C.fig, base='#4a2818', light='#96603c'))                         # ponytail
C.hair(strands(C.fig, bob(x0=0.06, length=0.52, fringe=0.20)))                # loose hair as flat overlapping strands
C.hair(strands(C.fig, swept(side=1.0, length=0.20), base='#2a1a12'))          # short, combed to one side
ROOTS = roots(30, 76)                                                         # 30 root directions over 76 degrees of the scalp
C.hair(locks(C.fig, parted(0.05, 0.40, 0.52, 0.56), where=ROOTS, r=0.0125, cuffs=0, gravity=1.0,
             sides=5, rows=17, bump=0.12, wild=0.05, rise=0.05, band='#2a2624', skip=behind))   # thin braids
```

| Setting of `locks` | Meaning |
| --- | --- |
| `r` | radius in head heights: 0.0125 thin braids, 0.0275 thick twists |
| `bump` | the radius goes up and down from row to row, so the outline shows a braid |
| `gravity`, `rise` | how quickly a lock falls, how far its root stands up |
| `wild` | random spread of directions |
| `cuffs`, `band` | number of metal cuffs, colour of a small wrap near every tip |
| `skip(p)` | True leaves out a root; use it to keep braids behind the hairline |
| `where` | your own root directions; pass the same to `C.skin(parts=...)` so partings and braids agree |

Loose hair (`strands`) needs at least 110 strands (130 is the default), or the scalp shows between them; a `fringe` or a `swept` length above 0.22 hangs over the eyes. 120 strands are about 10,000 triangles of the 20,000 a head mesh may have. Set `C.skin(hair=1.0, fade=0.0, brow=<hair colour>)` with it, so the scalp under it has the hair colour. It is coarser than the braids and the ponytail: from close up single strands show.

Rules: paint the scalp under hair in hair colour so gaps show hair, not skin. The hairline is high in the middle of the forehead and runs in a straight slope down to behind the ear (`looks.HAIRLINE`); the sides above the ear can be bare. No lock grows in front of the painted hairline. Partings are thin lines.

## Jewellery and loose parts

```python
short = C.necklace(length=0.375, r=0.017, weight=0.0015)     # a rope that hangs on the body by its own weight
C.links(short)                                               # chain links along it
long_ = C.necklace(0.435, 0.021, 0.004); C.cord(long_)       # a plain cord
c, n = C.hang_at(long_, below=0.10)                          # place and outward direction for a pendant
C.add('Pendant', ball(0.056, 14, 9).move(*c).painted(metal_paint('#b9b6ae', '#55524c', 0.32), crease=180), 'UpperTorso')
C.ring(finger=2, side=1); C.studs(color='#d2a64a')           # finger ring, ear studs
```

`C.add(name, mesh, bone)` attaches any mesh from `meshkit` (`ball`, `tube`, `box`, `link`) rigidly to one bone. Jewellery lies on the body because a small solver lets it fall onto the surface; do not place it by guessed coordinates, it will float or sink. See `example_performer.py` for a pendant with a ring and for loose strap ends laid on the trousers.

## A part the toolkit lacks

Anything rigid can be made with the same tools the body is made of: describe it as a volume, take its surface, reduce, paint, attach. A close cap is the head made a little thicker and cut off along a line:

```python
h, ho = C.fig.h, C.fig.head                     # head height in studs, position of the chin


def cap(P):                                     # the head 0.035 head heights thicker, cut along a line that is higher in front
    q = (P - ho) / h
    return np.maximum(C.fig(P.astype(F32)) - 0.035 * h, (0.60 + 0.28 * q[:, 2] - q[:, 1]) * h)


m = surface(cap, ho + np.array([-0.42, 0.40, -0.50]) * h, ho + np.array([0.42, 1.12, 0.52]) * h, 0.014 * h)
C.add('Cap', unwrap(reduce(m, 900).painted(lambda c: c.fill('#b23a2e', rough=0.9))), 'Head', material='head')
```

This cap was built and looked at on a test head (900 triangles, sits above the brows and the ears). The same idea gives a helmet (thicker, lower line), a collar or a bracelet (the body made thicker between two heights, attached to that bone), glasses and badges from `tube`, `box` and `prism`. Put hair under a cap only where it stays below the rim, or the locks come through. Cloth that must fall and crease (skirt, coat) is more work: it needs a cut like `Top` in `outfit.py` and the simulation in `cloth.py`. Say to the user which parts are your own additions.

## Your own drawings on skin and cloth

`art.Ink` draws line art from code (planets, moons, stars, suns, a moth, bands, constellations) as a grey picture; `art.sample(picture, u, v)` reads it. Wrap a picture around an arm by angle and length along the arm, or lay it flat on the chest:

```python
arm = Ring([J['LeftUpperArm'], J['LeftLowerArm'], J['LeftHand']])
def tattoos(c):
    t, angle, r = arm(np.c_[np.abs(c.P[:, 0]), c.P[:, 1:]])          # position along the arm, angle around it, distance
    ink = art.sample(art.sleeve_left(), ((angle - 90) / 360 + 0.5) % 1, t / 0.95) * (r < 0.055 * C.H)
    c.color = mixc(c.color, '#23181a', ink * 0.8)
C.skin(draw=tattoos)
```

Tattoos are thin dark lines with skin showing through, strength about 0.8, never solid black areas. Draw your own motifs; do not copy the tattoos of a real person.

## Triangle budgets

| Part | NPC seen up close | Avatar body limit |
| --- | --- | --- |
| head with hair, eyes, brows | about 13,000 (skin 6,000 to 12,600) | 4,000 |
| trunk | about 9,000 | 1,750 |
| each arm with hand | about 2,500 (hand 1,300) | 1,248 |
| each leg with trousers and shoe | about 4,500 (trousers 7,000 for both, shoe 1,350) | 1,248 |
| one mesh object | never more than 20,000 | |

For an avatar body use `C.shoes(tris=420)` and `C.skin(tris=5000)` without clothes, hair and gear: about 8,500 triangles, every part inside its limit. Eyes and brows count toward the head.

Triangles go where the eye goes: around eyes, nose, the line of the mouth, ears, fingers; few on the scalp under hair, the back and the thighs. Set them with `tris=` on each call or all at once with `detail=`.

## How the pipeline works

Know this when a result surprises you:

1. **Volume.** Body, head and hands are one soft volume (`sculpt.Sculpt`): outline tables (`slices`), tubes (`chain`, `limb`), balls, planes that cut, and wide soft pushes. A push must come after the forms it should change. Unions inflate: where a width must hold, use a small melt value `k`.
2. **Surface.** A dense surface is taken from the volume and refined (`surface`, `refine`), then smoothed where needed (`polish`).
3. **Clothes** fall onto that surface (`cloth.Cloth`).
4. **Reduction.** Each piece is reduced to its budget with a weight function that keeps triangles at eyes, mouth line, nose base and ears (`reduce`).
5. **Detail** that the reduction removed comes back as a normal map baked from the dense surface. Keep it out of thin lines such as the mouth.
6. **Paint** happens in 3D on the dense surface (`looks`), then colour, roughness, metalness and a weak contact shading are baked into two texture sets.
7. **Rig.** Every joint has one smooth field; its zero line is the cut between two parts and the weights change softly around it, so points on a cut have the same weights on both sides and no gap opens. Normals are computed before the cuts for the same reason.
