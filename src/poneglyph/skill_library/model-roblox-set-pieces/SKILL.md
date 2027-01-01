---
name: model-roblox-set-pieces
description: "Build large, textured set pieces and props for Roblox - stages, gates, inflatables, planets and floating islands, rides, tents, towers, signs, vehicles as scenery - as .glb files with baked textures, shared meshes for repeated props and invisible collision boxes, then check and export them through Blender the way Roblox Studio needs it. Use this whenever someone wants an environment piece, landmark, concert stage, festival or event scenery, a big prop or a whole scene dressing for Roblox, or asks how to get such a model from Blender into Studio without it breaking - even if they only say 'build me a stage'."
compatibility: Python 3.9 or newer with numpy and Pillow builds the model. Blender 4.2 or newer (tested with 5.3) is used for the final check, renders and export; without Blender the model still builds and is checked by the Python tools.
metadata:
  version: "2.0.1"
  status: "partial"
  basis: "a toolkit written for this skill; two example set pieces (60,800 and 21,500 triangles) built from fresh copies, checked and taken through Blender 5.3 with a GLB round trip; Roblox limits from the Creator Docs, read 2026-12-31"
  not-checked: "no import into Roblox Studio; the finish script for Studio was not run; no vehicle or building was built, only the two examples"
  tags: "roblox, blender, 3d-modelling, props, environment, set-piece, stage, textures, glb, fbx"
  requires: "python, shell, file-editing, image-viewing"
  example-task: "Build a floating festival island with a main stage, two tents, lamp posts and a walk-through entrance arch for my Roblox concert experience."
  resources: "references/set-piece-recipes.md, references/blender-for-roblox.md, scripts/meshkit.py, scripts/sculpt.py, scripts/cloth.py, scripts/garment.py, scripts/anatomy.py, scripts/hair.py, scripts/looks.py, scripts/example_broken_planet.py, scripts/example_inflatable_gate.py, scripts/preview_glb.py, scripts/check_glb.py, scripts/bl_render.py, scripts/bl_roblox_check.py, assets/examples.jpg"
---

# Model Roblox set pieces

You write one Python file that builds a landmark: big readable forms sculpted as volumes, small props placed on them many times, everything painted in 3D and baked into a few texture sets, with invisible boxes for collision. Blender then checks the file and exports it the way Roblox Studio wants it.

Open `assets/examples.jpg` first: a broken planet with a village and rides on its crust, and an inflatable walk-through gate, each beside a grey 5.7-stud figure for scale.

## When to use / not

- Use it for stages, gates, arches, inflatables, planets, islands, rides, towers, tents, booths, signs and other scenery.
- Use it for one hero prop as well as for a scene made of many repeated props.
- Use it when the user builds in Blender and asks what has to be right for Roblox: `references/blender-for-roblox.md`.
- If there is a 3D reference, measure it first with the skill `measure-3d-model-references`.
- Not for characters and clothing (`model-roblox-characters`), terrain made of Roblox Terrain voxels, animation or game scripts.
- Do not rebuild a real stage design, a logo, a brand or a recognisable landmark from a game or event. Take the idea and the scale; design the look yourself.

## Files

| File | Read or run it when |
| --- | --- |
| `scripts/example_broken_planet.py` | a big rock form in fitting pieces, a mechanical core, dozens of small props placed on a surface, a track that follows the ground |
| `scripts/example_inflatable_gate.py` | soft, stitched, air-filled forms made with the cloth solver |
| `references/set-piece-recipes.md` | you write your own: forms, scale, triangles, textures, repeated props, collision, glow |
| `references/blender-for-roblox.md` | before any export, import or question about Blender and Studio |
| `scripts/preview_glb.py`, `scripts/check_glb.py` | look at the result and check the file, no Blender needed |
| `scripts/bl_render.py`, `scripts/bl_roblox_check.py` | look at it in Blender, check, repair and export for Studio |
| the other scripts | the toolkit; `meshkit.py` starts with an overview of every shape and paint call |

## Steps

1. **Fix the brief and the scale.** One paragraph: what it is, what a player sees first from far away, which three colours, where players walk. Write down the size in studs next to a 5.7-stud player: a door is 8 high, a stage edge 4, a tent 15 to 25, a landmark 60 to 200.

2. **Copy `scripts/` to a working folder and run an example unchanged.** `python -B example_broken_planet.py` builds in a few minutes; slow stages are cached on disk. `geo` skips textures, `full` bakes large maps and writes them as PNG, `new` forgets the cache.

3. **Block out the big forms first** and look: `python -B yourfile.py geo`, then `python -B preview_glb.py name.glb -o sheet.png --views 0,40,90,180 --avatar 5.7 --mode clay`. Judge the outline against the grey figure before anything else. A set piece reads by its silhouette; texture does not rescue a weak one.

4. **Split by the 20,000-triangle limit along natural seams.** Plates of a planet, wings of a stage, segments of a ring. Give neighbouring pieces a shared border so that no gap shows. One mesh object = one MeshPart = one texture set.

5. **Add small props as shared meshes.** Build each prop once (`M.add(name, mesh, placed=False)`) and place it many times (`M.copy_of(...)`). Studio then draws all copies from one asset. Put them ON the ground by casting onto the surface, not by guessed coordinates.

6. **Paint in 3D, calm and readable.** Two or three base colours per piece, darker in the grooves, lighter on the edges that catch light, a little wear. Use glow only for lamps, screens and signs. Bake.

7. **Add collision.** Players should walk on simple invisible boxes (`M.collider(size, centre)`), not on 15,000-triangle meshes. Walk-through things (a gate) need boxes left and right and none in the opening.

8. **Check the file.** `python -B check_glb.py name.glb --target prop` must end with `RESULT ready for import`.

9. **Take it through Blender.** `blender -b --factory-startup -P bl_roblox_check.py -- name.glb --out name_checked.glb` checks what Studio is strict about (transforms, one material and one UV map per mesh, 20,000 triangles per mesh, texture sizes) and reads the export back; it must end with `ROUND TRIP ok`. Prefer `.glb` for set pieces: it keeps roughness and metalness, FBX does not. Render once with `bl_render.py` as the independent second look.

10. **Hand over** the `.glb`, the PNG maps, the `_finish.luau` script, a preview sheet with the scale figure, triangle counts per mesh, and the import settings from `references/blender-for-roblox.md`. After the import the user selects the model and runs the `_finish.luau` script once in the command bar: it anchors everything, turns `Collider_` boxes into invisible walls and lets repeated props share one mesh. Say plainly what you could not test (usually the import into Studio itself). Uploading to Roblox creates permanent assets: let the user do it or ask first.

## Pitfalls

- **No scale figure.** Without it a stage ends up 3 studs or 300 studs wide. Always render with `--avatar 5.7`.
- **One giant mesh.** Over 20,000 triangles Studio refuses it. Split early; splitting a painted, baked model later costs the textures.
- **A unique mesh for every lamp.** Fifty copies of one mesh cost almost nothing, fifty unique meshes cost fifty uploads and draw calls.
- **Props floating above or sunk into the ground** because they were placed by coordinates. Cast them onto the surface.
- **Collision on the render meshes.** It is slow and players get stuck on small forms. Use boxes.
- **Texture space spent evenly.** Give the pieces players touch more texels than the far side of a planet.
- **Overlapping UV charts** bake one place over another. `unwrap` splits folded charts; check the UV cover in the report.
- **Glow everywhere.** Emission is multiplied with the colour map in Roblox, so a dark spot stays dark, and a model that glows everywhere reads flat.
- **Inflatables modelled as hard shapes.** Air-filled things have stitched panels, soft creases at the seams and bulges between them: let the cloth solver make them.
- **FBX for a static piece.** It drops roughness and metalness and needs a scale setting. Use glTF.
