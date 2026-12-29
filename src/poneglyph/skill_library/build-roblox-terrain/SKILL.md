---
name: build-roblox-terrain
description: "use this when shaping terrain in Roblox Studio with the Terrain Editor: generating terrain from biomes and a seed, importing a heightmap, filling or replacing materials, setting sea level, and using Draw, Sculpt, Smooth, Paint, Flatten, Select or Transform on terrain regions (Terrain Editor, Terrain bearbeiten, Landschaft erstellen, Heightmap, Biome, Wasser, Flatten)."
metadata:
  version: "1.0.0"
  status: "unverified"
  basis: "Roblox creator docs: studio/terrain-editor (live page opened 2026-12-28)."
  not-checked: "tools were not tried in Roblox Studio; this skill covers the editor, not scripted terrain generation"
  resources: "references/background.md"
  tags: "roblox, terrain, terrain-editor, heightmap, studio, environment"
  example-task: "Generate a large terrain map with hills and caves, add a lake at a fixed water level, and flatten an area for a spawn."
---
# Build Roblox terrain with the Terrain Editor

## When to use / not
- Use when creating or editing environmental terrain in Studio.
- Not for generating terrain from scripts at runtime.
- Never use Clear unless all terrain in the place should be removed; it clears all terrain in the entire place.

## Steps
1. **Open the editor:** from Studio's Home tab or Window > 3D.
2. **Create a base:** the Create tab has Import, Generate and Clear. Generate fills a selected region procedurally; choose biomes, blending, caves, biome size and a seed. Changing the seed generates new terrain with the same settings. Import applies a heightmap and optional colormap to a region; a colormap overrides the default material.
3. **Select regions:** the Select tool selects rectangular regions by dragging or by X/Y/Z size and position. Snap to Voxels snaps the bounds to voxels. Copy, paste, cut, duplicate and delete work on the selected region.
4. **Move regions:** Transform changes position, size and rotation. Merge Empty lets air voxels overwrite existing terrain at the destination. With Live Edit off, apply the change with Enter or Apply.
5. **Fill and water:** Fill fills a region with a material or replaces one material with another. Sea Level creates a consistent water level or removes water in a region.
6. **Sculpt details:** Draw adds or subtracts terrain; hold Ctrl or Cmd to subtract, and Shift to smooth temporarily. Sculpt works like Draw but has a strength from 0.1 to 1. Smooth softens abrupt edges. Brush size ranges from 1 to 64, and brush shapes are sphere, box or cylinder.
7. **Paint and flatten:** Paint paints a material or replaces one material with another. Flatten levels terrain to a plane: Erode to Flat lowers terrain above the plane, Grow to Flat fills below it, and Flatten All does both.

## Pitfalls
- Using Clear to remove only part of the terrain.
- Rotating a transformed region while rotation snapping is still enabled, when free rotation is wanted.
- Expecting the default material to stay when an imported colormap sets materials.

Background and sources: [references/background.md](references/background.md).
