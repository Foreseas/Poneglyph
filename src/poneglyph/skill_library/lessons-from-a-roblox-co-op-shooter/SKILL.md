---
name: lessons-from-a-roblox-co-op-shooter
description: "Learn from 20 real bugs and improvements in one finished Roblox co-op extraction shooter built with AI: cause, fix, how it was proved and the rule behind it. Use before building, repairing or reviewing loot, saving, teleports, movement checks, hit detection, flying bots, maps, terrain, menus or performance tests in Roblox, and as a check before calling something finished."
metadata:
  version: "1.0.0"
  tags: "roblox-lessons, roblox, bugs, postmortem, extraction-shooter, bots, playtest"
  requires: "code-reading, code-editing"
  example-task: "Before I call my Roblox shooter finished, check it for the mistakes that other real projects made."
  basis: "The developer's own report on one real game (103 strict Luau scripts, lobby and round as two places), December 2026"
  not-checked: "the cases were not reproduced; code samples were not run in Roblox Studio"
  resources: "references/cases.md"
---

# Lessons from a Roblox co-op shooter

A first-person shooter for one to four players against bots. Players start in a lobby, collect loot in a round and lose their equipment if they do not get out alive. About 5,200 parts on a map of 300 × 300 studs, bots are flying
drones 7.8 studs wide. The numbers belong to this project, the rules are general.

## When to use / not

- Before you change items, saving, bots, maps, menus or tests in a Roblox game: read the matching cases.
- Before you say "finished": go through the checklist.
- Not for learning the basics of a system. This file shows where systems broke, not how to build them from nothing.

## Six rules

1. **Measure, then talk.** Several guesses were wrong; only a measurement and a picture settled them.
2. **"Nothing found" is an answer of its own.** A substitute value such as "own position" hides the error.
3. **Ask for every item:** where is it if the server crashes, the player leaves or the backpack is full *right now*?
4. **A new area means checking old systems again.** Noise, tutorial, map and loot became wrong only through a new room.
5. **Do not change an agreed rule silently.** Say what applied before, what would be new and why, then ask.
6. **Name what is open.** Something that only ran in Studio has not been tested live.

## Which case fits?

Cause, fix, proof and code for each case: [references/cases.md](references/cases.md).

| You work on | Case | What went wrong |
| --- | --- | --- |
| Free starter items, shop | 1 | free equipment became sellable after one round |
| Dropping, sharing, picking up | 2 | an item could exist twice after a server crash |
| Refund after a crash | 3 | leaving an empty server looked like a crash |
| Keys and other things used up | 4 | the key was gone although nobody got out |
| Teleports, movement checks | 5 | honest players were reported while loading |
| Hits on moving targets | 6 | shots at smoothed bots missed on the server |
| What a bot sees and shoots | 7 | eye and muzzle stuck in the wall |
| Bots in buildings | 8, 10 | no way round corners, jam at a narrow entrance |
| Flying or hovering bots | 9, 11 | climbed walls, disturbed each other across floors |
| Editing terrain | 12 | a tool turned custom materials into grass |
| Adding to the map | 13, 15 | a door frame became a ladder out of the map; four old systems broke |
| Light and surfaces | 14 | flicker, black tunnel, the wrong lamp blamed |
| Settings, windows, icons | 16, 17, 18 | sensitivity without effect, lost clicks, icons that nothing showed |
| Performance tests | 19 | "60 FPS" while nothing was drawn |
| Working with an AI | 20 | an agreed rule was changed during a repair |

## What proved itself

- **One writer for items.** Every change is a transaction that does not yield: apply, check, undo everything on an error.
- **Settle each round exactly once.** Equipment, storage and the number of the last settled round are in the same record.
- **Test players never use the real data store,** but a substitute that also stores JSON.
- **Several real clients.** Case 5 appeared only when three players started together.
- **Measure what you did not change.** After each change to the bots the old areas were tested too.
- **Numbers in config modules, texts in language files.** Missing sounds and pictures stay empty instead of getting an invented asset id.
- **A project document with the present state and all decisions.** And Git from the first day: this project had none, so old script versions survived only by chance.

## Error messages from helper scripts

| Message | Cause | Remedy |
| --- | --- | --- |
| `GetPivot is not a valid member of Folder` | a folder is not a model | go through the parts in the folder |
| `attempt to index nil with 'Parent'` when a module loads | copy of a module without a parent, so `script.Parent` is missing | put the copy in the same place first |
| `invalid argument #2 to 'insert' (number expected, got string)` | `table.insert(t, s:gsub(...))` passes two results | store the first result in a variable |
| `missing argument #1` at `tostring(remote:InvokeServer())` | the function returns nothing at all | store the result in a variable |

## Checklist before "finished"

- [ ] Every point of the request has an answer, and no agreed rule was changed without saying so.
- [ ] Items: full backpack, leaving, disconnect, server crash, double click, second player.
- [ ] Everything free followed all the way to selling it.
- [ ] Tested with as many clients as the game allows, at least two.
- [ ] Bots: narrowest corridor, largest group, second floor, right beside a wall.
- [ ] Map: outer border tested by jumping and climbing; no two surfaces in the same plane.
- [ ] Old systems in a new area: noise, markers, map, value of the loot, number of bots.
- [ ] Every new setting and every new data field has a visible effect in the game.
- [ ] Performance measured, with a picture from the same moment.
- [ ] Output without errors, test aids deleted, debug rights removed before the public start.
- [ ] The report names open gaps and everything that was tested only in Studio.

## Not known from this project

Rejoining after a real disconnect, rounds with several real people, high real delay, weak devices, phones and gamepads, voice between two microphones, text filter and analytics in live operation, and what strangers think of balance and feel.
