---
name: measure-3d-model-references
description: "Measure a 3D reference model and compare your own model against it by overlay: same frame, same camera, half-transparent blend, outlines, level lines, a signed difference map, depth tables and tone tables, so that every difference has a place and a size. Use this whenever someone gives you a .glb, .gltf or .fbx as a reference, says 'make it look like this', 'it does not match', 'the face is wrong', 'compare with the original', 'why does mine look off', asks for proportions, triangle budgets or colours of a model, or mentions overlay or overlapping - also before you start building anything from a reference."
compatibility: Python 3.9 or newer with numpy and Pillow. Blender 4.2 or newer (tested with 5.3) for renders with light and for painted colour without light; the measuring itself works without Blender.
metadata:
  version: "2.0.1"
  status: "partial"
  basis: "tools written for this skill and used for many rounds on a character and its reference; one closed test in which a known difference between two heads was found and corrected (mean difference 0.21 % to 0.08 % of the head height)"
  not-checked: "used on humanoid characters only; the tolerances come from one reference model"
  tags: "reference, measuring, overlay, comparison, modelling, blender, roblox, glb, proportions"
  requires: "python, shell, image-viewing"
  example-task: "Here is reference.glb and my character.glb - find out why my figure looks wrong next to the reference and tell me what to change by how much."
  resources: "references/overlay-method.md, scripts/meshkit.py, scripts/inspect_model.py, scripts/overlay.py, scripts/outline_table.py, scripts/depth_lines.py, scripts/bl_render.py, scripts/compare_renders.py, scripts/strip_glb.py, scripts/preview_glb.py, assets/overlay.jpg"
---

# Measure 3D model references

Looking at two models side by side tells you THAT they differ. Laying them over each other tells you WHERE and BY HOW MUCH. This skill turns "it does not look right" into a short list of numbers: this place, this far, in this direction. You then change one thing by the measured amount and measure again.

Open `assets/overlay.jpg` to see what an overlay sheet looks like: blend with outlines, level lines, difference map.

## When to use / not

- Use it before building from a reference: measure proportions, budgets and colours before anything else (`inspect_model.py`).
- Use it while building: overlay the whole model, then the parts, until the numbers are small.
- Use it when a user says a model looks wrong and you cannot name the cause.
- Use it for any pair of models: a new version against an old one, an export against its source.
- Not for building the model (`model-roblox-characters`, `model-roblox-set-pieces`), and not for copying one. Measuring proportions, budgets and tones is fine. Snapping your vertices onto a third-party surface, or reusing its mesh or textures, makes a copy of someone else's work: do not do it, and do not build a tool for it.

## Files

| File | Use |
| --- | --- |
| `scripts/inspect_model.py` | one report about a reference: sizes, pieces, triangle budgets, colours, rights hints, picture sheets |
| `scripts/overlay.py` | the overlay sheet of two models and a list of the largest differences |
| `scripts/outline_table.py` | outline of both, height by height: widths, front, back |
| `scripts/depth_lines.py` | depth along lines and cross-sections, own minus reference |
| `scripts/bl_render.py` | Blender render with a fixed camera; `--albedo`, `--nometal`, `--clay` |
| `scripts/compare_renders.py` | two renders: blend, outlines, tone and grain table |
| `scripts/strip_glb.py` | copy of a GLB without rig and animation, so every tool sees the stored mesh |
| `scripts/preview_glb.py` | contact sheets without Blender |
| `references/overlay-method.md` | the method in full: frames, order of work, how to read each picture, traps, tolerances |

## Steps

1. **Set the reference apart and read it as data.** Put a downloaded file into its own empty folder and run the scripts from another folder with the path as an argument (`python -I -B` for anything that reads it). Run `python -B inspect_model.py ref.glb -o report` and read `report/report.md`: height, parts, triangles per part, colours, and what the file says about its origin. Names such as `M_MED_...` or `SK_...` point to assets taken out of a commercial game, whatever licence a website shows.

2. **Make both models comparable.** If the reference has a rig or node scales, start with a plain copy: `python -B strip_glb.py ref.glb ref_static.glb`. Then choose two landmarks that exist in both models and mean the same thing, for example soles and chin, and express them as shares of each FILE's height (lowest point to highest point). That pair is the span: `--own-span 0:0.864 --ref-span 0:0.868`. Do not use the total height: hair, hats and soles differ, and a wrong span makes everything look a little too low or too high. Pick `--level`, a calm place where both fronts are set equal (forehead for a head, chest or just above the chin for a figure).

3. **Begin with an overlay of the whole model.** `python -B overlay.py own.glb ref_static.glb whole.png --own-span ... --ref-span ... --level 1.10 --views 0,90,180,45 --rows mix,diff --window=-0.5:0.5,-0.03:1.2`. Read the mean difference per view that it reports and the list of largest differences (x, y, z, amount, radius). Then `python -B outline_table.py own.glb ref_static.glb ...` gives widths, front and back per height. Posture errors here are usually ten times larger than detail errors in a face, and they move everything attached.

4. **Fix the largest difference, one at a time, by the measured amount.** Rebuild, overlay again, and check that the number went down and nothing else went up. Do not fix several things by eye in one go: you lose track of what helped.

5. **Go down to the parts** when the whole is within about 1 %: head, then nose, mouth, eyes, with a span from chin to crown and a tighter window. Use `depth_lines.py --v` for profiles (nose, lips, chin), `--h` for edges (the wing of a nose shows as a steep step: compare where it lies), `--cut` for cross-sections of necks, arms and legs. A silhouette can match while the cross-section does not.

6. **Form, then paint, then light.** Compare form in clay (overlay, `bl_render.py --clay`). Then compare the paint without light: render both with `bl_render.py --albedo --nometal` and run `compare_renders.py own_0.png ref_0.png sheet.png --at name=x,y ...`. It reports colour, brightness ratio and grain for each place. Match tone and grain. Only then look at lit renders.

7. **Report in numbers** and say when to stop: mean difference per view, the remaining largest differences with their places, tone ratios. See the tolerances in `references/overlay-method.md`. State what is different on purpose (design changes) so nobody chases it.

## Pitfalls

- **Detail before the whole.** Overlaying only the face while the shoulders sit 2 % too low wastes days.
- **Wrong span.** Spans must be shares of the height of the file, measured in each file separately.
- **A stale frame.** After you change proportions, the chin sits elsewhere. Read landmarks from the file every time; a remembered number moves the picture and gives nonsense tone tables.
- **Reference rendered in its animation pose or with node scales.** Compare stored meshes (`strip_glb.py`; `bl_render.py` does this by default).
- **The metal trap.** A file converted from another engine may carry "specular 0.5" in the metal channel. Blender then renders its skin half metallic and darker than it is painted. Use `--nometal`, and match the albedo, or you will darken your own paint for nothing.
- **Comparing lit pictures to judge paint**, or painted pictures to judge form.
- **Squashing pictures** of non-square windows into squares when you compose a sheet: a face looks wider than it is.
- **Old pictures.** Delete earlier renders before rendering; do not run two picture scripts with the same output names at once.
- **Chasing differences that are design decisions.** Hair, tattoos, logos, shoes of a reference are not yours to match.
