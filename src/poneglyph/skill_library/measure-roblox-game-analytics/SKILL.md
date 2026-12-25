---
name: measure-roblox-game-analytics
description: "Find out with Roblox analytics why players leave, do not return or do not buy, and what to change: read retention, session and bounce charts, log funnel, economy and custom events with AnalyticsService, and test changes with experiments and configs. Use for falling player numbers or before a big redesign."
metadata:
  version: "1.0.0"
  tags: "roblox-analytics, roblox, retention, funnels, experiments, metrics"
  requires: "code-reading, code-editing"
  example-task: "My Roblox game lost half its players this month. Find out why with the analytics."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Measure Roblox game analytics

Start with a question, not with a dashboard: "Where do new players stop?" is answerable. "How is the game doing?" is not.

## Which number points where

| What you see | Look at | Typical fix |
| --- | --- | --- |
| Few people click | play-through rate per thumbnail and icon | icon, thumbnail, title |
| Leave within 60 to 180 seconds | first play bounce, load time, crashes by device | faster start, clearer first action |
| Do not return the next day (D1) | onboarding funnel, first session length | core loop, first five minutes |
| Gone after a week (D7) | players per progression level | goals, variety, difficulty |
| Gone after a month (D30) | what players at the end do | updates, social systems |
| Many players, little income | shop funnel, share of payers | place and usefulness of offers |

Rule out technology first. Split by platform: if only low-end phones lose players, it is performance, not design.

**Compare correctly:** new players in cohorts by their first day, the same weekday, and the same source. Traffic from ads or a video behaves
differently from Home recommendations, and a flood of new visitors lowers retention for a while without the game getting worse.

## Log your own events

Only from the **server** and only in **published** games. Log after the action has succeeded.

```lua
local AnalyticsService = game:GetService("AnalyticsService")

-- 1. One-time path of new players
AnalyticsService:LogOnboardingFunnelStepEvent(player, 2, "FirstPet")

-- 2. Repeated path; one id per visit to the shop
AnalyticsService:LogFunnelStepEvent(player, "Shop", shopSessionId, 1, "Opened")

-- 3. Coins in and out: amount is always positive, then the balance afterwards
AnalyticsService:LogEconomyEvent(
	player,
	Enum.AnalyticsEconomyFlowType.Sink,
	"Coins",
	80,
	profile.coins,
	Enum.AnalyticsEconomyTransactionType.Shop.Name,
	"DoubleJump"
)

-- 4. Anything else
AnalyticsService:LogCustomEvent(player, "RoundFinished", secondsPlayed)
```

- **Few names, details in custom fields.** One event `PlantSeed` with the plant as a custom field, not `PlantCabbage`, `PlantTurnip` and so on. There are three fields, and
  event names are limited to 100.
- **Limit:** 120 + 20 × players requests per minute for the whole game. Add up frequent things (10 kills in one event).
- Check with **View Events** on the dashboard; charts take about 24 hours.
- Wrap the calls in one module, so that a failing event never stops the game.

## Test a change

1. **Hypothesis:** "If the first egg is free, more players reach step 3, and D1 rises."
2. **Config key** with the current value as control, read with `ConfigService:GetConfigForPlayerAsync(player)`.
3. **Experiment:** one variant against the control, 50/50, as many players as possible. It runs 14 to 60 days.
4. Look at the **minimum detectable effect** before starting. If the game is too small to see the difference, do not run it; watch five people play instead.
5. Decide after the planned time, not on the first good day. Stop early only when it does clear harm.

Without an experiment, a before-and-after comparison is weak evidence: weekends, holidays and other games change the numbers too. Say so.

## Report

One page: question, number with cohort and period, most likely cause, what else could explain it, one change, and the number that will show whether it worked.

## Sources

- Roblox Creator Docs: [Retention](https://create.roblox.com/docs/production/analytics/retention),
  [Engagement](https://create.roblox.com/docs/production/analytics/engagement),
  [Event types and limits](https://create.roblox.com/docs/production/analytics/event-types),
  [Funnel events](https://create.roblox.com/docs/production/analytics/funnel-events),
  [Custom events](https://create.roblox.com/docs/production/analytics/custom-events),
  [Experiments](https://create.roblox.com/docs/production/experiments), [Discovery](https://create.roblox.com/docs/discovery)
