---
name: build-roblox-racing-games
description: "Build cars and races in Roblox: choose between physics and arcade driving, network ownership, drifting, checkpoints, laps, standings, recovery, bots, items and speed checks on the server. Use for racing, kart, driving, boat and flying games."
metadata:
  version: "1.0.0"
  tags: "roblox-racing, roblox, vehicles, cars, driving, karts, laps"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox kart racing game with drifting, laps, checkpoints, items and bots."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox racing games

Driving feel first. Drive a grey box round a grey track for a week, and only then build cars, shop and garage.

## Choose the driving model

| | Physical car | Arcade controller |
| --- | --- | --- |
| How | chassis, wheels on `CylindricalConstraint`, springs, motors | one invisible body moved by `LinearVelocity` and `AlignOrientation`, wheels only for show |
| Feels | heavy, believable, tips over | direct, controllable, drifts on command |
| For | open world, off-road, simulation | kart, racing with items, phones |
| Effort | tuning mass, springs, friction | writing ground contact, walls and jumps yourself |

For races with many players on phones, arcade is usually the better choice.

**Arcade basics:** four rays down from the wheels tell you ground and slope. Fewer than two contacts means flying: gravity, little steering. Turning becomes less with speed. When drifting, the body turns further into the bend than the
direction of travel; holding charges a boost, letting go releases it. Hits at a shallow angle slide along the wall, only steep ones cost much speed.

## Who simulates

The driver's client needs **network ownership**, otherwise steering lags. The server gives it when the player sits down and takes it back afterwards:

```lua
local Players = game:GetService("Players")

local seat: VehicleSeat = script.Parent

seat:GetPropertyChangedSignal("Occupant"):Connect(function()
	local humanoid = seat.Occupant
	local player = humanoid and Players:GetPlayerFromCharacter(humanoid.Parent)
	if player then
		seat:SetNetworkOwner(player)
	else
		seat:SetNetworkOwnershipAuto()
	end
end)
```

This also makes cheating possible. The server therefore checks each car's position: it may not travel farther than top speed × time plus a reserve for boosts and delay. On a violation put it back to the last valid place. Do not kick at once; bad
connections look similar.

## Laps

- Checkpoints as invisible areas in fixed order. The server counts the next only when the previous one was reached. Shortcuts and turning at the finish line then do not work.
- **Progress** = lap × length + distance along the track. That gives standings, distance bars and the position for bots.
- The server measures start and finish. Clients show the time but never report it.
- Warn when driving the wrong way, after about two seconds.

## Getting back

Falling off, water, turned over, stuck: fade out, then place the car at the last checkpoint, upright, facing the track, with two seconds of protection. Offer it automatically when somebody makes no progress for some seconds, plus a button.

## Bots and tension

- Fill empty places with bots that follow a line along the track with small sideways differences. They use the same boosts and items.
- **Rubber band:** bots behind the player get slightly faster, in front slightly slower. Keep it within narrow limits, or driving well becomes pointless.
- Items help those behind more than those in front. No item takes away more than about two seconds.

## Control and camera

Phone: automatic acceleration, steering left, drift and item right. Gamepad: analogue steering with a curve. Camera: follows softly, looks ahead in bends, wider field of view at speed. Speed is felt through field of view, wind, lines and near
objects, more than through studs per second.

## Test

Two clients with 200 ms delay, collision between two cars, leaving during the race, driver and passenger change places, finish in the same moment, a phone at 30 frames per second.

## Sources

- Arcade controller, ownership, corrections, bots: [skyrally-public](https://github.com/retrospec13/skyrally-public) (code MIT)
- Roblox Creator Docs: [Network ownership](https://create.roblox.com/docs/physics/network-ownership),
  [Mover constraints](https://create.roblox.com/docs/physics/mover-constraints)
