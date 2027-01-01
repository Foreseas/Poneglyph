# Face and skin

A face fails in small amounts: half a percent of the head height at the nose wing is visible. These are the proportions and paint rules that held when a head was matched to a professional game head by overlay. They describe a stylised adult head, not one person. Use them as the neutral starting point and move a few of them clearly to design your own character.

Units: head heights. Chin 0, crown 1, x to the side from the middle, z to the front with the ears at 0.

**Contents:** [Working order](#working-order) · [Proportions](#proportions) · [Nose](#nose) · [Mouth](#mouth) · [Eyes and brows](#eyes-and-brows) · [Jaw, cheeks, neck](#jaw-cheeks-neck) · [Skin paint](#skin-paint) · [Stubble](#stubble) · [Scalp and hairline](#scalp-and-hairline) · [Measured tones](#measured-tones)

## Working order

1. Skull and jaw outline, in clay, from front and side.
2. Neck and how the head sits on it.
3. Nose, then mouth, then eye sockets, eyes and lids, then ears.
4. Only now colour: skin tone, lips, eyes, brows, stubble, scalp.
5. Look in the target renderer (Blender) from the front, 40 degrees and the side.

Use `quick_head.py` for all of it: half a minute per try. Change one place per try, by a measured amount.

## Proportions

| Landmark | Height | Notes |
| --- | --- | --- |
| eye line (middle of the eyeball) | 0.527 | a little above the middle of the head |
| brow | 0.59 to 0.62 | |
| nose tip / base of the nose | 0.38 / 0.355 | |
| line between the lips | 0.235 | |
| top of the upper lip, middle | 0.297 | |
| lower edge of the lower lip, middle | 0.171 | |
| fold under the lower lip | 0.14 | |
| hairline, middle of the forehead | 0.88 | |
| ear | 0.36 to 0.58 | at z = 0 |

| Half width at | Value |
| --- | --- |
| eyeball centre | 0.1215 |
| eye opening | 0.075 inner corner to 0.168 outer corner |
| nose wing | 0.078 |
| mouth corner | 0.104 |
| brow | 0.045 to 0.218 |

Depth of the profile (z): forehead about 0.40, bridge between the eyes 0.37, nose tip 0.476, upper lip 0.448, line of the mouth 0.415, lower lip 0.430, fold under it 0.367.

## Nose

The nose is ONE form made of cross-sections from the bridge down, plus three additions: a ball for each wing, a ball for the tip, and a thin wall between the nostrils.

- Half width going down: 0.050 at height 0.44, 0.058 at 0.42, 0.071 at 0.40, 0.078 at the wing (0.37 to 0.385).
- The wing has a **steep outer wall**: the surface drops by 0.05 within 0.007 of width. A wing that fades into the cheek makes the nose look swollen, a wing melted with too little blend looks like a stuck-on ball. Blend values that worked: 0.024 for the cross-sections, 0.019 for the wing.
- The cheek right beside the nose is full; do not dig a trench there.
- Nostrils are a soft dent plus a painted darker tone, not holes.
- The skin under the nose stands nearly as far forward as the upper lip.

## Mouth

- Both lips come from one outline table (`anatomy.LIP`): the upper lip is a broad arch that is highest at x = 0.028, not a sharp bow.
- No hard edge around the lips in the form. The upper lip gets its edge from a soft, weak light rim painted just above it (strength about 0.16, width 0.0065); stronger and it reads as a drawn outline.
- The line between the lips is an asymmetric groove: steeper on the side of the upper lip. Keep the normal map out of it and give the mesh extra triangles there, or the line breaks up.
- Each lip is one flat colour with at most 2 % of soft variation. The corners end in the skin, without a dark dot.
- The lower lip stays full toward the corners.

## Eyes and brows

- The eyeball is smaller and sits deeper than you think: radius 0.054, centre at z 0.288. A larger ball shows beside the outer corner.
- The opening is an almond (`anatomy.almond`): the upper lid stays high over the inner two thirds and drops late; the lower lid is flatter. The outer corner sits a little higher than the inner one (0.5235 against 0.5144).
- Iris radius about 0.026, pupil 0.012. The iris is slightly dished so that it catches the shadow of the upper lid.
- Eye white is greyish and matt (about `#717469`), darker under the upper lid. Pure white stares.
- One small, soft point of light at the edge of the pupil, on the same side in both eyes.
- Lids: a thin dark edge on the upper lid, less on the lower; a broad black band reads as eyeliner.
- The area under the eye is one broad, soft, darker smudge: about 0.78 of the cheek's brightness. Too light and the face looks flat; too dark or with a hard edge and it looks tired.
- Brows are modelled as a thin raised form with their own outline table (`anatomy.BROW`) and a painted shadow beneath.

## Jaw, cheeks, neck

- The lower face is a broad hull, and slanted planes cut its lower corners. The jaw line runs at about 47 degrees from the chin to the corner under the ear.
- Cheeks are a few wide, soft pushes. Never many small ones.
- The neck is a wedge seen from above: narrow at the throat, widest behind the ears. Half width at chin level: 0.05 at the front, 0.21 at the level of the ears, 0.30 at the back.
- The muscle from the neck to the shoulder must end below the chin. If it reaches higher, the neck reads as wide as the jaw.
- Only a small melt between head and neck, or the chin disappears.

## Skin paint

- **Broad and clean.** One base tone, redder where bone and cartilage lie under the skin (ears, nose, knuckles, elbows, knees), slightly darker in the big hollows.
- **Almost no painted light**: about 4 % from top to bottom. The engine lights the model; strong painted light fights it.
- **Shade is a darker skin tone**, never grey or black.
- **No automatic groove darkening on the face.** Darkening by curvature works on cloth and bodies; on the fine forms of a face it paints blotches beside the nose, under the eyes and a dark stroke into the mouth line. Paint the few face shadows by hand as soft blobs: under the brow, under the eye, the nostrils.
- **Baked contact shading stays weak** around mouth and nose (about 0.15 of its normal strength).
- Skin is matt: roughness about 0.95, metalness 0. Lips a little smoother.
- Compare paint without light. When you match a reference, render both with `bl_render.py --albedo --nometal` and read tones as numbers with `compare_renders.py` from the measuring skill. A reference that was converted from another engine may carry a value in the metal channel that renders its skin darker than it is painted; matching a lit picture then makes your paint too dark.

## Stubble

Stubble is the skin tone made darker, with very fine dots; it is not black hair.

| Zone | Brightness of the skin there | Grain |
| --- | --- | --- |
| chin and jaw | about 0.70 of the cheek | about 5 % |
| above the upper lip, following its arch, fading toward the nose | 0.85 | 3 % |
| right under the lower lip | 0.86, lighter than the chin | 2.5 % |
| beside the mouth corners | 0.92, only a hint | 1.5 % |
| cheek | 1.0 | under 1 % |

Coarse dots read as dirt; a moustache band with straight edges reads as a rectangle. Keep the band narrower at the sides of the jaw and stop it at the jaw line: the neck under the jaw stays clean.

## Scalp and hairline

- Under modelled hair the scalp is painted in hair colour with a soft edge.
- Hairline seen from the side (height → z behind which hair grows): 0.37 → -0.25, 0.54 → -0.20, 0.64 → -0.12, 0.72 → -0.02, 0.79 → 0.11, 0.82 → 0.24, 0.88 → 0.30. High in the middle of the forehead, a straight slope down to behind the ear.
- Faded sides: the edge is wider and softer toward the ear.
- Partings between braids are thin lines, about a third lighter than the hair. Wide bright partings turn the scalp into a football.

## Measured tones

Painted colour (without light) of a medium-dark skin, as r g b, to show the relations. Scale all of them together for another skin tone.

| Place | r g b | relative to the cheek |
| --- | --- | --- |
| forehead | 149 89 67 | 1.06 |
| cheek | 141 84 65 | 1.00 |
| neck | 138 82 62 | 0.98 |
| groove under the nose | 119 70 53 | 0.84 |
| under the lower lip | 114 67 51 | 0.81 |
| lower lip | 111 64 60 | 0.79, redder |
| under the eye | 109 65 48 | 0.78 |
| jaw with stubble | 105 62 47 | 0.74 |
| chin with stubble | 100 59 44 | 0.70 |
| upper lip | 96 53 47 | 0.68, redder |
