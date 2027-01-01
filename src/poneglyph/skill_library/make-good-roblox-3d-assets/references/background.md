# Make good Roblox 3D assets: background

## Why the order matters

The rules in the skill come from one long comparison: a game character was rebuilt and laid over a commercial one, view by view, until the mean difference of the outlines was 0.7 % of the body height. What that work showed, in numbers:

- A shoulder line 2 % of the body height too low made the whole figure look wrong, and no amount of face work hid it. Half a percent of the head height at the wing of the nose was visible. Proportion errors are small in numbers and large to the eye.
- Every round that started with a detail (eyes, brows) had to be done again after the whole figure was compared. Every round that started with the whole figure moved the result.
- Automatic darkening of grooves produced blotches beside the nose and on the lip. Broad gradients removed them.
- A figure built from few separate primitives was judged "like game pieces thrown together". The same figure as one volume whose forms flow into each other was not.
- A model without a metalness map was read by the renderer as half metal and looked grey and wet. Metalness must be stated, 0 or 1.
- A skill that had one example produced that example again. See "Copying the example" in the skill.

## Numbers

Roblox limits, from the Creator Docs as compared for the library skill `import-blender-models-into-roblox-studio`:

| What | Limit or rule |
| --- | --- |
| triangles per mesh | 20,000; above it Studio reduces the mesh itself |
| size of one MeshPart | 2,048 studs per dimension |
| materials and UV sets per mesh | one each |
| PBR maps | colour, normal (OpenGL, tangent space), roughness, metalness through a `SurfaceAppearance` |
| texture size | plan 1024 x 1024 or less per map; the docs name 256 for an object of 5 x 5 studs, 512 for 10 x 10, 1024 for 20 x 20 |
| collision | `CollisionFidelity`: Box, Hull, Default, PreciseConvexDecomposition, from cheap to expensive |

Measured on assets built for the skills `model-roblox-characters` and `model-roblox-set-pieces`:

| Asset | Triangles | Meshes | Texture sets |
| --- | --- | --- | --- |
| character seen up close (clothes, hair, jewellery) | 36,000 to 44,000 | 15 to 17, none over 20,000 | 2 |
| gate, 44 studs wide | 21,500 | 9 | 2 |
| broken planet with props, 210 studs | 60,800 | 141, many of them copies of one mesh | 3 |

Starting points for props, from general practice and not measured in Studio. The number is for the whole asset with every placed copy counted, because that is what gets drawn; a mesh that is shared costs memory only once, so state both counts. Take the lower end when more than about twenty stand in view at once:

| Asset | Triangles drawn |
| --- | --- |
| small prop that fills a scene (crate, bottle, sign) | 100 to 800 |
| medium prop (stall, bench, barrel group, weapon in the hand) | 800 to 4,000 |
| hero piece seen close (vehicle, statue, boss weapon) | 4,000 to 15,000, split into meshes under 20,000 |

## Starting numbers

None of these was measured in Studio. Where a source is named, it is the only one.

**Size on screen.** The default camera has a vertical field of view of 70 degrees (engine reference, `Camera.FieldOfView`). The visible height at a distance is `2 x distance x tan(35 degrees) = 1.4 x distance`. On a screen 1080 pixels high:

| Distance in studs | Pixels per stud | A 0.1 stud bevel is |
| --- | --- | --- |
| 10 | 77 | 8 pixels |
| 20 | 39 | 4 pixels |
| 40 | 19 | 2 pixels |
| 80 | 10 | 1 pixel: leave it out |

**Measures a character needs** (character 5 to 6 studs tall, about 4 wide across the arms for the blocky body; starting points from proportion and from the blind-test stall, whose 5.7 stud figure stood well at a 3.1 to 3.3 stud counter and cleared a 6.0 to 6.5 stud edge):

| What | Studs |
| --- | --- |
| counter, table top, rail | 3 to 3.5 |
| seat | 1.5 to 2 |
| headroom under a roof edge, arch, awning | 6.5 or more; more where players jump |
| door | 4.5 to 6 wide, 7 to 8 high |
| free floor where a player stands at something | 4 deep or more |

**Thickness that reads at about 20 studs** (used in the blind-test stall): posts 0.6 to 0.8, planks and table tops 0.3 to 0.5, rails and crate slats 0.15 to 0.25. Rule behind it: nothing that should read is thinner than 3 pixels at play distance.

**Sides of round forms by their diameter on screen** (general practice):

| Diameter on screen | Cylinder sides | Ball |
| --- | --- | --- |
| under 20 pixels | 6 | 20 to 40 triangles, lower half deleted if it sits in something |
| 20 to 80 pixels | 8 to 12 | about 80 triangles |
| over 80 pixels | 12 to 16 | 160 to 320 triangles |
| hero piece seen close | 16 to 24 | more only if the outline still shows corners |

**Breaking the ruler** (used in the blind-test stall, general practice): built things lean 2 to 5 degrees at most and stay upright where they carry load; loose things (crates, sacks) turn 5 to 15 degrees; widths and spacing of planks vary by 10 to 15 %.

**Colour** (general practice): a position gradient changes the value by 10 to 20 % from top to ground. Shares by surface in the blind-test stall: wood 68 %, cream 16 %, red 12 %, fruit 4 %.

**Collision for something a player stands at** (not tried in Studio): one box would block the place in front of the counter, a hull would fill the place behind it. Use one box each for the counter, the walls and the posts, none for cloth; the visible meshes then need no collision of their own. Build the boxes in Studio as invisible anchored parts, or ship them as simple meshes whose names say what they are, as the skill `model-roblox-set-pieces` does.

## Checklists by kind

General craft, not measured for this skill. Use them as questions to ask, not as rules.

- **Props.** Readable as a black outline? Thick enough? Grounded: does it sit on the floor with a base or a dark contact edge, or does it float? Bottom faces deleted? Pivot at the bottom centre?
- **Things a player stands at, under or in** (stalls, shelters, gates). Counter and headroom from the table above. Where does the player stand, and is that floor free of collision? What does the player see from there: the underside of the roof, the back of the counter.
- **Buildings and modular kits.** One grid for all pieces (for example 4 studs), so walls, floors and doors snap. Doors and steps sized for a character: try the character in the doorway. Long walls broken by a base, a band and a top. Each kit piece one mesh, reused. Collision as boxes.
- **Weapons and tools in the hand.** Model it around the grip: the grip is the pivot. The outline must read at the size of a hand, from behind the character; make the working end larger than life. No thin blades edge-on to the camera.
- **Vehicles.** Wheels, doors and anything that turns are their own meshes with the pivot on the axle or hinge. Seats sized by a sitting character. The body reads from above and behind, where the player's camera is.
- **Plants and rocks.** A few large clumps, not many leaves. Three or four variants, turned and scaled, hide the repetition. Transparent leaf cards cost more to draw than solid forms; use them sparingly.
- **Characters.** Outline and posture first, then proportions, clothes, hands and feet, face, paint. See `model-roblox-characters`.

## The three distances in practice

- **Far (outline).** Fill the asset black on a light ground, or look at a thumbnail the size of a postage stamp. If you cannot name it, no texture will help.
- **Play distance (forms).** Render it grey, without colour, with one light from above and to the side. You should see three to seven clear forms and where they overlap.
- **Close (material).** Now colour and roughness. Look at the colour map without light: it should look like a clean, slightly dull painting, with no shadows in it.

## How this skill was tested

The rules were not derived from props; they were derived from a character and two set pieces and then written for any asset. One blind test was run on a prop, on 2027-01-01:

- Two fresh agents got the same brief (a market stall: wooden frame, striped awning, counter, crates of fruit) and Blender 5.3 without a screen. One had the first version of this text and nothing else, the other had no skill.
- Both delivered a stall that reads at play distance, in vertex colours, with a picture next to a 5.7 stud figure. Neither was imported into Studio.
- With the skill: the outline check of step 3 made the agent throw away a box-shaped blockout before any detail existed; the stall has braces, rafters, an awning that is steeper on one side, and crates as one mesh placed five times. 2,503 triangles as unique meshes, 4,158 drawn.
- Without the skill: a cleaner but more even stall, symmetric, no shared meshes, 4,548 triangles, of which 1,728 are fruit.
- This is one build each, judged by the author of the skill, with different light in the two pictures. It shows that the text can be followed and where it helped; it does not prove that results are better on average.
- The agent with the skill listed 16 places where it had to guess: what the triangle table counts, colour without textures, thin surfaces, bevel width, collision and headroom for something a player stands at, judging without the game, amounts for "a little". This version answers them, partly with the starting numbers above. The revised text has not been tested blind again.

## Result format

Say for the asset: the five lines of the brief, what each reference was used for, triangle count per mesh, texture sizes, pivot and collision choice, one picture from the play distance with a character for scale, and what was not tested.

## Sources

- Roblox Creator Docs, General modeling specifications: https://create.roblox.com/docs/art/modeling/specifications
- Roblox Creator Docs, Texture specifications: https://create.roblox.com/docs/art/modeling/texture-specifications
- Roblox Creator Docs, Collisions: https://create.roblox.com/docs/workspace/collisions
- Roblox engine reference, Camera (FieldOfView, default 70): https://create.roblox.com/docs/reference/engine/classes/Camera
- Roblox engine reference, MeshPart (DoubleSided): https://create.roblox.com/docs/reference/engine/classes/MeshPart
- Library skills `import-blender-models-into-roblox-studio`, `model-roblox-characters`, `model-roblox-set-pieces`, `measure-3d-model-references`
