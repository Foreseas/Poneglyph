# Set piece recipes

How the two examples are built, as patterns you can reuse. Units: 1 unit is 1 stud, +Y up, the front is +Z.

**Contents:** [Scale](#scale) · [Big forms](#big-forms) · [Pieces that fit together](#pieces-that-fit-together) · [Repeated props](#repeated-props) · [Tracks and cables](#tracks-and-cables) · [Inflatables](#inflatables) · [Paint](#paint) · [Textures and triangles](#textures-and-triangles) · [Collision](#collision) · [Measured budgets](#measured-budgets)

## Scale

| Thing | Studs |
| --- | --- |
| player | 5.7 tall, 4 wide with arms out |
| door, walk-through opening | at least 8 high, 6 wide |
| step a player climbs without jumping | up to 1 |
| railing, stage edge | 3 to 4 |
| tent, booth | 5 to 8 wide; a big top 15 to 25 high |
| tower, ferris wheel | 13 to 30 |
| landmark seen across a map | 60 to 200 |

Build a shape in its own handy unit (planet radius = 1, head height = 1) and scale once at the end with `mesh.scale(k)` or `Model.resize(k)`, before painting. Scaling a painted mesh shifts its texture space.

## Big forms

Sculpt them as volumes, not as polygons:

```python
s = Sculpt(k=0.05)                                  # k = how softly pieces melt into each other, in studs
s.ball((0, 0, 0), 1.0)                              # centre, radius or (side, up, front) radii
s.box((0, 0.4, 0), (0.5, 0.1, 0.5), r=0.02)         # centre, half sizes, r rounds the edges
s.limb((0, 0, 0), (0, 2, 0), 0.3, 0.2)              # round cone from a to b
s.chain(points, radii)                              # one tube along several points
s.plane((0, 0.6, 0), (0, 1, 0), k=0.02)             # cuts away everything on the side the normal points to
s.push((0.2, 0.9, 0.3), (0.2, 0.1, 0.2), -0.05)     # a wide soft dent; must come after the forms it changes
m = surface(s, lo, hi, cell)                        # dense surface of the volume between two corners
m = refine(m, s, cell / 3)                          # sharper detail where the form bends
low = reduce(m, 6000, weight)                       # the game mesh, more triangles where weight(P) is high
```

- Rock: layers of noise at three sizes on a ball, then chisel the surface into flat facets (`chisel` in the planet example). Smooth noise alone looks like dough.
- Hard machines: boxes and cylinders with small bevels (`k` about 1 % of the size), panels pressed in with `relief`, never knife-sharp edges: a bevel catches the light and makes it read as metal.
- Turned things (domes, towers, wheels, dishes): `lathe(profile)`. Rails, cables, rings: `tube(path, r)`.

## Pieces that fit together

A broken planet, a cracked floor, a segmented ring: build the whole form once, then cut it with borders that both neighbours share.

1. Choose centres of the pieces on the surface and give every point to the nearest centre, with a little warp so the borders are not straight.
2. Each piece is the whole volume cut by its border field; because both neighbours use the same field, their edges match exactly.
3. Move and tilt each piece a little outward from the middle (`pose`, `moved`): gaps open, and the inside shows.
4. Paint the cut faces differently from the top (layers of rock, glowing core).

Keep every piece under 20,000 triangles; 12 to 20 pieces of 1,500 to 4,000 triangles are typical.

## Repeated props

```python
M.add('Lamp', lamp(), material='props', placed=False)      # build once, do not place
M.copy_of('Lamp_01', 'Lamp', origin=p, up=n, forward=f, scale=1.0)   # place many
```

- `origin` comes from casting a ray onto the ground mesh (`cast` in the planet example), `up` is the ground normal there, so things stand on slopes.
- Vary by `scale` 0.85 to 1.2 and by turning around `up`; three variants of a tree look like a forest.
- All props of a scene share one material and one small atlas (`material='props'`), painted with flat colours and a little light from above.
- Group props into a village first (a list of items with places), then place villages. That is how a scene gets clusters instead of even scatter.

## Tracks and cables

A coaster track, a cable car line, a string of lights: define a few points, lay a smooth curve through them, cast it onto the ground with a height offset, then sweep rails with `tube` and add ties at even distances. Cars are props placed along the curve with `forward` = its direction.

## Inflatables

Air-filled forms come from the cloth solver, the same one that makes clothes fall:

1. Build the form as a volume and take its surface.
2. Mark seams as lines on the surface where panels are stitched (`seams`), and stiff places (`firm`).
3. Let the cloth blow up from inside (`Cloth.run(blow=...)`) while the seams hold it: panels bulge, seams pull in, small creases appear at corners.
4. Paint panels in flat colours, seams as a darker stitched line, a soft highlight along each bulge. Roughness about 0.45: vinyl is smoother than cloth.
5. Ropes and tie-downs are `tube`s from anchor points to the ground.

A walk-through gate needs its opening at least 8 studs high and wide enough for two players, and collision boxes only left and right of it.

## Paint

- Paint is a function of the place: `c.P` (position), `c.N` (normal), with `c.fill(color, rough=...)`, `c.over(mask, color, ...)`, `noise(...)`, `ramp(...)`.
- Read the form: darker in grooves (`cavity`), lighter on upward faces, wear on convex edges. This is right for rock, metal and cloth; it is wrong for faces.
- Two or three base colours per piece. Many colours at small scale turn into noise from far away.
- Glow: `c.over(mask, glow=color)`. Roblox multiplies emission with the colour map, so paint the glow colour into the colour map too (meshkit does). Use it for lamps, screens, signs, a core.
- Metal: metalness 1, roughness 0.3 to 0.5, a darker tone in the grooves. Painted steel: metalness 0, roughness 0.5.

## Textures and triangles

- One texture set per material name; pieces that share a material share an atlas. Typical: `rock` 2048, `cube` 1024, `props` 1024.
- `M.bake(sizes=dict(rock=2048, props=1024), ao=0.55, ground=0)` bakes colour, roughness, metalness, normal and contact shading; `ground` adds the shade of a floor at that height.
- The report after baking shows `uv_fill` (how much of the atlas is used; under 0.6 means wasted space) and texels per stud. Players stand next to props (aim for 60 to 150 texels per stud) and far from a planet's rim (10 to 30 is enough).
- Reduce with a weight: more triangles on silhouettes and where players walk.

## Collision

```python
M.collider(size=(12, 1, 8), centre=(0, 3.5, 0), turn=0.0)   # an invisible box named Collider_n
```

Use a few boxes for floors, walls and big rocks. `check_glb.py` reports them and `_finish.luau` makes them invisible and solid, and switches collision of the visible meshes off when boxes exist. Things nobody touches get no collision at all.

## Measured budgets

Two event set pieces by a professional artist, measured with the measuring skill:

| Piece | Triangles | Notes |
| --- | --- | --- |
| broken planet with village and rides, about 200 studs | about 42,000 in all | crust in plates, small props repeated, no piece over 20,000 |
| mechanical figure, about 40 studs | about 35,500 | hard forms with bevels, few textures |
| inflatable entrance, about 30 studs | about 5,800 | soft forms need few triangles; the normal map carries the creases |

The two examples of this skill: the planet has about 60,800 triangles in 3 texture sets (rock, cube, props) and is about 210 studs wide; the gate has about 21,500 triangles in 2 texture sets and is 44 studs wide. No single mesh is over 20,000.

Stay in this order of size: a landmark of 40,000 to 60,000 triangles with three texture sets runs on phones.
