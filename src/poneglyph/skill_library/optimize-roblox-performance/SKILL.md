---
name: optimize-roblox-performance
description: Diagnose and improve Roblox game performance across client frame rate, server heartbeat, memory, load time, rendering, physics, Luau, and replication. Use when a Roblox experience lags, uses too much memory, stutters, or loads slowly.
metadata:
  version: "1.0.0"
  tags: "roblox-performance, performance, optimization, microprofiler, memory, rendering, streaming"
  requires: "code-reading, code-editing, profiling-data"
  example-task: "Diagnose and fix a Roblox tycoon that drops to 20 FPS on phones."
  resources: "references/optimization-playbook.md, references/sources.md"
---

# Optimize Roblox performance

Roblox performance has several independent budgets: client render/CPU frame time,
server simulation/CPU heartbeat, network bandwidth and packet processing, memory on
both sides, and join/load time. Improving the wrong one wastes effort. Measure first,
name the dominant cost, change one thing, and re-measure the same scenario.

## Establish a baseline

Pick at least one representative low-end target device and a repeatable scenario
(for example spawn area, then walking through the busiest zone, then combat).
Record frame rate/frame time, server heartbeat or CPU, memory, network traffic, and
join time. Test outside Studio where possible: Studio runs server and client on one
machine, so its memory numbers are high and not representative of a phone.

Use Studio/Developer Console tooling: the MicroProfiler for frame-level CPU work,
Render Stats for draw calls/triangles, the debug summary for memory and instance
counts, the Network Stats overlay for streaming, and analytics to watch a change
after release. Roblox targets 60 FPS by default, which is a 16.67 ms frame budget;
a frame that takes 100 ms limits that frame to 10 FPS regardless of the rest.

## Choose the right bucket

- **Client frame rate low while server is healthy**: rendering, client scripts,
  physics on client-owned objects, or streaming stalls. Check Render Stats, render
  thread buckets, `RunService` callbacks, and the MicroProfiler.
- **Server heartbeat low or server CPU high**: server scripts, Humanoid simulation,
  physics, or replication processing. Check server MicroProfiler/developer stats and
  how many players/objects are active.
- **Memory grows over time**: leaked connections/tables, instances never destroyed,
  duplicated assets, audio/textures loaded eagerly, or no streaming/stream-out.
- **Join is slow**: `ReplicatedFirst`/`ReplicatedStorage` bloat, no streaming, too
  much preloading, or heavy startup scripts.
- **Lag spikes, not sustained low FPS**: large tasks on one frame, synchronous data
  loads, instance tree creation, or garbage-collection churn. Break work into chunks.

## Fix the highest-leverage cause

Make scripts event-driven: avoid per-frame loops over many objects, repeated service
lookups, repeated property reads, and deep clones/serialization on `Heartbeat`. Chunk
large work across frames with `task.wait`; use Parallel Luau for CPU-heavy work that
does not need the DataModel; enable native code generation where it helps server
scripts. Disconnect unused connections and clear player-keyed tables.

For rendering, reduce draw calls and overdraw before polygon count: reuse identical
meshes and textures, avoid unique assets per tile, cut unnecessary transparency,
particles, decals, shadows, and lights, and set RenderFidelity appropriately. For
Humanoids/NPCs, use an `AnimationController` when movement is unnecessary, disable
unused states, play NPC animations on clients, cull/pool distant or respawning NPCs.
For physics, anchor static parts, reduce constraints and collision fidelity, and
disable unused collision/touch/query flags. Enable instance streaming and keep
`ReplicatedStorage` lean. Reduce remote traffic and avoid server-side tweening of
high-frequency properties.

## Change and verify

Change one factor, then re-run the same scenario on the same baseline device and
check both client and server. A client optimization that shifts work to the server
is not automatically a win. Watch for regressions in visual quality, gameplay
behavior, and other platforms. Verify memory after several minutes and repeated
joins, not only at spawn. Report which numbers were measured and which were not.

Read [optimization playbook](references/optimization-playbook.md) for a diagnosis
table, MicroProfiler scope names, and specific rendering/physics/memory/load fixes
from the official guidance. Read [sources](references/sources.md) for the docs.
