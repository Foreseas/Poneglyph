---
name: design-roblox-worlds
description: "Plan and build a Roblox map that leads players: spawn, landmarks, hub and plots, zones as visible progress, signs on the object, scale, grey-box test, modular kits and streaming-friendly models. Use for new maps, when players get lost, or when a world looks empty. Not for lighting or random generation."
metadata:
  version: "1.0.0"
  tags: "roblox-level-design, roblox, map-design, world-building, greybox, zones, landmarks"
  requires: ""
  example-task: "Design the map for my Roblox game with a lobby, plots and five zones, so that players know where to go."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "numbers that are marked as starting points"
---

# Design Roblox worlds

In good Roblox games the map shows progress, shops stand on the way and information hangs on the thing it is about. A player should know where to go without opening a menu.

## 1. Choose the shape

| Shape | Good for |
| --- | --- |
| **One line outwards** from the home base | simulators, obbies, "run in and get back" games: farther is harder and worth more |
| **Hub with branches** | several activities, level areas in all directions |
| **Ring of plots** round a shared centre | tycoons: everyone sees what others have built |
| **Arena with loops** | rounds and combat: several exits, no dead ends |
| **Small lobby plus separate stages** | round games and dungeons |

Rules for all of them:

- **Spawn looks at the first goal.** What players need in the first minutes lies within about 80 studs.
- **Show what comes next.** The next zone rises behind the wall, the portal glows at the end of the street. Wishes start with looking.
- **One landmark per area** that is visible from far away, and one colour and floor for each zone. One screenshot should be enough to recognise the place.
- **Give long ways a return:** a teleport, a slide, a vehicle. The way out is an adventure once and a chore the tenth time.

## 2. Test it in grey first

1. Build floor, walls and ways from plain blocks. Place a character next to them; doors about 8 × 5 studs feel right, and rooms need more height than in reality because of the camera.
2. Measure walking times. The normal speed is 16 studs per second, so 160 studs are ten seconds. Between two interesting points it should be under ten.
3. Play with friends on phones. Watch where they stop, turn the camera or run into a corner.
4. Move and delete now, because it is cheap. Decorate only when nobody asks for the way any more.

## 3. Information in the world

- **At the gate:** what is needed and what the player has, green or red ("Needs 65 power, you have 40").
- **At the object:** price, name, income per second. A sign shows only one thing and reads from 30 studs.
- **At the event:** the countdown hangs where the event happens.
- **Shops** open when the player steps into a ring, and close when they leave. If somebody closes the window, do not open it again until they step out and back in.
- Danger, safety and rarity have the same colour everywhere, in the world and in the interface.

## 4. Build with a kit

- Modules on a grid of 4 or 8 studs, with the pivot in a corner, so that walls and floors snap together. Turned and scaled copies of a few meshes look rich and cost little.
- Make repeated things **packages**, so that a repair changes all copies.
- **Detail where eyes are:** at eye level, at the goal and at the edges of ways. Large quiet surfaces between them help reading.
- Hills, water and distant shapes from terrain or a few big meshes hide the edge of the world better than a wall.
- Anchor everything that does not move. Turn off `CanTouch` and `CanQuery` for decoration, and `CastShadow` for small parts.

## 5. Prepare for streaming

Large maps are loaded in parts, therefore:

- Keep one model roughly under 64 studs, not a whole village in one model.
- Set `ModelStreamingMode` to `Atomic` for models whose parts a client script needs together, and `Persistent` only for the few things everyone always needs.
- Set `LevelOfDetail` to `SLIM` for static models, so that they remain visible from far away.
- Client scripts must cope with parts that are missing or arrive later. Tags with `CollectionService` do that better than paths.

## Done when

A new player reaches the first goal without a hint, names the next area they want to see, finds home again, and the frame rate holds at the fullest place on a weak phone.

## Sources

- Roblox Creator Docs: [Streaming techniques](https://create.roblox.com/docs/workspace/streaming/techniques),
  [Design for performance](https://create.roblox.com/docs/performance-optimization/design),
  [Greybox your environment](https://create.roblox.com/docs/tutorials/curriculums/environmental-art/greybox-your-environment)
- Map shapes and signs in 16 successful games: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
