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
| seat, above the floor the feet stand on | 1.5 to 2 |
| free width for a sitter between ropes, rails or armrests | 4 or more |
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

**Colour** (from the five blind pairs below and general practice): parts with different jobs differ by about 0.2 in the grey value of the picture (sRGB, 0 to 1); faces of one hard form get vertex colour multipliers of about 1.0 on top, 0.85 on the sides and 0.7 underneath (linear, as glTF stores them); a position gradient changes the value by 10 to 20 % from top to ground. In the pairs the winning assets had a dark brown frame against light planks (tower), a yellow cage on a blue body (buggy), bright gold heaped above the rim against a dark red lining (chest), and a near-white blade with a dark groove (sword). Shares by surface in the blind-test stall: wood 68 %, cream 16 %, red 12 %, fruit 4 %.

**Collision for something a player stands at** (not tried in Studio): one box would block the place in front of the counter, a hull would fill the place behind it. Use one box each for the counter, the walls and the posts, none for cloth; the visible meshes then need no collision of their own. Build the boxes in Studio as invisible anchored parts, or ship them as simple meshes whose names say what they are, as the skill `model-roblox-set-pieces` does.

## Checklists by kind

General craft, not measured for this skill. Use them as questions to ask, not as rules.

- **Props.** Readable as a black outline? Thick enough? Grounded: does it sit on the floor with a base or a dark contact edge, or does it float? Bottom faces deleted? Pivot at the bottom centre?
- **Things a player stands at, under or in** (stalls, shelters, gates). Counter and headroom from the table above. Where does the player stand, and is that floor free of collision? What does the player see from there: the underside of the roof, the back of the counter.
- **Buildings and modular kits.** One grid for all pieces (for example 4 studs), so walls, floors and doors snap. Doors and steps sized for a character: try the character in the doorway. Long walls broken by a base, a band and a top. Each kit piece one mesh, reused. Collision as boxes.
- **Weapons and tools in the hand.** Model it around the grip: the grip is the pivot, and in Roblox the part named `Handle` of a Tool sits in the right hand (engine reference, Tool). A hand of the blocky character is about 1 stud wide: a grip 0.25 to 0.4 studs thick and at least 1.2 long, a guard wider than the hand. The outline must read at the size of a hand, from behind the character; make the working end larger than life and light against the ground. No thin blades edge-on to the camera. Put the check picture at the height of the hand, not on the ground.
- **Vehicles.** Wheels, doors and anything that turns are their own meshes with the pivot on the axle or hinge; no position gradient on parts that spin. Wheels larger than true to scale and free to steer without cutting into the body. The seat is a Seat or VehicleSeat part in Studio that the character is welded to (engine reference, Seat): say where it goes. A sitting blocky character reaches about 3.2 studs above the seat (trunk 2, head 1.2) and needs about 2 studs for the legs in front; give the cab 0.5 more above the head. The body reads from above and behind, where the player's camera is: give the back as much as the front. The largest colour family may be the neutral one (tyres, frame); then the body colour is the one clear colour and the frame is what contrasts with it. Undersides stay if the vehicle can roll over.
- **Things that open or are looked into** (chests, crates, cabinets). Wall thickness, a rim, inner walls and a floor. The inside gets a colour that sets off the content (dark or opposite). Content heaped above the rim, since what lies below it is in shadow from play distance. Lid and body separate, pivot on the hinge line, closed state checked for parts that cut through.
- **Tall things and things players go onto** (towers, platforms, bridges). Two distances: the far one sets outline, thickness and the plan of light and dark; the near one sets where detail, bevels and rails go. From eye height the underside of a roof or deck is the main surface: give it beams and a darker tone. Legs may splay; that is construction, not a broken ruler. Ladders: rungs 1 to 1.5 studs apart, 3 or more clear between the rails, an opening at the top; whether a character climbs it is decided in Studio (a TrussPart is the sure way), so say it was not tried. Rails 3 or more high.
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
- This is one build each, judged by the author of the skill, with different light in the two pictures.
- The agent with the skill listed 16 places where it had to guess: what the triangle table counts, colour without textures, thin surfaces, bevel width, collision and headroom for something a player stands at, judging without the game, amounts for "a little". Version 1.0.0 answered them.

**Five blind pairs, version 1.0.0, 2027-01-01.** Ten fresh agents built five assets (the stall above, a one-handed sword, an off-road buggy, a treasure chest with an open lid, a watchtower with a ladder), each once with version 1.0.0 and once without any skill. All ten files were rendered by one script with the same light, camera and 5.7 stud figure. Two further agents, told only that two artists had built the same assets, scored every pair from 1 to 10 on read at play distance, forms, colour, finish and fit for a game; the second saw the rows in the opposite order.

| Asset | Judge 1 (with : without) | Judge 2 (with : without) |
| --- | --- | --- |
| stall | 39 : 36 | 39 : 38 |
| sword | 31 : 43 | 31 : 41 |
| buggy | 42 : 39 | 37 : 43 |
| chest | 34 : 45 | 34 : 43 |
| tower | 37 : 40 | 34 : 39 |

- Version 1.0.0 lost. Summed over the five assets the judges gave 183 and 175 points with the skill against 203 and 204 without.
- The loss is colour: 32 against 42 and 32 against 43 points. Forms were level (39 : 38 and 37 : 39). The judges named the same faults each time: one tone for frame and infill, a blade the colour of the ground, gold low and in shadow, a dark cage on dark tyres. The old step 7 ("paint calm", lower saturation, metalness 1 for metal) had produced exactly that.
- Where the skill helped, it was form: the buggy's bent cage and body with volume, the stall's sagging awning and braced frame, the tower's roof.
- The ten agents listed about 80 places where they had to guess. The ones that repeat are answered in version 1.1.0: a plan of light and dark, a focal point, colour and metal without textures, symmetric objects, hand-held things, seats, things that open, tall things with two distances.
- One build per cell. That is enough to see a fault of this size and too little to rank the assets.

**Eight blind pairs, version 1.1.0, 2027-01-01.** Sword, chest, tower and buggy were built again with version 1.1.0 and set against the old builds without a skill. Four kinds the text had never been tried on (a ship's cannon, a rowing boat, a blacksmith's hut, an oak with a swing) were built with and without it. The agents read a copy without the sentences that describe how the earlier winners looked. Four judges scored all eight pairs, two in each row order. Points out of 50, with the skill : without:

| Asset | Judge 1 | Judge 2 | Judge 3 | Judge 4 | Pairs won |
| --- | --- | --- | --- | --- | --- |
| sword | 39 : 36 | 42 : 36 | 40 : 36 | 38 : 36 | 4 of 4 |
| chest | 41 : 40 | 40 : 38 | 37 : 41 | 39 : 37 | 3 of 4 |
| tower | 37 : 40 | 38 : 39 | 37 : 39 | 38 : 40 | 0 of 4 |
| buggy | 39 : 41 | 39 : 34 | 37 : 41 | 40 : 39 | 2 of 4 |
| cannon | 39 : 34 | 38 : 39 | 36 : 39 | 40 : 37 | 2 of 4 |
| boat | 39 : 38 | 39 : 36 | 38 : 36 | 39 : 38 | 4 of 4 |
| hut | 37 : 38 | 40 : 38 | 37 : 38 | 38 : 40 | 1 of 4 |
| tree | 42 : 31 | 43 : 33 | 43 : 32 | 39 : 31 | 4 of 4 |

- Every judge had the skill ahead in total: 313 : 298, 319 : 293, 305 : 302 and 311 : 298 of 400. On the four new kinds it was 627 : 578 over all judges, on the four old ones 621 : 613.
- By criterion (mean of 32 scores, with : without): read 7.9 : 7.6, forms 7.7 : 7.1, colour 7.8 : 7.4, finish 7.7 : 7.7, fit for a game 7.8 : 7.4. The colour loss of version 1.0.0 is gone.
- One pair is large (the tree: trunk and limbs shown, a crown with light and dark, a red seat). Most others are within three points, and the judges disagree on three of them.
- What still lost: the tower (a closed cabin under a large roof against an open railed platform), the hut (smaller and cooler than the plain one with a varied red roof), and parts that touched in one value (red wheels on a red carriage, a dark cage on a blue body). The lines on showing what an asset is for, a value per part and tone variation on large surfaces were added after this round and are not tested.
- The old four are not a clean test: the text was revised with their faults in view. The new four are.

## Result format

Say for the asset: the lines of the brief, what each reference was used for, triangle count per mesh, texture sizes, pivot and collision choice, one picture from the play distance with a character for scale, and what was not tested.

## Sources

- Roblox Creator Docs, General modeling specifications: https://create.roblox.com/docs/art/modeling/specifications
- Roblox Creator Docs, Texture specifications: https://create.roblox.com/docs/art/modeling/texture-specifications
- Roblox Creator Docs, Collisions: https://create.roblox.com/docs/workspace/collisions
- Roblox engine reference, Camera (FieldOfView, default 70): https://create.roblox.com/docs/reference/engine/classes/Camera
- Roblox engine reference, MeshPart (DoubleSided): https://create.roblox.com/docs/reference/engine/classes/MeshPart
- Roblox engine reference, Tool (the part named Handle is held in the right hand): https://create.roblox.com/docs/reference/engine/classes/Tool
- Roblox engine reference, Seat (a character that touches it is welded to it and sits): https://create.roblox.com/docs/reference/engine/classes/Seat
- Library skills `import-blender-models-into-roblox-studio`, `model-roblox-characters`, `model-roblox-set-pieces`, `measure-3d-model-references`
