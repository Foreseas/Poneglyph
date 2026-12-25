---
name: build-roblox-tycoon-games
description: "Build a Roblox tycoon: assign plots, purchase buttons, income without thousands of physical drops, visible construction, saving and restoring the base, offline earnings, and goals after the last button. Use for tycoon, factory, restaurant, shop and base-building games."
metadata:
  version: "1.0.0"
  tags: "roblox-tycoon, roblox, droppers, plots, base-building, passive-income"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox tycoon with plots, droppers, conveyors, upgrade buttons and saved bases."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox tycoon games

The joy of a tycoon is seeing an empty plot become a place of your own. Waiting is its biggest weakness: there must always be something useful to do by hand.

## Data first

Describe every purchase in one table. Buttons, prices, saving and display all come from it.

```lua
-- ReplicatedStorage.TycoonItems
return {
	Dropper1 = { price = 0, income = 2, requires = {} },
	Walls = { price = 60, income = 0, requires = { "Dropper1" } },
	Dropper2 = { price = 150, income = 5, requires = { "Dropper1" } },
	Upgrader1 = { price = 900, multiplier = 1.5, requires = { "Dropper2" } },
}
```

The plot template contains one model for each key. Saved is only the list of bought keys, never the position of parts. Never rename a key after release.

## Plots

1. On joining the server looks for a free plot, sets an `OwnerUserId` attribute and puts name and picture on the sign.
2. It waits for the profile, then builds everything already bought, quickly and in the right order.
3. Set the player's `RespawnLocation` or move the character there.
4. On leaving: save, clear the plot, release it. Never give it to the next player before it is empty.

Set the server size to the number of plots at most.

## Buying

When a button is touched, the server checks: does this plot belong to the player, does the item exist, is it not yet bought, are the requirements met, is there enough money? Then without a yield: take the money, note the key, show the model.
`Touched` fires many times, so the "already bought" check is what protects you, not a wait.

- Show only the next two to four buttons. Twenty signs at once are confusing.
- Button red or green depending on the money, plus "you need 40 more".
- Let new parts pop up with sound. This is the reward, so do not just make it visible.

## Income without a lag machine

Physical drops look good, but hundreds of them bring the server down. Separate **calculation and show**:

- The server adds `income per second × time passed` once a second. It needs no parts for that.
- Each client moves some decorative drops along the conveyor and lets them vanish at the end.
- If players must pick up drops by hand, limit the number per plot and combine value: ten drops of 1 become one of 10.

Income collects in a collector that the player empties. That is a small visit, not a chore; later an employee does it.

## Against boredom

- **Active work pays more than waiting:** serve customers, deliver crates, repair machines, choose a good moment to sell.
- **Automation as reward:** the player does a job by hand first, then hires somebody for it. The value is obvious.
- **Changing bottleneck:** sometimes supply is short, sometimes processing, sometimes sales.
- **Choices:** two ways to extend, own colours and furniture. Otherwise all bases look the same.
- **Neighbours:** visit, help, gifts, small raids with protection for new players.

## After the last button

Plan this before release: a second floor, a prestige with a new theme, a collection, orders, a customer rating. Without it players leave just when they like the game most.

**Offline earnings:** a small part of normal income with a limit of some hours, calculated from the saved server time. Show it as a pile of money in the base that the player collects.

## Test

Two players buy at the same time, somebody buys and leaves at once, plot changes the owner, old save with new items, all plots full with everything bought, a hundred quick touches on one button.

## Sources

- Roblox Creator Docs: [Design for Roblox](https://create.roblox.com/docs/production/game-design/design-for-roblox) (genre),
  [Rewarded video for tycoons](https://create.roblox.com/docs/production/promotion/rewarded-video-playbooks/tycoon)
- Plots, paid slots and offline income: [throw-treats-tame-pets](https://github.com/Ar7ti/throw-treats-tame-pets) (MIT),
  [GrowABrainrot](https://github.com/Holmes-99/GrowABrainrot) (MIT)
- Automation and bottlenecks: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
