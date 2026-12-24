# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [Remote events and callbacks](https://create.roblox.com/docs/scripting/events/remote)
  — delivery guarantees, queues, argument limitations, throttling, `UnreliableRemoteEvent`
- [Securing the client-server boundary](https://create.roblox.com/docs/scripting/security/client-server-boundary)
  — validation layers, NaN, rate limiting, token bucket, prompt/click/drag detectors,
  network ownership, marketplace verification
- [Network ownership](https://create.roblox.com/docs/physics/network-ownership)
- [Instance streaming](https://create.roblox.com/docs/workspace/streaming)
- [Performance optimization — improve](https://create.roblox.com/docs/performance-optimization/improve)
  — excessive remote traffic, server-side tweening, effect placement, packet scopes

Open-source code inspected on 2026-12-24:

- [Skekdog/Imperium](https://github.com/Skekdog/Imperium),
  `src/ReplicatedStorage/Game/ClientServer`, `ServerClient`, `IsTradeValid.luau`,
  `Round.luau`
- [rumantic/roblox-obby-tutorial](https://github.com/rumantic/roblox-obby-tutorial),
  `src/worlds_server.lua`, `src/worlds_client.lua`
- [thegamerbay/simple-roblox-game](https://github.com/thegamerbay/simple-roblox-game),
  README and `CoinManager.lua`

The token-bucket shape is adapted from the official security docs. The docs describe
the sample `TokenBucket.new(capacity, windowSeconds)` as allowing bursts up to
capacity and refilling at `capacity / windowSeconds` tokens per second.
