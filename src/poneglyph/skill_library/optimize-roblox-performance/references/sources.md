# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [Performance optimization overview](https://create.roblox.com/docs/performance-optimization)
  — frame rate, server heartbeat, memory, join time, target cycle
- [Design for performance](https://create.roblox.com/docs/performance-optimization/design)
  — low-end baseline, streaming, materials/duplication, transparency, scripting,
  ReplicatedStorage vs ServerStorage
- [Improve performance](https://create.roblox.com/docs/performance-optimization/improve)
  — script computation/memory, Humanoids, physics, rendering, networking, assets,
  streaming, load times, MicroProfiler scopes
- [Instance streaming](https://create.roblox.com/docs/workspace/streaming)
  — streaming properties, model modes, stream-out behavior, debug overlay
- [Network ownership](https://create.roblox.com/docs/physics/network-ownership)
- [Data store error codes and limits](https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits)

Specific figures such as "60 FPS = 16.67 ms", the 1,000 draw calls / 1,000,000
triangles baseline example, radius defaults, and streamed-instance behavior are from
the pages above. Device thresholds and recommended defaults can change; re-check the
current docs and measure your own target hardware.
