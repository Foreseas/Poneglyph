---
name: import-blender-models-into-roblox-studio
description: "use this when bringing a Blender model into Roblox Studio (Blender Import, 3D Modell importieren, Modell zu groß oder zu klein, falsche Skalierung, Texturen fehlen) with the 3D Importer (.fbx, .gltf, .obj), correct scale and axes, the 20,000 triangle limit, normals and double-sided faces, CollisionFidelity and PBR textures via SurfaceAppearance."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Blender page (units None, export Forward Z / Up Y, FBX Unit Scale, glTF needs no extra scaling), export requirements page (Path Mode Copy, Embed Textures, disable Add Leaf Bones), Importer page (formats, Scale Unit, Make Double Sided, anchored default), modeling specifications (20,000 triangles, watertight, no n-gons), artists onboarding page (auto-decimation, 2,048 studs), texture specifications (formats, normal map format, resolution statements) and collisions page (CollisionFidelity options) were opened and the numbers and statements above compared with them 2026-12-29: FBX export steps, the glTF exporter's +Y Up option, image formats and texture size limits compared with the cited sources."
  not-checked: "no model imported; nothing run in Blender or Roblox Studio; avatar items have separate specifications"
  resources: "references/background.md"
  tags: "roblox, 3d-import, meshpart, pbr, collisionfidelity, studio"
  example-task: "Export a Blender crate with PBR textures and import it into Roblox Studio at the right size, with working collisions."
---
# Import Blender models into Roblox Studio

## When to use / not
- Exporting props, environment pieces or rigs from Blender and importing them with Studio's Importer.
- Not for avatar bodies and accessories, which have their own specifications and export settings.

## Steps
1. Prepare in Blender: set Scene Properties > Units > Unit System to None so units match studs. Apply transforms; for rigs, bones must have scale 1,1,1 and rotation 0,0,0, and the root at 0,0,0.
2. Check geometry: individual meshes cannot exceed 20,000 triangles (about 65,535 vertices); Studio automatically decimates meshes over the limit, so reduce yourself to control the result. Geometry should be watertight, quads where possible, and have volume. Each MeshPart dimension can be at most 2,048 studs; larger imports are scaled down.
3. Export. The Roblox Blender guide lists the axis steps once for all formats, but these settings belong to FBX:
   - **FBX** (File > Export > FBX): enable Limit to Selected Objects; under Transform set Apply Scalings to FBX Unit Scale (recommended), Forward to Z Forward and Up to Y Up; set Path Mode to Copy and enable Embed Textures; disable Add Leaf Bones under Armature.
   - **glTF 2.0** (File > Export > glTF 2.0): enable Selected Objects to limit the export and keep **+Y Up** enabled (the default). This exporter has no Forward selector like FBX, and glTF does not need the extra FBX scaling settings.
4. Import: Studio File > Import, choose the file. In File Geometry set Scale Unit to Stud; in File Transform keep World Forward Front and World Up Top. Check warnings in the hierarchy and settings panels before clicking Import.
5. Normals: faces that disappear from one side have flipped or one-sided normals; fix normals in Blender, or enable Make Double Sided on the object (renders both sides, more performance intensive).
6. Textures: texture files uploaded separately must be .png, .jpg, .tga or .bmp according to the texture specifications. The general Importer page also lists .gif, so stick to the four shared formats. The same specifications name 4096x4096 under Resolution but 1024x1024 under UV mapping and as the maximum in the PBR Texture Budget table; plan PBR maps at 1024x1024 or less. PBR uses a `SurfaceAppearance` with color, normal, roughness and metalness maps; normal maps must be OpenGL format, tangent space. A mesh can have only one material; use a single UV set with UVs in 0:1 space.
7. Collisions: set `CollisionFidelity` on the MeshPart: Box (bounding box, cheapest), Hull (convex hull), Default (approximate, supports concavity), PreciseConvexDecomposition (most precise, most expensive). Use Box for small anchored decoration; build custom collision from simple parts for very complex large meshes.

## Pitfalls
- FBX exported with default Blender settings, importing far too large.
- Wrong axis settings, so the model lies on its side or faces backwards.
- Textures missing because they were not embedded in the FBX.
- Meshes over 20,000 triangles silently decimated.
- DirectX normal maps, which Roblox does not support (OpenGL tangent space only).
- Precise collision on many decorative meshes, costing physics memory.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
