# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [Best practices for data stores](https://create.roblox.com/docs/cloud-services/data-stores/best-practices)
- [Implement player data and purchasing systems](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing)
  — retries, session locking, receipts, load/save policy, autosave jitter
- [Data store error codes and limits](https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits)
  — 50-character names, 4 MB value, metadata, throughput and queue limits
- [Data store right to be forgotten](https://create.roblox.com/docs/cloud-services/data-stores/right-to-be-forgotten)
- [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
  for payload type limits

Open-source code inspected on 2026-12-24:

- [Skekdog/Imperium](https://github.com/Skekdog/Imperium),
  `src/ServerScriptService/Shared/ProfileManager.luau` and bundled `ProfileService.luau`.
  README notes the code is rough and may be rewritten; treat the usage pattern as an
  example.
- [rumantic/roblox-obby-tutorial](https://github.com/rumantic/roblox-obby-tutorial),
  `src/worlds_server.lua` shows a simple progressive save that keeps a `loaded` flag
  and avoids saving when load failed or is unavailable in Studio.
- [thegamerbay/simple-roblox-game](https://github.com/thegamerbay/simple-roblox-game),
  README and `CoinManager.lua`; useful for a small DataStore starter, but its
  `SetAsync`/60-second autosave example is intentionally not session-locked.

The official player-data sample itself warns that it is reference code, not
battle-tested for a popular game. Test your own failure and multi-server paths.
