---
name: design-roblox-quests-and-season-passes
description: "Design and build quests, daily rewards, login streaks, achievements and season passes for a Roblox game: goals at three distances, fair difficulty, free and premium track, claiming, catch-up, server-side progress and safe daily resets. Use when players finish a session without a reason to come back."
metadata:
  version: "1.0.0"
  tags: "roblox-quests, roblox, season-pass, battle-pass, daily-rewards, daily-quests, achievements"
  requires: "code-reading, code-editing"
  example-task: "Add daily quests and a 30-day season pass to my Roblox game."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Design Roblox quests and season passes

Quests point at the core loop, they do not replace it. If nobody would do the task without the reward, change the task.

## Which system for which goal

| System | Goal | Length |
| --- | --- | --- |
| Tutorial quest | teach one feature by doing it | minutes |
| Daily quests | a reason to play today | done in one normal session |
| Weekly quests | something bigger for regulars | several sessions |
| Achievements / badges | pride, long goals | weeks to months |
| Season pass | a theme with an end date | about a month |
| Login streak | a small gift for coming back | seconds |

## Quest design

A quest is **objective + amount + reward**. Then check:

- **Variety:** at least three kinds (collect, explore, compete, help, decorate). Never two of the same kind on one day.
- **Mixed difficulty:** one easy, one medium, one hard. The easy one is nearly done by playing normally.
- **Fair:** no quest may need Robux, a certain other player, or an area the player has not unlocked.
- **Time:** all dailies together take clearly less than a normal session, so that time for free play remains.
- **Reward:** small and useful. Dailies are a steady source of currency, so include them in the economy.

## Season pass

Good starting values: **one month, about ten tiers**, then at least a week without a season.

- Everyone is on the free track automatically. The premium track adds rewards and some extra missions.
- Buying premium in the middle of the season unlocks all premium rewards of the tiers already reached.
- Show the last reward as a real model in the world, not only as an icon.
- Let players **claim** rewards with a button and mark unclaimed ones. Give out what is still unclaimed when the season ends.
- Help latecomers, for example with double XP in the last week.
- Always show the time left and the XP to the next tier.

Roblox offers ready feature packages for missions and season passes. Look at them before building your own.

## Build it safely

1. **Definitions in one shared module**, with a stable id for every quest. Never reuse an id.
2. **Progress only on the server.** Quests listen to things that have happened there (`PetHatched`, `RoundWon`). No remote says "quest progress +1";
   the only client request is "claim quest X".
3. **Claim exactly once:** check finished and not claimed, set `claimed`, then give the reward, without a yield in between.
4. **Days by UTC number**, not by the player's clock:

```lua
local DAY = 86400

local function today(): number
	return math.floor(os.time() / DAY) -- the same on every server
end

-- profile.streak = { lastDay = number, count = number }
local function claimDaily(streak): number?
	local day = today()
	if streak.lastDay == day then
		return nil -- already claimed
	end
	streak.count = if streak.lastDay == day - 1 then streak.count + 1 else 1
	streak.lastDay = day
	return streak.count
end
```

5. **Same quests for everyone:** choose the day's quests with `Random.new(today())`. All servers agree without talking to each other, and friends can play
   them together.
6. **Players who are online at midnight:** check the day again on every event and claim, not only on join.
7. **Season change:** save the season id with the progress. If it differs on load, first pay out unclaimed rewards of the old season, then reset.

Consider a forgiving streak, for example one missed day per week. A lost long streak is a common reason to quit.

## Test

Claim twice quickly, claim while leaving, play across midnight, come back after 1, 2 and 40 days, buy premium at tier 7, load a profile from the last season.
Nothing may be lost or paid twice.

## Sources

- Roblox Creator Docs: [Quest design](https://create.roblox.com/docs/production/game-design/introduction-to-quest-design),
  [Season pass design](https://create.roblox.com/docs/production/game-design/season-pass-design),
  [Missions package](https://create.roblox.com/docs/resources/feature-packages/missions),
  [Season passes package](https://create.roblox.com/docs/resources/feature-packages/season-passes)
- Server-side streak claims: [roblox-streak-rewards](https://github.com/kensondev/roblox-streak-rewards) (MIT)
