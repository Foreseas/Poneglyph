---
name: model-roblox-characters
description: "Build game-quality humanoid characters for Roblox: sculpted body and face, simulated clothes, modelled hair, jewellery, painted and baked textures, R15 rig, then check and export through Blender the way Roblox Studio needs it. Use this whenever someone wants a Roblox character, NPC, hero, performer, skin, outfit, avatar body or custom rig, wants a figure 'like this reference' or 'like a battle-royale skin', complains that a figure looks like a toy, has blotchy skin or a wrong face, or asks what must be right in Blender before a character goes into Roblox - even if they only say 'make me a character'."
compatibility: Python 3.9 or newer with numpy and Pillow builds the figure. Blender 4.2 or newer (tested with 5.3) is used for the final check, renders and export; without Blender the figure still builds and is checked by the Python tools.
metadata:
  version: "2.1.0"
  status: "partial"
  basis: "a toolkit written for this skill that sculpts, dresses, paints and rigs a figure; tuned by overlay against a commercial game character (mean outline difference 0.7 % of the body height, skin tones within 2 to 6 %); three example figures built from fresh copies and taken through Blender 5.3 (check, repair, FBX and GLB round trip); Roblox limits from the Creator Docs, read 2026-12-31"
  not-checked: "no import into Roblox Studio; the table for modelling by hand in Blender was not run; an avatar-system body meets the triangle budgets but not the closed-mesh check; loose hair is coarser than braids and ponytail; parts outside the toolkit were tested only with one cap"
  tags: "roblox, blender, 3d-modelling, character, npc, avatar, r15, rigging, textures, glb, fbx"
  requires: "python, shell, file-editing, image-viewing"
  example-task: "Build a street musician NPC with braids, an open jacket and worn trousers for my Roblox city game and export it from Blender."
  resources: "references/figure-recipes.md, references/face-and-skin.md, references/look-and-fix.md, references/blender-for-roblox.md, scripts/meshkit.py, scripts/sculpt.py, scripts/cloth.py, scripts/garment.py, scripts/anatomy.py, scripts/outfit.py, scripts/footwear.py, scripts/hair.py, scripts/gear.py, scripts/looks.py, scripts/art.py, scripts/rig.py, scripts/character.py, scripts/example_performer.py, scripts/example_courier.py, scripts/example_baker.py, scripts/quick_head.py, scripts/preview_glb.py, scripts/check_glb.py, scripts/bl_render.py, scripts/bl_roblox_check.py, assets/examples.jpg"
---

# Model Roblox characters

You write one short Python file. The scripts turn it into a finished figure: a body sculpted as one soft volume, clothes that were cut and fell by simulation, twisted hair, jewellery that hangs, skin and cloth painted in 3D and baked into textures, cut into the 15 parts of an R15 rig. Blender then checks the file and exports it the way Roblox Studio wants it.

Open `assets/examples.jpg` first. It shows three figures that share nothing but the method: other build, other face, other skin, other hair, other clothes. That is the level to reach, and it is the proof that the figure comes from the brief. The examples are there for the syntax and the quality. They are not the design: a new figure that looks like one of them with other colours is a failed job. The method was learned by rebuilding a commercial game skin until an overlay of both showed a mean difference under 1 % of the body height and skin tones within a few percent; the numbers in the scripts come from those measurements. The designs you build with it are your own.

## When to use / not

- Use it for NPCs, playable characters and outfits in Roblox, and for bodies meant for the avatar system.
- Use it when a figure "looks like a toy", "has a wrong face" or "has blotches": `references/look-and-fix.md` maps what you see to the cause.
- Use it when the user works in Blender and asks what has to be right for Roblox: `references/blender-for-roblox.md`.
- If there is a 3D reference to come close to, measure it with the skill `measure-3d-model-references` first and keep comparing while you build.
- Not for stages, vehicles, planets, inflatables or buildings (`model-roblox-set-pieces`), four-legged animals, animation clips or game code.
- Do not rebuild a real person, a brand or a character from a game or film. Take proportions and method; design the look yourself.

## Files

| File | Read or run it when |
| --- | --- |
| `scripts/example_courier.py` | first, for the syntax: the smallest complete figure, 40 lines |
| `scripts/example_baker.py` | you want to see how far from the other two a figure can be: short, round, fair, loose hair |
| `scripts/example_performer.py` | you need tattoos, braids, necklaces on a top, rings, loose straps |
| `references/figure-recipes.md` | you write your own figure: every setting of body, face, clothes, hair, gear, with ranges |
| `references/face-and-skin.md` | the face or the skin does not look right, or you match a reference face |
| `references/look-and-fix.md` | something looks wrong and you do not know why |
| `references/blender-for-roblox.md` | before any export, import or question about Blender and Studio |
| `scripts/quick_head.py` | you work on a face: builds only the head in half a minute |
| `scripts/preview_glb.py`, `scripts/check_glb.py` | look at the result and check the file, no Blender needed |
| `scripts/bl_render.py`, `scripts/bl_roblox_check.py` | look at it in Blender, check, repair and export for Studio |
| the other scripts | the toolkit; read a module's first lines when you need more than the recipes give |

## Steps

1. **Fix the brief in one paragraph, then turn it into settings before you open an example.** Who is it, what makes the outline readable from 30 studs away, which three colours. Then write down one decision per line: height and head count, build, at least four face proportions, skin family, hair style and colour, each garment and its cut. What the brief leaves open you decide yourself, and differently from the examples. A figure is only new when most of these lines differ from every example. Decide the target: NPC or player character in one experience (the normal case, clothes and hair are part of the body meshes), or a body for the avatar system (strict budgets, see the Blender reference). If the user did not say, take the NPC.

2. **Copy `scripts/` to a working folder and run an example unchanged.** `python -B example_courier.py` takes a few minutes the first time; every slow stage is cached on disk, so later runs only rebuild what changed. `draft` (default) bakes 1024 maps, `full` 2048 and writes the PNG maps, `geo` skips textures for clay pictures, `new` forgets the cache.

3. **Write your figure from your list of settings.** Take the order of the calls and the spelling from an example, and no value. Order matters, because each layer lies on the one before: `Character(...)`, shoes, trousers, top, skin, brows, hair, jewellery, `finish()`. Start with proportions and build only: `Character(name, heads=..., build=dict(...), face=dict(...))`, then `python -B yourfile.py geo` and look.

4. **Look at the whole figure before any detail.** `python -B preview_glb.py name.glb -o sheet.png --views 0,35,90,180`. Judge in this order and fix in this order: outline and posture, proportions, clothes, hands and feet, face, paint. A shoulder that sits 2 % too low makes the best face look wrong, and no face work repairs it. Seen from the side a relaxed figure is no straight pole: shoulders behind the middle of the trunk, forearm swinging forward, thigh in front of the calf.

5. **Work on the face with the quick head.** `python -B quick_head.py lab "dict(jaw=0.95, nose=1.1)" bald` builds only the head in half a minute. Change one thing, build, look from the front, 40 degrees and the side. Clay first (`preview_glb.py --mode clay`), colour later: paint hides form errors and form errors make paint look wrong. When the head is right, move its settings into the figure. `references/face-and-skin.md` holds the measured proportions and the paint rules.

6. **Paint calm.** Skin is broad, clean gradients; almost no painted light; shade is a darker skin tone, never grey. No automatic groove darkening on the face: on fine forms it paints blotches beside the nose, under the eyes and into the mouth line. Cloth gets one base colour, soft seams and a little wear. If something looks dirty, there is noise where a gradient should be.

7. **Check the file.** `python -B check_glb.py name.glb --target npc` (or `avatar`). It must end with `RESULT ready for import`. Then bend it: `python -B preview_glb.py name.glb -o run.png --pose run` (also `reach`, `sit`) shows gaps at joints and clothes that tear.

8. **Take it through Blender.** `blender -b --factory-startup -P bl_roblox_check.py -- name.glb --fix --out name.fbx` checks what Studio is strict about (transforms applied, scale 1, at most 4 joints per vertex, one material and one UV map per mesh, 20,000 triangles per mesh, names, which way it faces), exports with the documented settings and reads the export back. It must end with `ROUND TRIP ok`. Use `.glb` as output when there is no animation: it keeps roughness and metalness, FBX does not. Render it once with `bl_render.py` too: Blender's renderer is the independent second look, and it is what the user will see.

9. **Hand over** the `.glb` or `.fbx`, the PNG maps, a preview sheet, the triangle counts, and the import settings from `references/blender-for-roblox.md`. Say plainly what you could not test (usually the import into Studio itself). Uploading to Roblox creates permanent assets: let the user do it or ask first.

## Pitfalls

- **The example as the design.** The commonest failure of anyone who learns from examples: the new figure has the example's face, build and hair with other colours. Start from the brief, set the face proportions, and put your figure next to `assets/examples.jpg`: it must read as a fourth person.
- **A part the toolkit lacks, quietly left out or swapped.** If the brief asks for a skirt, a hat, a beard or glasses, build the part (see "What the toolkit covers") or say that it is missing. Do not hand over trousers and call it done.
- **Detail before the whole.** The commonest way to lose a day. Overlay or at least compare the whole figure first.
- **Judging form on a painted model, or paint on a lit one.** Compare form in clay, paint without light (`bl_render.py --albedo`), and only then the lit picture.
- **A neck as wide as the jaw.** The muscle from neck to shoulder must end below the chin, and the neck is a wedge seen from above: narrow at the throat, widest behind the ears.
- **A nose that melts into the cheek** looks swollen. The wing is a form of its own with a steep outer wall.
- **Lips with a drawn outline.** Each lip is one flat colour; the edge is a soft, weak light rim above the upper lip.
- **Coarse stubble dots** read as dirt. Stubble is an even darker skin tone with very fine dots, strongest on chin and jaw.
- **Wide bright partings** between braids turn the scalp into a football. Thin lines only, and no braid in front of the painted hairline.
- **Hair, clothes and gear on an avatar body.** For the avatar system they are separate accessories; for an NPC they belong to the body meshes.
- **Scaling a mesh after it was painted** shifts the texture space; scale before painting, or repaint.
- **Old pictures.** Delete previous renders before you render again, or you judge yesterday's model.
- **FBX from Blender without "FBX Unit Scale", with leaf bones, or with unapplied transforms** arrives in Studio at the wrong size, with extra joints or with broken animation. The check script catches all three.

## What the toolkit covers, and what it does not

| Part | Covered | Tested how far |
| --- | --- | --- |
| Body | adults from 5 to 7.5 heads, slim to heavy, bust 0 to 1, muscle 0 to 1.2 | three examples from athletic to round |
| Face | 6 feature settings and 15 proportions (`references/figure-recipes.md`, Face) | three test heads at the ends of the ranges, three examples |
| Skin | any tone family, stubble, tattoos and marks as your own drawing | light, medium and dark skin |
| Hair | thin braids and thick twists, ponytail, loose hair as bob or swept to one side, bald | braids and ponytail are the best; loose hair is coarser and shows single strands |
| Clothes | tee, tank, sweater, hoodie, open jacket; long trousers, slim to wide, with pockets and straps; low or high sneakers | every kind was built; the two kinds of the first examples most often |
| Gear | necklaces, chains, cords, pendants, rings, ear studs, cuffs, any rigid mesh | the performer |

Not in the toolkit: skirts and dresses, coats, shorts, boots and bare feet, hats, glasses, full beards, children, armour, wings, tails. For such a part you have three honest ways. Build it yourself: a rigid part as a `Sculpt` volume, turned into a mesh with `surface` and `reduce`, painted and attached with `C.add(name, mesh, bone)`; the recipes show a cap made that way. Or write a new cut next to `Top` and `Trousers` in `outfit.py`; they are the body volume made larger and cut open. Or model the part in Blender on the exported figure. In every case tell the user which parts came from the toolkit and which you made new, because new parts have not been through the comparisons that the rest has.

## What a finished figure measures

36,000 to 44,000 triangles as an NPC in the three examples (head with hair 12,000 to 17,000, trunk with a top 9,000 to 15,000, each leg with trousers and shoe about 4,500, each arm about 2,500; no mesh over 20,000), two 2048 texture sets (head, body), 17 bones, at most 3 joints per vertex, 5.7 studs tall. For the avatar system the body must fit into 10,742 triangles. `C.shoes(tris=420)` plus `C.skin(tris=5000)` and nothing else gives about 8,500 triangles with every part inside its budget (tested). That body is not yet closed where the shoe meets the leg and at a few coarse cuts, and `check_glb.py --target avatar` says so: close those rims in Blender or run Studio's Avatar Setup on it. This toolkit is made for NPCs and characters of one experience; treat an avatar body as extra work.
