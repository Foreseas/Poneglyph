# The overlay method

How to compare two 3D models so that the result is a list of places and amounts. Worked out while rebuilding a game character next to its reference: the whole-figure mean difference went from 1.4 % to 0.7 % of the body height in two rounds, and a test on a separate target head went from 0.21 % to 0.08 % of the head height in one round.

**Contents:** [The common frame](#the-common-frame) · [Order of work](#order-of-work) · [Reading the overlay sheet](#reading-the-overlay-sheet) · [Tables](#tables) · [Comparing paint](#comparing-paint) · [Blender as the second look](#blender-as-the-second-look) · [Tolerances](#tolerances) · [A worked round](#a-worked-round) · [What you may take from a reference](#what-you-may-take-from-a-reference)

## The common frame

Two models are comparable only in one frame. All tools build it the same way:

- **Span.** Two landmarks that mean the same in both models become 0 and 1. You give them as shares of the height of each file, `low:high`. Whole figure: soles to chin (`0:0.868` in one file, `0:0.864` in the other). Head: chin to crown.
- **Middle.** The middle of the bounding box in x becomes x = 0. For a face, the middle between the eyes is better than the box when hair hangs to one side.
- **Level.** The front surface at one calm height is set to the same depth in both (`--level`). Choose a place that is surely right or that you do not want to judge: the forehead for a head, a height just above the chin for a figure.
- **Units.** Everything is then in units of the span, so "0.01" means 1 % of the distance between your landmarks.

Finding the share of a landmark: `inspect_model.py` prints heights as shares; for your own model the build script knows them (the character toolkit writes chin height and head height into a `.json`). Divide by the height of the file, lowest point to highest point, including hair and soles.

A wrong span is the most common error. If the first overlay says that everything from the knees to the shoulders is 1 to 2 % too low, suspect the span before you move the skeleton.

## Order of work

1. Whole model, four views (front, side, back, three-quarter): posture, proportions, widths.
2. Large parts: trunk, arms, legs, head as a block, neck.
3. Features: nose, mouth, eyes, ears; pockets, straps, shoes.
4. Paint without light: tones, then grain.
5. Lit pictures as the final look.

Never skip upward. A shoulder joint that sits 0.1 stud wrong moves the arm, the hand, the clothes and the way the head sits; an error ten times smaller in the nose is all a face needs to look wrong. Fix the big thing first and the small things often shrink with it.

One change per round, by the measured amount. Measure again after it: the number must go down and no other number may go up. When a change does nothing, find out why (in a volume sculpt, a push placed before the form it should change has no effect) before you add more.

## Reading the overlay sheet

`overlay.py` writes rows of pictures, one column per view:

| Row | Shows | Read it for |
| --- | --- | --- |
| `own`, `ref` | each model as grey clay | the general impression without paint |
| `mix` | both half transparent, own warm, reference cold, with outlines (own red, reference blue) | silhouette: where one outline lies outside the other |
| `lines` | level lines of the depth, like a map | FORM: lines that bend differently mean a different shape; lines that bend alike but lie apart mean the same shape at another position |
| `diff` | red = own surface too far in front, blue = too far back, white = equal | where and how much; `--range` sets the amount that gets full colour |

The text output is the part to act on: the mean difference per view and the largest differences as `x, y, z, amount, radius`. A row such as `0.196 0.176 0.138 -0.0509 0.026` says: at this point your surface lies 0.05 behind the reference over a patch of radius 0.026. That is a push of that size at that place, or a width to raise.

Use a tight window for parts (`--window=-0.14:0.14,0.28:0.58` for a nose) and views that show the form: 0, 60 and 90 for noses and mouths.

## Tables

| Tool | Gives | Typical finding |
| --- | --- | --- |
| `outline_table.py` | per height: half width of the middle piece, outermost half width, front, back | "neck 0.008 too wide at chin level", "belly 0.011 too far forward at 0.70" |
| `depth_lines.py --v 0,0.03,0.06` | depth down vertical lines | profile of nose, lips and chin; lips too full or too flat |
| `depth_lines.py --h 0.385,0.42` | depth along horizontal lines | where an edge lies: a nose wing that is too narrow shows as one large negative number at the place where the reference still stands out |
| `depth_lines.py --cut 0.05,0` | cross-sections: half width per depth, widest, rear, front | a neck that is a cylinder where the reference is a wedge; arms too thick in depth |

A silhouette can agree while the cross-section does not. Measure both for necks, arms and legs.

## Comparing paint

Form and paint must be judged apart, and paint must be judged apart from light.

1. Render both with the same camera and without light: `bl_render.py model.glb out --span ... --window=... --albedo --nometal`.
2. `compare_renders.py own_0.png ref_0.png sheet.png --window=... --at chin=0,0.07 cheek=0.16,0.33 under_eye=0.125,0.475`.
3. Read per place: r g b of both, the brightness ratio own / reference, and the grain of both.

- Ratio 0.95 to 1.05: the same tone. Outside that, change the paint there by that factor.
- Grain is the fine contrast in percent of the brightness. Skin without stubble has under 1 %, light stubble 1.5 to 3 %, a stubbled chin about 5 %. If the tone matches but your grain is three times higher, your dots are too coarse: that reads as dirt. If the tone is right and the grain is zero where the reference has 3 %, you painted a shadow where there is texture.
- Compare relations inside one model too (lip against cheek, under-eye against cheek). They carry over to another skin tone.

Blotches are a paint error with a typical cause: darkening computed from curvature, applied to fine forms. In a without-light render they show as dark spots beside the nose, under the eyes and in the mouth line that the reference does not have. Test the cause by building two quick variants, each with one suspect switched off.

**The metal trap.** Files converted from other engines often store a specular value in the metal channel. Blender then renders the skin half metallic: darker and greyer than its texture. If you match a lit render of such a file you will darken your paint for nothing. Always pass `--nometal` for the reference when comparing, and match the albedo.

## Blender as the second look

The Python tools (`overlay.py`, `preview_glb.py`) are quick and need nothing installed. Blender is the independent check and the renderer the user will judge with:

```
blender -b --factory-startup -P bl_render.py -- own.glb out/own --span 0:0.864 --views 0,40,90 --size 900
blender -b --factory-startup -P bl_render.py -- ref.glb out/ref --span 0:0.868 --views 0,40,90 --size 900 --nometal
python -B compare_renders.py out/own_0.png out/ref_0.png out/front.png
```

- The camera is orthographic and straight on, so pixels are comparable. A perspective camera is not.
- By default the stored meshes are rendered (bind pose, no node scale), the same as the measuring tools see. Use `--keep-pose` only to look at a pose.
- `--drop Hair` leaves out objects by name when they hide what you compare.
- Run one Blender at a time on a small machine, and not while a build runs.
- When you put pictures on one sheet, keep their aspect ratio.

## Tolerances

When to stop, in units of the span:

| Level | Good | Comment |
| --- | --- | --- |
| whole figure, mean difference per view | under 0.007 | of soles-to-chin; clothes and hair by design can hold it there |
| trunk, limbs: outline and depth | within 0.005 to 0.008 | |
| head, mean difference | under 0.002 | of chin-to-crown |
| nose, mouth, eye: depth along lines | within 0.005 | 0.01 at a nose wing is visible |
| tones without light | ratio 0.95 to 1.05 | |
| grain | within a factor of 1.5 | |

Numbers end the argument about small things, but they do not replace looking. When all tables are inside tolerance and the picture still looks different, the cause is usually something that was never measured: a cross-section, the hairline, the eye white, the neck. Find a table for it.

## A worked round

Own head against a target head, span chin to crown, level at the forehead:

```
yaw 0: mean difference 0.0021; largest: x, y, z  amount  radius
     0.196  0.176  0.138  -0.0509  0.026
     0.057  0.389  0.407  -0.0333  0.015
```

The first row lies at the corner of the jaw, the second at the nose wing. `outline_table.py` gives a half width of 0.234 against 0.243 at height 0.20; `depth_lines.py --h 0.385` gives -0.045 at x = 0.06 and 0.000 at x = 0.08: the steep wall of the wing lies between 0.04 and 0.06 in the own head and between 0.06 and 0.08 in the target. So: jaw wider by 4 %, nose wider by 10 %. After that one change the mean difference is 0.0008, the jaw is within 0.003 and the wing within 0.006. Another small step finishes it.

## What you may take from a reference

Measuring is fine: proportions, joint positions, widths, triangle budgets, how many texture sets, tones as relations, which forms exist. Those are facts and working methods.

Not fine: using the mesh or textures themselves, wrapping your surface onto the reference vertex by vertex, or rebuilding the likeness of a real person, a brand mark or a recognisable character. Roblox removes such uploads and suspends repeat accounts, whatever licence a download page claims. When the reference is such a thing, match its quality and design the look yourself, and say so in your report.
