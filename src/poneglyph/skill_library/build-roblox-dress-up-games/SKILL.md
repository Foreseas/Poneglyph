---
name: build-roblox-dress-up-games
description: "Build a Roblox dress-up or fashion show game: rounds with a theme, a timed dressing phase with a wardrobe of items, colours and layers, a runway where each player is shown, voting that is fair and hard to abuse, results and ranks, outfits built with HumanoidDescription and accessories, saved outfits and a wardrobe that grows. Use for fashion, makeover and outfit contest games."
metadata:
  version: "1.0.0"
  tags: "roblox-dress-up, roblox, fashion-game, outfit-contest, runway, voting, wardrobe, makeover"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox fashion show game: a theme is announced, players have five minutes to dress, then everybody votes on the runway."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game design practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox dress-up games

The contest form of this genre is a small stage show in three acts: get a theme, make something, be seen and judged. The making must be quick and pleasant with a thumb, and the judging must feel fair, or players stop caring about the first two acts.

**Contest or free dressing?** A person who wants a makeover room, an avatar editor or free dress-up needs the wardrobe and "Putting items on" and none of the rounds, runway or voting. A person who wants a fashion show needs all of it. Ask if it is unclear. The style of the game, its item categories, themes, phase times and rewards are theirs to set; the lists and times here are examples of what such games use. When you fill a gap, fit it to their style and tell them what you set.

## The round

The phases of a contest round. The times are typical values to start from, not fixed ones.

| Phase | Typical time | What happens |
| --- | --- | --- |
| Intermission | 20 to 30 s | results of the last round, new players arrive |
| Theme | about 5 s | one theme for all, big on screen and kept visible |
| Dressing | 3 to 6 min | players build an outfit in the dressing area |
| Runway | 10 to 15 s per player | each player walks and poses; the others vote |
| Results | about 20 s | podium for the best, rewards for all |

The server runs the phases with one clock. Late joiners during dressing get the remaining time; during the runway they watch and vote. A round needs enough players for a vote to mean something (three is a sensible minimum); fill the wait with free dressing.

## Themes

- A long list, so that repeats are rare: a hundred or more for a game played daily. Group it, for example by style, occasion, character, colour and era, and write themes that suit this game's audience and look.
- Themes must be open enough for several readings and clear to a ten-year-old.
- Let the server pick so that the most recent ones are not repeated. Now and then let players vote between a few.
- All themes are the game's own fixed texts. Themes typed by players need the text filter and a moderator's eye; most games do without.

## The wardrobe

- Items in categories. Common ones are hair, tops, bottoms, dresses, shoes, accessories and faces, plus skin tone and poses; use the categories this game's items need.
- Each item is data: id, category, asset or model, which colour areas it has, how it is unlocked.
- A grid of pictures with large cells; one tap puts it on, a second takes it off. Colour and pattern pickers apply to the selected item. A search and "recently used" row help once there are hundreds of items.
- Layering is the depth of the genre: several accessories per slot, jackets over tops, colour for each part. Limit the total per player (for example 20 items) for performance.
- Racks in a 3D room are charming but slow; give every rack a panel as well. On a phone the panel is the wardrobe.
- An "undo" and a "clear all".

## Putting items on

- Clothing and body items of the Roblox catalogue go through `HumanoidDescription` and `ApplyDescriptionAsync` on the server.
- Your own items are models or accessories attached to the character: `Humanoid:AddAccessory`, or a model with a `RigidConstraint` to a body attachment. Recolour by setting colours on the item's parts.
- The client asks "wear item X with colours Y"; the server checks that the item exists, is unlocked for this player, the category limit holds and, in a contest, the phase is dressing. Then it applies the change.
- In a contest, use a fixed base body for everybody (same rig, same scale) so that items fit and nobody gains from a tiny or huge avatar. Restore the player's own avatar when they leave the mode.
- Apply changes in small steps; rebuilding the whole character for one hair colour causes flicker.

## The runway

- One player at a time in a random order, moved by the server along a path, with a few poses the player chose. The camera of every client follows.
- Show the name only after the vote if you want less friend voting.
- Others see the theme again while judging.
- The player on the runway cannot vote for themself.

## Voting

- A simple scale, such as one to five stars per outfit, sent once per voter and target, accepted only during that player's walk.
- The score is the **average**, so that players shown to fewer voters are not punished. Break ties by the number of top votes.
- Count only votes from players who were present for the walk. Ignore voters who gave everybody the lowest mark; that is the usual way to push one's own rank.
- Bonus stars as a paid item unbalance the contest quickly. If the person wants to sell an advantage, keep it small and visible.
- Everybody gets something: currency for taking part, more for the podium, a little for voting.

## Progress

Options, if the game should grow beyond single rounds:

- Currency buys new items; a level from experience unlocks categories and poses. New players need enough at the start to make a decent outfit for any theme: basics in every category and all colours.
- Ranks by total score give a title above the head.
- Saved outfits: slots where a player stores a whole look to reuse and adapt. Store item ids and colours.
- Sets, seasons and limited items give reasons to return. A pass with more wardrobe, more outfit slots and extra poses is the usual purchase.

## Safety

- No free text on the runway. Reactions through preset stickers or emotes.
- Items and themes fit the age rating; check combinations that could look unsuitable, and keep a base layer on the body that cannot be removed.
- A report button on the runway view.

## Performance

A full server of players with many layered items each is heavy. Keep item meshes light, share textures, limit items per player, and do not render far players in the dressing room in full.

## Sources

- Roblox Creator Docs: [Character appearance](https://create.roblox.com/docs/characters/appearance),
  [HumanoidDescription](https://create.roblox.com/docs/reference/engine/classes/HumanoidDescription),
  [Emotes](https://create.roblox.com/docs/characters/emotes),
  [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox)
