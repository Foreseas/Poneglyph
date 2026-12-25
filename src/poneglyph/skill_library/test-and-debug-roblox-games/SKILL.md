---
name: test-and-debug-roblox-games
description: "Find bugs in Roblox games and test before release: client or server, output and developer console, breakpoints, several clients, delay and packet loss, phones, automatic tests of pure modules, error reports of live servers. Use for \"works in Studio but not online\", errors with several players and release checks."
metadata:
  version: "1.0.0"
  tags: "roblox-testing, roblox, debugging, studio, playtest, error-report, network-simulator"
  requires: "code-reading, code-editing"
  example-task: "Something in my Roblox game only breaks with several players. Find and fix it."
  basis: "Roblox Creator Docs (state of 2026-12-24) and the open-source games named under Sources"
  not-checked: "code samples were not run in Roblox Studio"
---

# Test and debug Roblox games

## First question: which side?

Everything exists twice in a test: client and server. Switch between them in Studio while playing. Something visible on the client but missing on the server was created locally. The other way round, it was not replicated or not streamed in.

| Symptom | Usual cause |
| --- | --- |
| Works in Studio, not online | loading takes longer: missing `WaitForChild`, streaming, no published ids, data stores or HTTP not allowed |
| Only with several players | one shared variable instead of a table per player, wrong `LocalPlayer`, a race while joining |
| Only the first time or after dying | connected to the old character, interface reset (`ResetOnSpawn`) |
| Only on phones | too little memory, covered buttons, mouse events |
| Gets slower over time | connections and instances are never removed |
| Nothing happens, no error | script in a place where it does not run, `Enabled` off, `RunContext`, endless `WaitForChild` |
| Sometimes | order of events, two things at the same time, network delay |

## Procedure

1. **Reproduce** with as few steps as possible and write them down. Without this you only guess.
2. **Read the first error,** not the last. The top line in the output names script and line; later ones are consequences.
3. **One hypothesis, one test.** A print with values and the side, or a breakpoint. Do not change three things at once.
4. **Fix the cause.** An additional `task.wait(1)` or `pcall` that hides the error is not a repair.
5. **Check with the steps from 1,** also with two players, and search for the same pattern in other places.

```lua
local RunService = game:GetService("RunService")
local SIDE = if RunService:IsServer() then "server" else "client"

local function trace(label: string, ...: any)
	if RunService:IsStudio() then
		print(string.format("[%s %.2f] %s", SIDE, os.clock(), label), ...)
	end
end
```

## Tools

- **Server & Clients** in the test menu: up to eight clients on your computer. For everything about remotes, rounds, trading and ownership.
- **Network Simulator:** delay, jitter, loss for both directions. Try with 150 ms at least.
- **Device Simulator** and **Controller Emulator** for sizes and controls; memory and speed only on real devices.
- **Team Test** for several people at the same time.
- **Developer Console** (F9) in the live game: client and server output, memory, network, script performance.
- **MicroProfiler** for single slow frames.
- **Error report** in the Creator Dashboard: which error, how often, since which version, on which devices. Look at it after each release.

## Automatic tests

Prices, drop chances, damage, level curves, quest progress and round decisions belong in ModuleScripts without services and instances. These can be tested in seconds, in Studio or outside with a Luau runtime:

```lua
local function check(name: string, actual: any, expected: any)
	assert(actual == expected, string.format("%s: expected %s, got %s", name, tostring(expected), tostring(actual)))
end

check("first level is free", Formulas.cost(0), 0)
check("draw when both die", Round.decide({}), "Draw")

local sum = 0
for _, egg in Eggs.Basic do
	sum += egg.chance
end
assert(math.abs(sum - 1) < 1e-6, "egg chances must add up to 1")
```

Every repaired bug gets such a test, if it can be tested. Studio also has services for scripted tests: `StudioTestService` (several clients), `StudioDeviceSimulatorService`, and `VirtualInput` for real clicks.

**Do not trust a good number alone.** Take a picture from the same moment: in one project "60 FPS" was measured while the window drew no world. After each new area, test the old systems there too: noise, markers, map, value of loot, number of enemies.

**Test commands** help more than anything: give coins, jump to a level, end the round, set the clock. Only in Studio or for listed ids, checked on the server.

## Before each release

- [ ] New player and old save both play ten minutes
- [ ] Two clients: join in the middle, leave in the middle, rejoin at once
- [ ] Purchase, trade, claim twice quickly
- [ ] Phone: start time, buttons, temperature after 15 minutes
- [ ] 150 ms delay
- [ ] Output without errors, instances constant after three rounds
- [ ] Forged remote calls: wrong type, negative, NaN, huge, too often
- [ ] Way back known: version history or config switch

## Sources

- Roblox Creator Docs: [Studio testing modes](https://create.roblox.com/docs/studio/testing-modes),
  [Network Simulator](https://create.roblox.com/docs/studio/network-simulator), [Debugging](https://create.roblox.com/docs/studio/debugging),
  [Developer Console](https://create.roblox.com/docs/studio/developer-console)
- Measurements and new areas: real cases in `lessons-from-a-roblox-co-op-shooter`
- Rules in modules without Roblox objects, tested outside Studio: [skyrally-public](https://github.com/retrospec13/skyrally-public) (code MIT)
