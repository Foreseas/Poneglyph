---
name: build-roblox-sports-games
description: "Build a Roblox ball sports game: who simulates the ball, possession as a state on the server, kicks, passes and shots as requests with power and direction, goals and out-of-bounds, positions and stamina, a goalkeeper, match flow with halves and overtime, and making the ball feel right with network delay. Use for football, basketball, volleyball, hockey and other team ball games."
metadata:
  version: "1.0.0"
  tags: "roblox-sports, roblox, ball-physics, football-game, basketball, possession, network-ownership, match"
  requires: "code-reading, code-editing"
  example-task: "Build a 5 versus 5 football game in Roblox where the ball does not lag and goals are counted correctly."
  basis: "Roblox Creator Docs (state of 2026-12-31) and general game development practice"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox sports games

A sports game is a fight over one object. Every problem of the genre is the same problem: many clients with different delay all want to touch the same ball at the same moment, and all of them must agree where it is.

**Which sport, and how serious?** The sport, team size, field, rules, match length and how arcade or how strict the game is come from the person. The words below are mostly football words; for another sport, translate them (a kick becomes a throw or a hit, a goal a basket or a point). Stamina, positions, a keeper, ranked play and progression are options: add the ones the request names. Speeds and ranges in the code are example values to tune on the real field; say which ones you set.

## Who owns the ball

| Model | How | Feels | Risk |
| --- | --- | --- | --- |
| Server owns it | `ball:SetNetworkOwner(nil)`; all touches are requests | the same for everybody, slightly late for the kicker | delay between input and ball movement |
| Carrier's client owns it | ownership given to the player in possession | instant for the carrier | that client can cheat; hand-over causes jumps |
| Server authority with prediction | the server simulates, clients predict and correct | instant and fair | newer system with its own limits; read the docs first |

For a competitive game start with the server-owned ball and hide the delay (see below). Use carrier ownership only for casual games.

## Possession is a state

Do not let a free physical ball bounce between feet. Split the ball's life into states on the server:

- **Free:** a physical part, simulated by the server.
- **Held or dribbled:** attached to a player. The ball is not simulated; it follows the carrier (welded for a held ball, or placed in front of the feet each frame for dribbling).
- **In flight:** after a pass or shot: physical again, with a starting velocity set by the server.

```lua
-- Server
-- Example tuning values: set them for the sport, the ball and the size of the field.
local PICKUP_RANGE = 5 -- studs
local KICK_COOLDOWN = 0.4 -- seconds
local MIN_SPEED, MAX_SPEED = 30, 100 -- forward speed, no charge to full charge
local MIN_LIFT, MAX_LIFT = 10, 35 -- upward speed, no charge to full charge

local state = { carrier = nil :: Player?, lastTouch = nil :: Player?, lastKick = 0 }

local function tryPickup(player: Player, ball: BasePart)
	if state.carrier or os.clock() - state.lastKick < KICK_COOLDOWN then
		return
	end
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if root and (root.Position - ball.Position).Magnitude <= PICKUP_RANGE then
		state.carrier = player
		state.lastTouch = player
		ball.AssemblyLinearVelocity = Vector3.zero
		-- attach the ball to the carrier here
	end
end

local function kick(player: Player, ball: BasePart, direction: Vector3, power: number)
	if state.carrier ~= player or direction.Magnitude < 0.1 then
		return
	end
	power = math.clamp(power, 0, 1)
	state.carrier = nil
	state.lastKick = os.clock()
	-- detach here, then:
	local flat = Vector3.new(direction.X, 0, direction.Z).Unit
	local speed = MIN_SPEED + (MAX_SPEED - MIN_SPEED) * power
	local lift = MIN_LIFT + (MAX_LIFT - MIN_LIFT) * power
	ball.AssemblyLinearVelocity = flat * speed + Vector3.new(0, lift, 0)
end
```

- The client sends direction and charge; the server clamps both and derives speed from its own table for the player's stats.
- Tackles and steals are requests too: range check, a cooldown, a chance or a timing window, and a short stun for the loser so that the ball does not flip back and forth.
- Remember the last touch for scores, assists and restarts.

## Hiding the delay

- The kicker's client plays the kick animation and sound at once and may show a short predicted ball flight, then blends to the real ball when the server's ball arrives.
- Clients smooth the server ball between updates.
- Keep the ball's speed in a range where a tenth of a second of delay is a small distance. Very fast balls magnify every problem.
- Generous pickup ranges feel fairer than exact ones.

## The ball itself

- A sphere part with `CustomPhysicalProperties` for bounce and friction; tune `Elasticity` until it feels like the sport.
- Collision groups: the ball collides with the field and goals, and with players only if the sport wants bodies to block it.
- Curve and spin as a small sideways force while in flight are enough; real spin physics is not needed.
- Stuck balls happen. If the ball has been nearly still in an unreachable place for some seconds, or has left the field bounds, reset it.

## Rules

Take the rules from the sport and from how strict the game should be. Arcade games mostly keep the first two.

- **Score:** a zone check on the server each step (is the ball centre inside the goal or basket volume), not `Touched`. Then freeze play, celebrate, reset positions, restart.
- **Out:** the same check against the field bounds; give the ball to the other team at the border.
- **Fouls** are hard to judge by code. Most Roblox sports games leave them out or keep only simple ones, such as a cooldown on tackles from behind.
- **Offside** and similar rules need careful position logic; add them only for simulation-style games and show the line.

## Players

Parts to choose from:

- **Stamina** for sprinting keeps positions meaningful.
- **Positions** by choice at the start, with spawn spots per position. Stats per position or per build (speed, shot power, tackle) give progression.
- **Keeper,** where the sport has one: a player with a dive ability and a larger pickup range in their area, or an NPC that moves along the goal line towards the predicted crossing point and has a reaction delay so that it can be beaten.
- **Passing help:** aim assistance towards the team mate nearest to the input direction makes play on phones and gamepads possible.
- Controls, for example: move, sprint, pass, shoot (hold to charge), tackle, switch or call. Few buttons, large, on the right thumb.

## Match flow

A usual flow: lobby → teams and positions → start → periods on a server clock → a tie-break on a draw → results → back to lobby. Periods and tie-break follow the sport. Handle leavers: fill with a late joiner or a bot, or shrink the other team's advantage; a match with uneven teams is no fun for anybody. Parties stay on one team.

Short matches fit the platform; 4 to 8 minutes is a range to start from. Ranked modes need their own servers through matchmaking and should not start with uneven teams.

## Progression

If the person wants progression, cosmetics come first: kits, ball trails, celebrations, emotes. Skill styles or moves that are earned or rolled are common in the genre; keep paid power small in a competitive game, and follow the rules for paid random items if styles come from spins.

## Test

Two clients with 200 ms simulated delay fighting for the ball, a pass during a tackle, a score in the last second, the carrier leaving the game, the ball driven into a corner, and every player around the ball.

## Sources

- Roblox Creator Docs: [Network ownership, movement validation, and physics](https://create.roblox.com/docs/scripting/security/network-ownership),
  [BasePart](https://create.roblox.com/docs/reference/engine/classes/BasePart) (SetNetworkOwner, AssemblyLinearVelocity, CustomPhysicalProperties),
  [Collisions](https://create.roblox.com/docs/workspace/collisions),
  [Matchmaking](https://create.roblox.com/docs/matchmaking),
  [Rewarded Video Playbook: Sports](https://create.roblox.com/docs/production/promotion/rewarded-video-playbooks/sports)
