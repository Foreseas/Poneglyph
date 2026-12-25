---
name: design-roblox-onboarding
description: "Design the first minutes of a Roblox game so that new players understand it, have fun at once and come back: no text walls, arrows and highlights instead, tips at the right moment, timed hints, an early win and a funnel that shows where players leave. Use for tutorials, first-time user experience, high bounce rate or weak day 1 retention."
metadata:
  version: "1.0.0"
  tags: "roblox-onboarding, roblox, ftue, tutorial, first-session, retention"
  requires: "code-reading, code-editing"
  example-task: "New players leave my Roblox game after one minute. Fix the first five minutes."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Design Roblox onboarding

Roblox's recommendation system counts how many players leave within 60 seconds and within 61 to 180 seconds as a **negative** signal.
The first minute therefore decides twice: whether this player stays, and whether the game is shown to others.

## The first five minutes, step by step

| Time | The player should | You provide |
| --- | --- | --- |
| 0 to 10 s | Be in the world and able to move | Fast load, no menu, no credits, a spawn facing the first goal |
| 10 to 30 s | Do the core action once | One glowing target and one action, impossible to fail |
| 30 to 90 s | Get a reward and spend it | A first purchase they can always afford, with a visible change |
| 1 to 3 min | Finish the whole loop by themselves | The same loop again, less help |
| 3 to 5 min | Have a small celebration and see what comes next | Effect and sound, then the next area, pet or rank in plain sight |

Keep the first levels quick to reach. Give a starter item instead of asking for patience.

Rig the beginning: the first reward is certain, the first purchase costs exactly what the player has, the first opponent is slow, and targets for the lesson are reserved for this player. Sell nothing and show no offers during
the tutorial and for some minutes afterwards.

Work out the current step from the saved state ("no pet yet", "pet, but none placed") instead of a counter. Then the guide cannot get stuck when somebody does things in another order or rejoins.

## Teach without text

Use the first method on this list that works:

1. **Layout:** a path, a light or an open door that leads the right way.
2. **World marker:** trail, arrow or beam from the character to the target.
3. **UI highlight:** dim everything except one button and point at it. Better than "open your inventory with the backpack button".
4. **A picture sign** at the place where it matters.
5. **A few words**, one line, that go away when the action is done.

Pictures also work for young players, for players who read another language, and on small screens.

## Tips at the right moment

- **Just in time:** explain a feature when the player first needs it, for example fusing when they first own two equal pets. Everything
  that is not needed for the first loop waits.
- **Timed hint:** measure how long most testers need for a step, then show the hint shortly after that time and only once. If most press
  the button within 10 seconds, highlight it at 11.
- **Do not block:** a card never takes away control. Any key or tap closes it. Hide tips during action, races and result screens.
- **One at a time:** put tips in a queue. Two cards on top of each other teach nothing.
- **Say the right button.** Show the key, gamepad button or touch button that this player is using now, and switch when they switch.
- **Once per account:** save "onboarded" on the server. Offer a "?" button to see the help again. Never show the tutorial to someone
  who returns.

## Measure it

Log a one-time funnel from a **server** script, each step **after** the player has done it:

```lua
local AnalyticsService = game:GetService("AnalyticsService")

local STEPS = { "Joined", "FirstThrow", "FirstPet", "FirstUpgrade", "SecondLoop" }

local function logStep(player: Player, step: number)
	AnalyticsService:LogOnboardingFunnelStepEvent(player, step, STEPS[step])
end
```

Events arrive only from published games, not from Studio, and charts take about a day. Fix the step with the biggest loss first: make it
easier to find, shorter, or remove it. Then look at first session retention (who is still playing after 1, 3 and 5 minutes) and day 1
retention. With enough players, test two versions against each other with an experiment instead of guessing.

## Done when

Someone who has never seen the game finishes the loop on a phone without help or reading, nothing pops up over the action, returning
players see no tutorial, and the funnel shows every step.

## Sources

- Roblox Creator Docs: [Onboarding](https://create.roblox.com/docs/production/game-design/onboarding),
  [Onboarding techniques](https://create.roblox.com/docs/production/game-design/onboarding-techniques),
  [Funnel events](https://create.roblox.com/docs/production/analytics/funnel-events),
  [Discovery](https://create.roblox.com/docs/discovery)
- Rigged first minute and steps from the state: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
- Rules for non-blocking tips: the first-session guide of the open-source racing game
  [skyrally-public](https://github.com/retrospec13/skyrally-public) (MIT code)
