# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [Scripting overview](https://create.roblox.com/docs/scripting)
- [Luau type checking](https://create.roblox.com/docs/luau/type-checking) and the
  linked [Luau typecheck reference](https://luau.org/typecheck)
- [Schedule code](https://create.roblox.com/docs/scripting/scheduler) for the task
  library and legacy scheduling methods
- [Performance optimization — improve](https://create.roblox.com/docs/performance-optimization/improve)
  for connection leaks, Player/character cleanup, event frequency, and microprofiler
  scopes
- [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
  for payload limitations
- [Securing the client-server boundary](https://create.roblox.com/docs/scripting/security/client-server-boundary)
  for `math.isfinite`, input validation, and rate limiting

Open-source code inspected on 2026-12-24:

- [thegamerbay/simple-roblox-game](https://github.com/thegamerbay/simple-roblox-game),
  `CoinManager.lua` and `ShopManager.lua` for `--!strict`, pure logic separated from
  Roblox effects, and Trove cleanup.
- [rumantic/roblox-obby-tutorial](https://github.com/rumantic/roblox-obby-tutorial),
  `src/worlds_server.lua` and README for server-owned state and client animation from
  `workspace:GetServerTimeNow()`.
- [Skekdog/Imperium](https://github.com/Skekdog/Imperium), `ProfileManager.luau` for
  typed profile access and release-on-leave cleanup.

Luau language evolution: use the Roblox Studio/Luau version of the target project as
the authority for syntax and library availability.
