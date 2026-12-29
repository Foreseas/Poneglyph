# Import Blender models into Roblox Studio: background

## Notes
Alternative FBX scaling fixes from the docs: set export Transform > Scale to .01, or set Scene Units > Unit Scale to .01 (working at .01 scale can cause unexpected results).

Importer defaults worth knowing: Import Only As Model enabled, Upload to Roblox enabled, Add to Workspace enabled, Anchored disabled, Set Pivot to Scene Origin enabled.

Texture resolution: the texture specifications page says Roblox supports up to 4096x4096 textures in its Resolution section, while its UV mapping section says up to 1024x1024 pixel spaces for texture maps and the PBR budget table lists 1024x1024 as maximum; use 1024x1024 as the maximum for PBR maps. Follow the stricter value. Guidance: 256x256 for 5x5 stud objects, 512x512 for 10x10, 1024x1024 for 20x20.

Reimport updates mesh content and transforms but preserves Roblox-specific properties such as CollisionFidelity.

## Result format
Import record: source file and format, export settings (axes, scaling, embedded textures), triangle count per mesh, import settings (Scale Unit, orientation), texture maps and formats, CollisionFidelity per MeshPart, warnings shown by the Importer, and check results in Studio.

## Failure cases
- Model huge in Studio: FBX scaling not set to FBX Unit Scale.
- Model rotated: Forward/Up axes differ between export and import.
- Faces invisible from outside: flipped normals.
- Player falls through a doorway: Default collision approximates cavities; use PreciseConvexDecomposition.
- Texture blurry or missing: wrong format, missing embedding, or resolution too low.

## Sources
- Roblox Creator Docs, Blender: https://create.roblox.com/docs/art/blender
- Roblox Creator Docs, Importer: https://create.roblox.com/docs/studio/importer
- Roblox Creator Docs, Export settings: https://create.roblox.com/docs/art/modeling/export-requirements
- Roblox Creator Docs, General modeling specifications: https://create.roblox.com/docs/art/modeling/specifications
- Roblox Creator Docs, Texture specifications: https://create.roblox.com/docs/art/modeling/texture-specifications
- Roblox Creator Docs, Collisions (mesh collision fidelity): https://create.roblox.com/docs/workspace/collisions
- Roblox Creator Docs, Artist onboarding (triangle budget, size): https://create.roblox.com/docs/onboarding/artists
- glTF Blender I/O exporter source (export options): https://github.com/KhronosGroup/glTF-Blender-IO/blob/main/addons/io_scene_gltf2/__init__.py
