---
name: design-roblox-core-loops
description: "Turn a Roblox game idea into a core loop worth repeating: the action players do most, the reward, the progression that changes the next round, social play and a small prototype that proves the fun. Use when planning a new Roblox game, when a game feels boring or shallow, or when choosing between game ideas. Not for writing the code."
metadata:
  version: "1.0.0"
  tags: "roblox-game-design, roblox, core-loop, game-design, prototyping, retention"
  requires: ""
  example-task: "I have an idea for a Roblox game about a bakery. Turn it into a core loop that is fun and find out what to prototype first."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "numbers that are marked as starting points"
---

# Design Roblox core loops

A Roblox player can leave with one tap and join another game with friends seconds later. The design has to be fun before it is
deep, readable without text, playable on a phone, and better with other people in it.

## 1. Write the loop in one line

Fill in: **players [action] to get [reward], spend it on [change], which makes the next [action] [different].**

- *Weak:* click to get coins, buy a sword that gives more coins per click. Only a number changes.
- *Strong:* throw a treat to reach a biome, tame the pet living there, place it so it earns, buy more power to reach a farther
  biome. Every purchase opens a place and a pet the player has not seen.

Check the three layers separately:

| Layer | Question | Warning sign |
| --- | --- | --- |
| Moment to moment | Is the bare action fun with no reward at all? | Testers stop as soon as rewards are switched off |
| Repeated action | Is there a decision, a skill or a surprise in it? | The best strategy is always the same |
| Progression | Does the reward change what I can do or see? | Upgrades only multiply a number |

Fix them in this order. Progression cannot rescue an action nobody enjoys.

Four patterns that return in many successful games:

- **One number opens everything.** Every gate shows what is needed and what the player has. Side systems raise this number or are cut. Failure names it, so everyone knows what to do next.
- **Risk after the reward.** Loot belongs to the player only at home, and something chases them on the way. Every run becomes a small story.
- **A skill moment that costs little:** a timing meter, a choice of route, a good moment to sell. A bad try gives less, never nothing.
- **Progress others can see:** a bigger character, a fuller base, not just a counter.

## 2. Fit the platform

- **Mobile first.** Most players are on phones: one thumb moves, one acts. An action that needs a precise mouse needs another design.
- **Follow genre habits, break one of them.** Players already know how a tycoon, obby or simulator works, so they need no
  explanation. Keep those rules and change one thing people will talk about. Odd ideas do better here than on other platforms.
- **Explain it in one picture.** If the hook cannot be shown in one thumbnail without words, it is too complicated.
- **Give friends something to do together.** Other players are content that never runs out. Name at least one moment in the loop
  that is better with a friend: trade, help, compete, show off, scare, carry.
- **Tourists and locals.** Most visitors hop between games; a few stay and form the community. The first five minutes are for
  tourists, the long goals for locals.
- **Watchable.** Ask whether a video creator could make ten funny minutes from it.

## 3. Give goals at three distances

Players need to see all three at any time: something for this session (next upgrade, next checkpoint), something for this week (a
collection, a new area), something for months (rank, rare item, mastery). Show the next goal in the world, not only in a menu.

## 4. Prototype the riskiest question

1. Write down what must be true for the game to work, for example "throwing and steering is fun for five minutes".
2. Build only that, with grey parts and no saving, shop or menus. A few hours, not weeks.
3. Watch 3 to 5 people play it on a phone. Say nothing. Note where they hesitate, smile and stop.
4. Decide: did they start another round without being asked? If not, change the action, not the graphics. After about three attempts
   without that moment, take another idea.

Paper is enough for economy and rules; feel, timing and camera need Studio.

## Mistakes that kill games

- Building shop, pets, codes and daily rewards before the action is fun.
- A long tutorial in place of a clear first action.
- Copying a hit completely: its players already have it, and their friends are there.
- A single-player design with other avatars walking around in it.
- Content that is used up in an hour, with nothing that players make for each other.

## Done when

The loop fits in one sentence, a stranger can say after 30 seconds what they are doing and why, testers start another round on their
own, and you can name the first three goals a new player will reach.

## Sources

- Roblox Creator Docs: [Core loops](https://create.roblox.com/docs/production/game-design/core-loops),
  [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox),
  [Prototyping](https://create.roblox.com/docs/production/game-design/prototyping)
- The four patterns come from a study of 16 successful games by the author of [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
- The "strong" example follows the loop of the open-source game
  [throw-treats-tame-pets](https://github.com/Ar7ti/throw-treats-tame-pets) (MIT)
