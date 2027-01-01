# Blender for Roblox: what has to be right

Blender is where a Roblox asset is finished, checked and exported. This page lists what Studio needs from a Blender file and how to get there. Settings come from the Roblox Creator Docs (read on 2026-12-31); the Blender side was run in Blender 5.3 without a window.

What was tried out and what was not: import of `.glb`, the check, the repair, the export as `.fbx` and `.glb` and reading both back were run on a rigged 15-part character (identical size, triangles, 17 bones, joints per vertex) and on two set pieces with up to 141 objects and 60,000 triangles (identical size, triangles, object count). The repair was run on a deliberately broken file (armature scaled, turned and moved, 6 joints on vertices). The import into Studio itself was not run. Treat the Studio steps as documented, not as proven, and look at the result in Studio.

**Contents:** [One command](#one-command) · [Scene setup](#scene-setup) · [Before the export](#before-the-export) · [Export as FBX](#export-as-fbx) · [Export as glTF](#export-as-gltf) · [Import into Studio](#import-into-studio) · [After the import](#after-the-import) · [Bodies for the avatar system](#bodies-for-the-avatar-system) · [Doing the modelling in Blender](#doing-the-modelling-in-blender) · [Rights](#rights)

## One command

`scripts/bl_roblox_check.py` does the checking, the safe repairs and the export, and reads the export back to prove it:

```
blender -b --factory-startup -P scripts/bl_roblox_check.py -- model.blend --fix --out model.fbx
```

It accepts `.blend`, `.glb`, `.gltf` and `.fbx`. Every line that starts with `PROBLEM` names something Studio would get wrong and says how to fix it. On a rigged model `--fix` applies transforms, moves the rig so that `Root` sits at the origin, limits every vertex to 4 joints and normalises the weights; on a scene without a rig it leaves the placement alone. It does not rename, scale, re-unwrap or delete anything: those are decisions. Add `--avatar` for a body that goes into the avatar system. The last line is `ROUND TRIP ok` or says what changed.

On Windows Blender usually sits at `C:\Program Files\Blender Foundation\Blender <version>\blender.exe`. Run one Blender at a time on a small machine.

## Scene setup

| Setting | Value | Why |
| --- | --- | --- |
| Scene > Units > Unit System | **None** | 1 Blender unit is then 1 stud, with no hidden metre factor |
| Scene > Units > Rotation | **Degrees** | matches Studio |
| Up | **Z** in Blender | the exporters turn it into Y up |
| Front of a character | faces **-Y** (you see its face in Front view, numpad 1) | Roblox wants characters to face +Z of the file, and the default export turns Blender -Y into +Z |
| Height of a character | about 5 to 6.5 units | Normal bodies 5.75 to 6.5 studs, Slender 5.25 to 6.25, Classic about 4.75 |

When you open a file that came out of Studio (`.obj`, `.fbx`, `.gltf`), import it with Scale 1, Forward Axis Z, Up Axis Y.

When you import a `.glb` with a skeleton, switch the bone shape off (`import_scene.gltf(disable_bone_shape=True)`; in the dialog: Bone Shape > none). Otherwise Blender adds a mesh named `Icosphere` to draw the bones with, and the exporter ships it to Studio as a loose part. This happened in the test.

## Before the export

Studio reads the file literally. These are the things it does not forgive:

- **Transforms applied on rigged models.** Every mesh and the armature have location 0, rotation 0, scale 1 (Object > Apply > All Transforms). A scaled armature arrives with scaled bones and every animation breaks. Apply, then check that the model still has its size: applying a scale of 0.01 leaves a character 0.057 studs tall.
- **Props may keep their placement.** In a scene without a rig, each object's own position and rotation are useful: they become the pivots in Studio, and copies of one mesh stay copies. Only a scale that differs per axis must be applied.
- **Root at the origin.** For rigs, the bone `Root` sits at 0, 0, 0 and no bone carries a rotation or scale of its own. The model stands on the ground plane in the middle of the scene.
- **Modifiers applied or deleted**, except the Armature modifier.
- **At most 20,000 triangles per mesh object.** Split bigger things along natural seams. Count triangles, not faces: a quad is two.
- **One UV map per mesh, inside 0 to 1.** Studio reads one.
- **One material per mesh object.** A MeshPart shows one SurfaceAppearance. If an object needs two materials, split it into two objects or bake both into one texture set.
- **Textures:** colour, normal, roughness, metalness; up to 4096 px, 2048 for the Marketplace, 1024 is enough for a whole character seen in play. Normal maps in OpenGL format (green up), which is what Blender bakes and shows. A map baked for DirectX looks dented: flip its green channel.
- **Weights:** at most 4 joints per vertex, normalised, nothing weighted to `Root`.
- **No helpers.** Empties, bone shapes, cameras, reference pictures and hidden test objects do not belong in the export. A mesh that is not bound to the armature of a character arrives as a loose part.
- **Names carry meaning** in Studio: see the table below for characters.

| Thing | Name |
| --- | --- |
| the 15 body meshes | `Head_Geo`, `UpperTorso_Geo`, `LowerTorso_Geo`, `LeftUpperArm_Geo`, `LeftLowerArm_Geo`, `LeftHand_Geo`, the same for `Right`, `LeftUpperLeg_Geo`, `LeftLowerLeg_Geo`, `LeftFoot_Geo`, the same for `Right` |
| bones | `Root` > `HumanoidRootNode` > `LowerTorso` > `UpperTorso` > `Head`, `LeftUpperArm` > `LeftLowerArm` > `LeftHand` (and Right); `LowerTorso` > `LeftUpperLeg` > `LeftLowerLeg` > `LeftFoot` (and Right) |
| attachment points | `<Name>_Att`, for example `Hat_Att`, `LeftGrip_Att` |
| cages for layered clothing | `<Part>_OuterCage` |

Pose for export: A-pose, T-pose or I-pose.

## Export as FBX

File > Export > FBX. FBX is the only format that carries animations into Studio.

| Section | Setting | Value |
| --- | --- | --- |
| Include | Limit to | Selected Objects, if the scene holds more than the asset |
| Include | Object Types | Armature, Mesh (and Empty when attachments are empties) |
| Include | Custom Properties | on |
| Transform | Scale | 1.0 |
| Transform | Apply Scalings | **FBX Unit Scale** |
| Transform | Forward / Up | **-Z Forward, Y Up** (the default) for anything that has a front |
| Geometry | Smoothing | Face |
| Armature | Add Leaf Bones | **off** |
| Bake Animation | | off for a model without keyframes |
| Path Mode | | Copy, with the small Embed Textures box beside it on |

For a file with animation: Bake Animation on, NLA Strips on, All Actions on, Force Start/End Keying off, Simplify 0.0, and the timeline's Start and End must enclose all keyframes.

Three things to know:

- **FBX carries colour and normal map only.** Roughness and metalness do not survive the trip (seen in the test: they came back as plain values 0.5 and 0). Save those two maps as PNG and set them on the SurfaceAppearance in Studio, or export glTF.
- **Scale.** With Unit System None and Apply Scalings = FBX Unit Scale the size stays 1:1. If a model still arrives 100 times too big or small, the scene used metres: set Transform > Scale to 0.01, or Scene > Units > Unit Scale to 0.01, and export again.
- **Forward axis.** Roblox's general page on Blender shows "Z Forward" for plain meshes. For a character the specification asks that it faces +Z in the file, and that is what "-Z Forward" produces from a figure that faces -Y in Blender. If a model looks the wrong way in Studio, this setting is the cause; turning the model by 180 degrees in Studio is an equally good fix for props.

## Export as glTF

File > Export > glTF 2.0, Format glTF Binary (`.glb`). Keep +Y Up on, apply modifiers, export UVs, normals and tangents, and the materials with their images. glTF needs no scale fix and keeps all four texture maps, so it is the simpler route for anything without animation.

## Import into Studio

Uploading creates assets in the user's account that cannot be taken back. Let the user do this step, or ask before you do it through Studio tools or Open Cloud.

1. File > Import (or Home > Import), pick the file.
2. File General: **Import Only as a Model** when the file holds several objects. Switch **Upload to Roblox** off while you still change the model, so that no copies pile up in the inventory; on for the final version. **Insert Using Scene Position** keeps the placement from Blender.
3. File Transform: World Forward = **Front**, World Up = **Top**. File Geometry: Scale Unit = **Stud**. Leave Merge Meshes off.
4. For a character: Rig Type **R15** (Rthro = Normal, Rthro Narrow = Slender, Default = Classic scale). Where the importer offers a constraint type, choose the joint upgrade: Roblox moves R15 from Motor6D joints to AnimationConstraints.
5. Read the warnings in the inspector before you confirm.

## After the import

| Check | If it is wrong |
| --- | --- |
| the figure looks along -Z, its front in Studio | turn it by 180 degrees around Y, or change the forward axis and export again |
| it is as tall as planned and stands on the ground | scale was not 1:1, see Export as FBX; adjust `HipHeight` of the Humanoid |
| every MeshPart has a SurfaceAppearance with ColorMap, NormalMap, RoughnessMap, MetalnessMap | insert one and assign the PNG files |
| part names are `Head`, `LeftHand` and so on | rename; scripts and animations look for the plain names |
| arms and legs bend without holes | weights change too sharply at the cut: smooth them and export again |

To test a character in motion, name the Model `StarterCharacter`, put it into StarterPlayer and press Play.

## Bodies for the avatar system

An NPC or a character for one experience needs none of this section. A body that players wear or that is sold on the Marketplace does:

| Rule | Value |
| --- | --- |
| triangles | Head 4,000; Torso (upper + lower) 1,750; each arm 1,248; each leg 1,248; 10,742 in all |
| size in studs (width, height, depth) | 1 × 4 × 0.5 up to 8 × 10 × 4; each part must fill at least half of its box seen from front, side and back |
| geometry | 15 separate meshes, each closed with caps, no faces with more than 4 corners, fully opaque |
| attachments (19) | Head: `FaceCenter_Att`, `FaceFront_Att`, `Hat_Att`, `Hair_Att`. UpperTorso: `LeftCollar_Att`, `RightCollar_Att`, `Neck_Att`, `BodyBack_Att`, `BodyFront_Att`. LowerTorso: `Root_Att` (at 0, 0, 0), `WaistFront_Att`, `WaistBack_Att`, `WaistCenter_Att`. Arms: `LeftShoulder_Att`, `RightShoulder_Att`, `LeftGrip_Att`, `RightGrip_Att` (grips at right angles to the forearm). Feet: `LeftFoot_Att`, `RightFoot_Att`. Each sits half inside the surface of its part. |
| cages | 15 meshes `<Part>_OuterCage` from Roblox's cage templates; do not delete their vertices or change their UVs |
| skin tone | leave bare skin transparent in the colour map if players should pick their own tone |
| extra bones | optional, exact names only: `Spine`, `Chest`, `LeftClavicle`, `LeftHandThumb1` to `LeftHandPinky3`, `LeftToeBase` and so on; then add a HumanoidRigDescription in Studio |
| export | as in Export as FBX, with Custom Properties on; meshes parented to the armature |

Hair, clothes and gear are separate accessories here (rigid ones up to 4,000 triangles), not part of the body. The practical route: build the bare body, import it, and let Studio's **Avatar Setup** add cages, attachments and the animatable face; fit accessories with the Accessory Fitting Tool.

## Doing the modelling in Blender

The scripts of this skill build a model from code and hand Blender a finished `.glb`. If you or the user work by hand in Blender instead, the same order of steps gives the same quality. These Blender steps are standard practice; they were not run for this skill.

| Step | In Blender | The rule that matters |
| --- | --- | --- |
| block out | Sculpt mode with Remesh (voxel), or metaballs | get outline and posture right before any detail |
| compare with a reference | both models in one scene, same orthographic camera, reference as wireframe or half transparent | whole model first, then parts; see the measuring skill |
| reduce | Decimate (Collapse) or manual retopology; more triangles on face and hands | stay under the budgets, keep the silhouette |
| unwrap | Mark Seam where clothes have seams, UV > Unwrap, Pack Islands with a margin | one UV map, nothing overlapping |
| bake detail | Cycles > Bake > Normal, Selected to Active, small extrusion | tangent space, OpenGL; keep the normal map out of thin lines such as the mouth |
| paint | Texture Paint, or bake colour from the high model | skin broad and clean; light painted in only faintly |
| clothes | Cloth modifier over the body as Collision, then apply | calm, few folds; apply before export |
| rig | armature with the exact bone names, Parent > With Automatic Weights, then Weights > Limit Total 4 and Normalize All | soft weight change across every joint |
| split | Separate by the 15 parts with caps, name them `<Part>_Geo` | points on a cut carry the same weights on both sides |
| check and export | `bl_roblox_check.py --fix --out` | read every PROBLEM line |

## Rights

Roblox removes content that uses the property of others and suspends accounts that repeat it. Naming the author or having downloaded a file legally does not change that.

- No real people without their permission: no faces, names, tattoos or signature looks of celebrities.
- No characters, logos, brand patterns or shoe designs from games, films or brands, also not "inspired by" with the same outfit and colours.
- Models taken out of other games stay out, even if a website labels them with a free licence: the uploader cannot give away what is not theirs. `check_glb.py` warns about typical names of such files.
- Measuring a reference is fine. Proportions, triangle budgets and working methods are facts; a surface copied vertex by vertex is not yours.

Sources: Roblox Creator Docs, pages "Blender configurations" (art/blender), "Character body specifications" and "Export character bodies" (avatar/character-bodies), "Mesh specifications" and "Texture specifications" (art/modeling), "Importer" (studio/importer), "IP guidelines" (production/publishing).
