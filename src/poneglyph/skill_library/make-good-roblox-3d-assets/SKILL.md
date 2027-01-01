---
name: make-good-roblox-3d-assets
description: "Make a 3D asset for Roblox that looks finished instead of cheap, in any tool (Blender, Studio parts, code): brief, references, outline first, big forms before detail, calm surfaces and few colours, triangles where they show, colour with or without textures, pivots and collision, and a check next to a character from the player's distance. Use it before building any prop, building, vehicle, weapon, character or scenery piece, and when an asset looks like a toy, like pieces thrown together, blotchy, flat or noisy (3D Asset, Modell sieht billig aus, wie Spielzeug, zusammengewürfelt, fleckig). Not for game code or animation."
metadata:
  version: "1.0.0"
  status: "partial"
  basis: "lessons from rebuilding a commercial game character until an overlay of both showed under 1 % mean difference, and from the counter-tests and Blender round trips done for model-roblox-characters and model-roblox-set-pieces; one blind test in which a fresh agent built a market stall in Blender 5.3 with this text alone and listed where it had to guess, after which those gaps were filled; Roblox limits as stated in the library skill import-blender-models-into-roblox-studio (Creator Docs, compared 2026-12-29); default camera field of view of 70 degrees and MeshPart.DoubleSided read in the engine reference 2027-01-01"
  not-checked: "nothing was imported into Roblox Studio; whether the importer keeps vertex colours was not found in the docs; the tables of starting numbers in the background file come from one test build and general practice, not from measurements in Studio"
  resources: "references/background.md"
  tags: "3d-assets, roblox, modelling, blender, props, art-direction, pbr, low-poly"
  requires: ""
  example-task: "My Roblox market stall looks like a toy made of random pieces. Tell me what to change and in which order."
---
# Make good Roblox 3D assets

An asset looks finished when it reads correctly at three distances: as an outline from far away, as a few clear forms from play distance, and as material from close up. Almost every "cheap" asset fails at the first or second distance and was polished at the third. The order below is the whole method: decide each distance before you touch the next one.

## When to use / not

- Before you build any 3D asset for Roblox, whatever the tool, and when you review one.
- When an asset "looks like a toy", "like pieces thrown together", blotchy, flat, noisy or wrong in size: go to the table under Pitfalls first.
- For a humanoid figure continue with `model-roblox-characters`, for large scenery with `model-roblox-set-pieces`, for matching a given 3D reference with `measure-3d-model-references`, for export and import with `import-blender-models-into-roblox-studio`.
- Not for game code, animation clips, 2D interface art or terrain.

## Steps

1. **Write the brief in six lines.** What it is and what it is for in the game. From how far and from which side players see it. Its size in studs next to a character (5 to 6 studs tall). What a character does with it: walks past, stands at it, goes under or through it, sits on it, holds it. How many of it stand in one scene. Which parts move. If a line is open, decide it and say so. These lines set every budget later.

2. **Collect two or three references and say what each is for.** One for proportions, one for material, one for the style of the game it must fit into. Look at how they are built, not at their detail: how thick are the edges, how many colours, where is the detail. If a reference is a 3D model, measure it. Take proportions and method from references; never their design, logos or a real person's likeness. If you cannot get pictures, ask the user for some; if that is not possible either, write down what you know of the kind in measurable terms and say in the hand-over that no picture references were used.

3. **Block it out at final size.** Three to ten plain forms, next to a character for scale, nothing else. Take the measures a character needs (counter height, headroom, door width) from the table in the background file. Now judge the outline: fill it black, look from the play distance of your brief and from three sides. Can you name the object? Does it have one large mass, one or two medium ones and a few small ones, or is it a box? Change proportions now, when it costs seconds. Exaggerate: thicker posts, a wider roof, bigger handles. What is true to scale looks thin and timid in a game.

4. **Add forms from big to small, and look twice on the way.** First the forms that change the outline; then look from the play distance. Then the medium forms that break up large surfaces (frames, panels, braces, straps, overlaps); look again. Only then small detail, and only where the eye should go. Keep about two thirds of the surface calm; detail works only next to rest.
   - *What can be seen at all.* With the default camera (70 degrees vertical), one stud covers about `screen height in pixels / (1.4 x distance in studs)` pixels: 39 pixels at 20 studs on a 1080-pixel screen. A form under about 3 pixels does not read; leave it out or make it larger.
   - *Edges.* A sharp edge has no width, shows no highlight and reads as paper or plastic. Bevel the edges that light catches or that lie on the outline, at least 2 pixels wide at play distance, with one width family for the whole asset. Skip the bevel on pieces that are tiny on screen.
   - *Break the ruler.* A slight lean, unequal widths and spacing make built things look made, not generated. Amounts are in the background file.

5. **Let one form flow into the next.** Pieces that only touch or pass through each other are what "thrown together" means. Where two forms meet, give the joint a reason: a collar, a bracket, a brace, a rope, an overlap with a shadow gap. The same goes for style: one asset has one level of roundness, one edge width, one amount of detail per stud. Then look from behind and from below: nothing pokes through, and no gap lets you see through where the thing should be solid.

6. **Spend triangles on what shows.** A curve on the outline needs sides; a flat face needs two triangles, however large; a bevel that shows is well spent. Choose the number of sides by size on screen (table in the background file). Count small repeated things first (fruit, bolts, leaves, planks): they are where budgets go without anyone noticing. Use the lowest count that still reads and delete the halves that sit inside something. Delete faces nobody can see: undersides on the ground, insides, backs against walls. But Roblox draws only the front of a face: a thin surface seen from both sides (cloth, a flag, a leaf, an awning from below) needs real thickness, doubled faces, or `DoubleSided` on the MeshPart, which costs more to draw. Shade flat for a faceted style and smooth only on round forms; a sharp corner must not be smoothed over. Keep every mesh under 20,000 triangles, the Roblox limit; above it Studio reduces the mesh itself.

7. **Paint calm.** Three colour families: one main (about 60 % of the surface), one secondary, one accent (under about 10 %). All browns of the wood are one family; colourful content such as fruit or flowers counts as accent. Check them as greys first: contrast of light and dark carries the read, hue does not. Within a family use broad, clean gradients that follow position (a little darker toward the ground and in deep corners, a little lighter on top and on worn edges). No noise and no automatic dirt in every groove: on small forms it turns into blotches. Do not paint cast shadows or highlights: Roblox lights the scene itself, and painted light fights it. Material comes from roughness more than from colour: wood rough, cloth matte, fruit and metal smoother. Metalness is 0 or 1 per material, never in between.

8. **Choose how the colour is carried.**
   - *Textures.* One material and one UV set per mesh; PBR maps (colour, normal in OpenGL format, roughness, metalness) at 1024 x 1024 or less. Keep the same number of pixels per stud on every part and on the neighbours; a sharp crate beside a blurred wall looks like two games.
   - *No textures* (plain or vertex colours, common for stylised props). A gradient exists only where there are vertices: a post with vertices at top and bottom fades over its whole length, so add a loop where the colour should change. Because a mesh has one material, split the asset into meshes by material when roughness differs. Import one mesh into Studio first and see how its vertex colours arrive before you rely on them.

9. **Make it work in the engine.** One unit is one stud. The origin of the asset's root is its pivot: on the ground under the centre of what stands on the ground (not of the bounding box with its overhangs), at the hinge for a door, at the axle for a wheel. Scale is always applied; a mesh that repeats is one mesh placed several times, and its copies keep their position and rotation. Every part that moves is its own mesh. Plan collision from what the character does: a few simple boxes for the solid parts, free space where a player stands or walks, none for cloth and small decoration; precise collision only where a player must fit through a hole. Normals point outward; meshes are named by what they are.

10. **Judge it where it will live.** Next to a character and its neighbours, in the light of the game, from the play distance first, then close, then moving past. Without the game, set up a stand-in: a grey ground, one sun from above and the side plus soft sky light, a 5 to 6 stud box figure, a camera with 70 degrees vertical field of view at the distance of your brief and a little above the figure's head. Make sure no colour is clipped to white by your own light before you blame the colour. Read the exported file back: size, up axis, number of meshes, shared meshes, colour data. Compare side by side with your references at the same size. Fix in the order of the steps: outline, forms, joints, colour, detail. A wrong proportion cannot be repaired by texture.

11. **Hand over** the file, a picture from the play distance with a character for scale, triangles per mesh with the total counted both ways (each mesh once, and every placed copy), how the colour is carried, pivot and the collision plan, and what you did not test (usually the import into Studio). Uploading to Roblox creates permanent assets; let the user do it or ask first.

## Pitfalls

What you see, why, and what to change:

| It looks | Usual cause | Change |
| --- | --- | --- |
| like a toy, plastic | sharp edges, one roughness everywhere, saturated flat colours, everything symmetric | bevel the edges that catch light, vary roughness per part, lower saturation, add a broad gradient, break the symmetry |
| like pieces thrown together | forms only touch or intersect; parts differ in roundness, detail level or texture sharpness | design the outline as one shape first; give joints a reason; one bevel family; even texture density |
| blotchy, dirty | noise, automatic groove darkening on small forms, many small colour patches | broad clean gradients; dirt only where it would gather; fewer, larger colour areas |
| flat, boring | no contrast of light and dark, no medium forms, everything parallel and evenly spaced | check in grey; add frames, braces, overlaps, depth steps; tilt and vary spacing |
| noisy, restless | detail everywhere | clear two thirds of the surface; collect detail in two or three places |
| thin, timid | true-to-scale thickness | thicken everything thin by a third or more and look again from far |
| too small or too large | never stood next to a character | scale against a 5 to 6 stud figure, doors, counters and handles first |
| faceted on the outline, heavy inside | sides spent on flat faces and small repeated things, saved on curves | move triangles to the outline |
| see-through from below or behind | one-sided thin surface, gaps between boards | thickness or doubled faces; close or overlap the gaps |
| dark patches, odd shading | flipped normals, long thin triangles, smooth shading across a sharp corner | fix normals; split sharp corners or bevel them; avoid needle triangles |
| different in Studio than in Blender | painted light, metalness between 0 and 1, wrong normal map format, lost maps in FBX | neutral colour map; metal 0 or 1; OpenGL normals; export glTF when there is no animation |

More mistakes:

- **Detail before the whole.** The most expensive one. Hours go into a surface whose proportions are wrong.
- **Judging from the modelling view.** Close, lit from the front, alone on a grey ground: nobody will ever see it like that.
- **One asset, one style.** An asset is good in its set. Hold it next to the others before calling it done.
- **Copying the example.** When you learn from an example asset, take its method. A new asset that looks like the example in other colours is a failed job.

Starting numbers (character measures, thickness, sides, triangles), checklists per kind of asset, how this skill was tested and sources: [references/background.md](references/background.md).
