# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [Securing the client-server boundary](https://create.roblox.com/docs/scripting/security/client-server-boundary)
  — context/permission, type/structure/value validation, NaN, weapon targeting, rate limits
- [Raycasting](https://create.roblox.com/docs/workspace/raycasting) — direction length,
  15,000-stud maximum, `RaycastParams`
- [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
- [Scripting overview](https://create.roblox.com/docs/scripting) — Luau basics and task APIs
- [Performance optimization — improve](https://create.roblox.com/docs/performance-optimization/improve)
  — Humanoids, NPC pooling, client-side NPC animation, physics and rendering costs

Open-source examples inspected on 2026-12-24:

- [Skekdog/Imperium](https://github.com/Skekdog/Imperium):
  `src/ServerScriptService/Game/Imperium/Round.luau`,
  `src/ReplicatedStorage/Game/IsTradeValid.luau`, `ClientTypes.luau`,
  `src/ServerScriptService/Game/Imperium/TradeManager.luau`. README says the code is
  rough and an unfinished rework exists; use it as a structural example.
- [rumantic/roblox-obby-tutorial](https://github.com/rumantic/roblox-obby-tutorial):
  `src/worlds_server.lua`, `src/worlds_client.lua`, README
- [thegamerbay/simple-roblox-game](https://github.com/thegamerbay/simple-roblox-game):
  `src/ServerScriptService/Modules/ShopManager.lua`,
  `src/ServerScriptService/Modules/CoinManager.lua`, README

The docs are the source for API limits and validation layers. The open-source code
was used for observed patterns and trade-offs, not as a correctness proof.
