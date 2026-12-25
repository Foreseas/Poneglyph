---
name: build-roblox-simulator-games
description: "Build a Roblox simulator, clicker, pet or \"steal and bring home\" game: one main number, zones as goals, training, eggs with fair odds, equipped pets, index, rebirth, server-side gains and big numbers. Use for incremental and collecting games. Not for tycoons with building plots only."
metadata:
  version: "1.0.0"
  tags: "roblox-simulator, roblox, incremental-game, pets, eggs, steal-game, rebirth"
  requires: "code-reading, code-editing"
  example-task: "Build a Roblox pet simulator where you train strength, open eggs and unlock new zones."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Build Roblox simulator games

A simulator lives on one growing number and the next place it opens. The danger is that clicking becomes work. The action itself needs charm, and each zone something new.

## The skeleton

1. **Active action** that earns: throw, run, hit, dig, steal.
2. **Bring it home:** place the pet, hang up the picture.
3. **Passive income** from what stands there, while the player goes out again.
4. **Spend** on strength (training, gear) and on income (better pets, more places).
5. **Get farther:** the next zone gives clearly more.

One round takes 10 to 60 seconds. Good additions are a small skill (timing meter, choosing a route) whose failure costs little, and **risk after the reward**: the loot is only yours at home, and a
guard is running behind you.

**One main number** opens everything: strength against "needs 500" at the gate, green or red. Whatever does not feed this number is cut. Show the number on the character too: bigger, faster, more arms.

## Big number, playable feeling

Numbers may explode, movement may not. Map the big number to speed or jump height with a logarithm and a limit:

```lua
local function walkSpeed(power: number): number
	return math.min(16 + math.log10(math.max(power, 1)) * 8, 80)
end
```

Show 1.23M instead of 1234567, with the same function everywhere. Luau numbers are exact up to about 9 × 10^15; beyond that small gains get lost, so plan for it or save big values as mantissa and exponent.

## The server calculates every gain

The client says "I am training", nothing else. The server checks the time since the last action, distance and zone, and calculates the gain from saved data.

```lua
local lastAction: { [Player]: number } = {}

local function onTrain(player: Player)
	local profile = Data.get(player) -- your data module; nil until loaded
	if not profile then
		return
	end
	local now = os.clock()
	if now - (lastAction[player] or 0) < Config.TrainCooldown * 0.9 then
		return -- a little tolerance for network jitter
	end
	lastAction[player] = now
	profile.power += Formulas.gain(profile, Zones.at(player))
end
```

Pack many small gains into one message or attribute instead of sending each click. Clean the table in `PlayerRemoving`.

## Eggs and rarity

- Roll on the server with one weight table, which the display also uses. Weights add up to 100 %; a test checks it.
- Show the chances before opening. If eggs or the currency for them can be bought with Robux, that is mandatory, and `PolicyService` decides who may buy.
- Guarantee something good after a dry spell, and show the counter ("Epic or better in 3").
- Roll several properties (kind, size, mutation). Old zones then stay interesting.
- Check free space in the inventory **before** taking money.

## Pets

- The server saves pets as entries with an id, not as models: `{ id, species, size, mutation, equipped }`.
- Draw following pets on each client from replicated data. Hundreds of unanchored server models with humanoids ruin the frame rate.
- The bonus counts on the server from equipped pets only; check the limit there.
- Offer "equip best", lock favourites, and ask before deleting something rare.

## Collection and rebirth

- **Index:** each first find pays out, a complete set gives a lasting bonus. Show missing ones as silhouettes.
- **Rebirth** only if the number would otherwise reach its end. Show "you get / you keep", make the second run much faster and open something new. Many successful games do without it.

## Order of building

Action with good feeling, server gain and saving, first gate, home base with income, second zone, eggs, index, then shop, dailies and events. Playtest after each step.

## Done when

The first reward arrives within a minute and cannot fail, the next gate is always visible, an auto-clicker gains nothing over a fast player, chances add up, and leaving during an egg opening loses nothing.

## Sources

- Open projects: [throw-treats-tame-pets](https://github.com/Ar7ti/throw-treats-tame-pets) (MIT; throws, pets, receipts),
  [power-punch-simulator](https://github.com/LILRINO71/power-punch-simulator) (MIT; cooldown and server gains),
  [GrowABrainrot](https://github.com/Holmes-99/GrowABrainrot) (MIT)
- Loop and gates in 16 successful games: [roblox-game-boilerplate](https://github.com/frrazer/roblox-game-boilerplate) (public domain)
- Roblox Creator Docs: [Paid random items](https://create.roblox.com/docs/production/monetization/paid-random-items)
