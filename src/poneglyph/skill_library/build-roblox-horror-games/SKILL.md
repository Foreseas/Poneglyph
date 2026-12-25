---
name: build-roblox-horror-games
description: "Build a Roblox horror game: tension and release, one clear rule for danger, a monster that senses fairly, darkness that stays playable on phones, sound, co-op tasks, death without frustration and age ratings. Use for horror, escape and monster chase games."
metadata:
  version: "1.0.0"
  tags: "roblox-horror, roblox, monster, survival-horror, tension, jumpscare, co-op-horror"
  requires: ""
  example-task: "Build a Roblox co-op horror game with a monster that hunts by sound, tasks and an escape."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "numbers that are marked as starting points"
---

# Build Roblox horror games

Fear comes from what the player expects, not from what jumps out. A game with a clear rule ("noise attracts it") is scarier than one with random shocks, because every mistake is your own.

## One rule

Write it in one line and build everything from it: *water makes noise, noise is death*, or *it only moves when nobody looks*. Tools bend the rule, upgrades soften it, each new area adds a condition. Players must be able to say afterwards why
they were caught.

## Rhythm of tension

`Quiet → sign → threat → chase → escape → relief`

- After a chase, 30 to 60 seconds of safety. Constant danger makes people numb.
- Signs before the threat: flickering light, breathing, a door that was closed before.
- A jumpscare is the end of an expectation, at most a few per session, short, never in the first minute. Repeated ones become a joke.
- Show the monster late and never completely at first.

## A fair hunter

The monster may know only what it can perceive. Do not give it the players' positions.

1. **Senses:** noises with place and loudness, sight as a ray with angle and range. Walking is quiet, sprinting loud. The hearing range should be clearly larger than what players see.
2. **States:** patrol, investigate, chase, search. In "investigate" it goes to the *place of the noise*, not to the player.
3. **Attention:** a loud noise replaces a quiet one, and it stays with a trail for some seconds. Then distracting it works, and players can learn it.
4. **Losing it:** without contact for about four seconds the chase ends and it searches the surroundings.
5. **Speed:** in the open a little faster than walking, slower than sprinting. Increase it during the round.
6. **Audible:** its breathing or steps are a 3D sound on its body. Locating it by ear is the most important defence.

Leave safe distance at the start: the monster never appears near the spawn, and no player is its only target for long.

## Darkness that is still playable

- Dark does not mean black. Many play on phones in bright rooms. Outlines of ways must be visible at half brightness.
- Light is a resource: flashlight, matches, a pulse that shows the surroundings for a second. Danger, exit and tools get one signal colour each.
- Fog limits sight and saves performance. Check at the lowest graphics level that nobody sees through the dark, because effects are missing there.

## Together and alone

- Different jobs: one steers, one watches, one repairs. Fill empty roles with computer companions or let one player do both.
- Rescuing: those caught wait some seconds for help. That turns a mistake into a scene.
- The dead stay in the game: watch, give small hints, return in the next section.
- Players talk when something is funny. Leave quiet places for that.

## Replay

Shuffle rooms, tasks, objects and events per run with a stored seed. Three to five endings, collectable notes, a harder night. Without variation a horror game is over after one evening.

## Rating and duty

Fear, blood and violence raise the content rating and exclude younger players. Decide on it in the design, answer the questionnaire truthfully, and offer less flashing and shaking (`GuiService.ReducedMotionEnabled`).

## Test

Somebody who does not know the game plays with headphones: when do they stop, when do they laugh, do they understand why they died? Then on a phone in daylight, alone, with four players, and with one leaving during the chase.

## Sources

- Hunter with senses, states and competing noises: [sounder](https://github.com/MaxQiisagayassrigger/sounder) (MIT). Co-op roles, rules of the night and events:
  [last-bus-home](https://github.com/MaxQiisagayassrigger/last-bus-home) (MIT)
- Roblox Creator Docs: [Content ratings](https://create.roblox.com/docs/production/promotion/content-ratings),
  [The Mystery of Duvall Drive](https://create.roblox.com/docs/resources/the-mystery-of-duvall-drive)
