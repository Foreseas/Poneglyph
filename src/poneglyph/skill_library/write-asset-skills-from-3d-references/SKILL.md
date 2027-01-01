---
name: write-asset-skills-from-3d-references
description: "Learn how a kind of 3D asset is built well and turn that into a skill other agents can use: measure several good reference models, rebuild one until an overlay matches, log every correction, test the draft on the references you did not rebuild and on a far-away brief, test blind with a fresh agent, and write down only what held. Use it when someone wants an agent to get good at characters, weapons, vehicles, buildings, props or any other asset kind, says 'learn from these models and make a skill', or when an asset skill keeps producing the same asset (Skill für Assets erstellen, aus Modellen lernen, immer die gleiche Figur). Not for building one asset."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "the way the library skills model-roblox-characters, model-roblox-set-pieces and measure-3d-model-references were made: one reference character rebuilt by overlay, a counter-test with a different figure that exposed a fixed face, and a closed test in which a known difference between two heads was found and corrected; a dry run of this text by a fresh agent on a vehicle task, whose objections were worked in"
  not-checked: "the method was carried out once, for humanoid characters, and the numbers come from that case; the test on held-out references (step 7) and the hard-surface rows were added after the dry run and have not been carried out"
  resources: "references/background.md"
  tags: "asset-skills, 3d-assets, skill-writing, reference, roblox, blender, evaluation"
  requires: "file-reading, image-viewing"
  example-task: "Here are three good low-poly vehicles. Learn how they are made and write a skill so that other agents can build vehicles of that quality."
---
# Write asset skills from 3D references

A skill about assets is worth something when an agent that has never seen your references builds a new, different asset of the same quality with it. Two things stand in the way. You learn one asset and write down that asset. And you judge by eye, so errors of a few percent stay in. The method answers both: measure instead of looking, and test the draft on models it has not seen before you ship it.

The product is written knowledge: what good looks like for this kind, in which order to build, what to check. A tool or generator can come with it, but a reader with another tool must still learn the kind from the text.

## When to use / not

- Someone gives you reference models and wants an agent to learn that kind of asset and pass it on as a skill.
- An asset skill exists but every result looks like its example, or works only for the case it was made on.
- To build the asset itself use `make-good-roblox-3d-assets` and the skill of its kind; to measure and overlay use `measure-3d-model-references`.
- Not for a single asset that nobody will build again, and never to reproduce a protected design, a brand or a real person.

## Steps

1. **Name the kind, the level and the roles of the references.** One sentence for the kind ("low-poly vehicles for a racing game"). Three references or more that show the level wanted and differ from each other; with fewer, say so in the skill. Choose the most ordinary one as the model to rebuild and keep the others back as **held-out** models for step 7. Rights: read the licence that came with each model; whatever it says, references are for measuring here. No mesh, texture, name or likeness of theirs goes into the skill or its examples.

2. **Measure every reference before you build.** For each one a table with:
   - size in studs and next to a character; triangles per part; number of meshes, materials and texture sets; texture sizes and pixels per stud;
   - proportions as shares of the largest dimension (heights, widths, depths, where the big masses sit);
   - construction: the list of parts, which parts are separate and where their pivots are, how many sides round parts have, which edges are sharp, bevelled or smooth, what is geometry and what is only colour;
   - colour: how it is carried (texture, palette, vertex colour), the main colours without light, how rough each material is;
   - function: what moves, where a character touches or sits, what the collision would be.

   The rows that matter differ by kind; the background file lists them for organic and for hard-surface assets.

3. **Compare the references and write three lists.** *Shared by all*: a rule of the kind. *Different and independent*: freedom of design. *Different but moving together* (large wheels come with high clearance and an open cabin): types within the kind; a skill that treats them as free sliders produces nonsense. With three data points write down the values you saw, not a range you made up. The shared list becomes the checklist every later build must pass.

4. **Rebuild the chosen reference, the whole first.** Build your own version with your own tools and lay it over the reference: both scaled to the same measured length, on the same ground point, same camera, four views (front, side, back, three quarters), the whole model before any part. Correct by the measured amount, from large to small: form without colour, then colour without light, then the lit picture. Set the stop rule in numbers first. In the worked case: the mean distance between the two outlines under 1 % of the largest dimension, and unlit colour at named spots within about 5 % of full scale. For hard-surface and low-poly models the overlay is only for proportions; the construction is compared by the table of step 2. Do not chase vertex positions: that is copying, and it teaches nothing. Stop as well when two rounds in a row change nothing you can name. The rebuild is for learning and is never shipped.

5. **Log every correction as it happens.** One line each: what looked wrong, what the cause was, what you changed, by how much. "Neck as wide as the jaw: the shoulder muscle ended above the chin; moved its end down by 0.4 % of the height." This log is the raw material of the skill. Corrections you do not log are lost by the next day.

6. **Sort the log and write the draft.** For each line ask whether it would hold for a different design of the same kind. Orders of work, proportions on the shared list, budgets and symptom-cause-fix lines usually hold. Values that describe this one model do not, and they go nowhere: not into the rules and not into the examples. Now write the first draft of the skill from the three lists and the lines that hold.

7. **Test the draft on the held-out references.** For each one write a brief in words from its table ("pickup, 16 studs long, open bed, four large wheels") and build it from the draft alone, without opening the model. Then measure the build like a reference and hold the two tables side by side. It does not have to match the design; it has to pass the checklist and land in the same budgets and proportions of its type. Every miss is a missing rule or a missing freedom: add it and build again. This step gives "as good as the references" a number. The builds are not shipped.

8. **Counter-test with a far-away brief.** Write a brief that is far from all references on every line of the "different" lists and build it from the draft. It must pass the checklist too. Then look for what stayed the same although the brief changed: compare part lists and the way the forms are built, not only the settings. If the sameness is in the construction, the skill needs a second way to build that part, and a new setting will not help. If it is in a value, add the setting or the rule how to choose it. Stop when the checklist passes and what still stays the same is written into the skill as a limit. In the worked case a short, round, fair figure still had the face of the tall athletic one: the draft had six numbers for a face and needed fifteen more.

9. **Test blind.** Give the draft and one more brief to a fresh agent that has none of your context, and nothing else. Read what it builds and where it stumbles: what it asks, what it skips, what it takes from an example. Fix the text, not the agent. Then test against nothing: the same brief built once with the draft and once without any skill, both rendered by one script with the same light and camera, and scored by judges who do not know which is which, half of them with the order swapped. A skill can make results worse (the first version of `make-good-roblox-3d-assets` lost four of five such pairs, on colour), and only this comparison shows it. If you cannot run fresh agents, say that the blind test is missing.

10. **Write the skill from the brief outward.**
    - Steps start at the brief and end at a check in the target program: size next to a character, pivots and separate moving parts, collision, the triangle and texture budget for the number of copies in a scene, and the view the player really has.
    - The first step makes the reader decide every line of the "different" lists, and the type, before opening an example.
    - Rules carry their reason and, where you measured, their number and on how many models.
    - The checklist from step 3, and a table "it looks like this, because of that, change this" from your log.
    - At least three examples that differ on every line. They are your own designs from your own briefs (the counter-test builds are the natural choice), each with its brief, a picture and its numbers, and with the sentence that an example gives the method and the syntax and never the values.
    - What the skill covers, how far each part was tested, and what it cannot do.
    - Tools only where they save repeated work, and only tools that ran from a fresh copy of the skill folder.

11. **Ship it clean.** Build every example from a fresh copy. Remove everything that came from the references, pictures of the rebuild included. State the basis (what was measured, on how many models) and what was not checked.

## Pitfalls

- **The skill is the manual of your tool.** It tells which buttons to press and not what good looks like. Write the knowledge first; the tool is an appendix.
- **One example.** It will be copied, with other colours. Three that differ, or none.
- **Learning from one reference.** You cannot tell its rules from its quirks. That is why the others are measured in step 2 and built in step 7. If the held-out builds fail badly, rebuild a second reference.
- **Judging by eye.** "Looks close" hid a 2 % shoulder error for many rounds. Overlay, tables and the checklist find it in one.
- **Detail first.** Rounds spent on eyes were repeated after the whole figure was compared. Whole model, then parts.
- **A new setting as the cure for everything.** Ten sliders on one construction give one asset in ten sizes.
- **Numbers from one case** written as if they were laws. Say where a number comes from.
- **Untested ranges.** A setting documented from 0.8 to 1.2 but only ever run at 1.0. Build the ends once, or give the tested value only.
- **A fitting tool that copies the reference surface.** It makes the rebuild match and teaches nothing, and its result is a copy. Leave it out.
- **Claiming a test that did not happen.** The import into the engine, the held-out builds, the blind test: name each one you skipped.

The worked case with its numbers, the rows to measure by kind, templates for the log and the lists, and the questions for the blind test: [references/background.md](references/background.md).
