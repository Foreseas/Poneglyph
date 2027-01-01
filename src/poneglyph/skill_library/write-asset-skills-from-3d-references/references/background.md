# Write asset skills from 3D references: background

## The worked case

The method was carried out once, for humanoid game characters. What happened, in order:

1. **First skills, written from looking.** Two reference models were inspected and a skill was written from what was seen. The assets built with it were judged "like game pieces thrown together" next to the references. Looking had not been enough.
2. **Rebuild with an overlay.** One reference character was rebuilt and laid over the original, same frame and camera. The first rounds went into the face. Then the whole figure was overlaid for the first time and showed errors that made the face work pointless: shoulder line, neck width, how the arm hangs. After that every round started with the whole figure. End state: mean outline difference 0.7 % of the body height (1.4 % before the whole-figure rounds), skin colours without light within 2 to 6 % at cheek, nose, mouth, chin and under the eyes.
3. **Corrections that became rules.** Each of these was one line in the log and is now one line in a skill: the shoulder muscle must end below the chin or the neck reads as wide as the jaw; the wing of the nose is its own form with a steep outer wall; no automatic groove darkening on a face; lips are one flat colour each; a missing metalness map is read as half metal.
4. **A mistake in the measuring itself.** The first whole-figure numbers were partly wrong because the two models were scaled by different references. The rule that came out of it: scale both models by the same measured length (here the body height, crown to sole), stand them on the same ground point, use one camera, and check that frame before believing a difference.
5. **Counter-test.** A short, round, fair figure with grey hair was built with the draft skill alone. Body, clothes and colours changed. The face did not: the draft could scale six features of one base face. Loose hair, never used on the rebuilt model, was poor. Result: fifteen face proportions added, loose hair fixed and its limits written down, three examples that differ, the steps rewritten to start from the brief.
6. **Closed test of the measuring tools.** A neutral head and a target head with a known difference (jaw, nose, lips) were compared. The tools named the jaw corner and the nose wing; one correction round took the mean difference from 0.21 % to 0.08 % of the head height. This shows that the measuring finds a difference whose size is known.

What this case does not show: that the method works as well for hard-surface assets, and how many references are enough. It was one kind and, for the rebuild, one reference. There was no held-out reference; the counter-test found the fixed face by eye. Step 7 of the skill exists because a fresh agent, asked to plan a vehicle skill with an earlier version of this text, pointed out that nothing in it measured whether a new design was good.

## Rows to measure by kind

Not carried out for hard-surface assets; the right-hand column is general practice.

| | Organic (characters, creatures, plants) | Hard-surface (vehicles, weapons, buildings, props) |
| --- | --- | --- |
| proportions | landmarks as shares of the height (eye line, shoulder, waist, knee) | masses as shares of the length (cabin, bonnet, wheel diameter, wheelbase, ground clearance) |
| construction | one volume or several, where forms flow into each other, cloth as its own layer | part list, separate parts and pivots (axle, hinge, grip), sides per round part, bevel width, flat or smooth shading |
| detail | where the surface is calm and where it is dense | what is geometry and what is only colour |
| colour | unlit colour at named spots, broad gradients | palette size, how colour is carried (texture, palette strip, vertex colour), roughness per material |
| function | rig, which parts bend | what turns or opens, where a character sits or holds, front direction, collision shape |
| far-away brief | size, build, age, material, mood | type, size class, era, state of wear, purpose |

What "matches" means in the overlay: both outlines are drawn in the same frame, and the number is the mean distance from each outline point to the nearest point of the other outline, divided by the largest dimension of the model. For colour, compare the unlit colour map at spots you name beforehand; 5 % means 5 % of the full range of a channel.

## Templates

Correction log, one line per change (the lines are from the worked case, the round numbers are only there to show the column):

```text
round | view      | what looked wrong           | cause                          | change (with amount)           | holds for another design?
12    | front     | neck as wide as the jaw     | shoulder muscle ends too high  | end 0.4 % of height lower      | yes
19    | albedo    | blotches beside the nose    | automatic groove darkening     | switched off on the face       | yes
23    | 40 deg    | nose melts into the cheek   | wing has no outer wall         | wing as own form, wall at .078 | value no, rule yes
```

The three lists from step 3 (the first lines are from the worked case, the last line shows a hard-surface kind and is invented):

```text
Shared by all (checklist)                  | Different, independent (freedom)     | Different, moving together (types)
eye line a little above the head's middle  | width of the jaw, length of the face | heavy build: wide neck, low shoulder line
clothes fall in a few long folds           | which garments, colours, hair style  | loose garment: fewer, larger folds
one material per mesh, 2 texture sets      |                                      |
wheels are separate, pivot on the axle     | body colour, stripes, lights         | off-road: large wheels, high clearance, open cabin
```

Brief for the counter-test: take each line of the two right-hand lists and choose the value farthest from every reference.

## Questions for the blind test

Give the fresh agent the skill folder and a brief, nothing else. Afterwards read its work for:

- Did it decide the design from the brief, or start from an example and change colours?
- Which step did it skip or reorder?
- Where did it guess a number the skill should have given?
- Did it say what it could not test?
- Does the result pass the checklist of step 3, and do its numbers land where the references' numbers are?
- Put it next to the references at the same size and from the distance a player has. This look comes last; it confirms the numbers and does not replace them.

## Result format

Shipped: the skill folder, with a brief, a picture and the numbers for each example. Kept for yourself and for whoever reviews the work, never shipped: the tables of the references, the three lists, the correction log, the held-out tables side by side, the counter-test picture next to the rebuild. Said in the skill: the blind test result or the sentence that it is missing, and what was not checked.

## Sources

- Library skills `measure-3d-model-references`, `model-roblox-characters`, `model-roblox-set-pieces`, `make-good-roblox-3d-assets`: the tools and the results of the worked case.
