# Optimization playbook

## Measure with the right tool

| Question | Tool / signal |
| --- | --- |
| Which CPU work dominates this frame? | MicroProfiler, custom `debug.profilebegin`/`profileend` scopes |
| Are draw calls, triangles, or shadows high? | Render Stats overlay (`Shift+F2` debug stats) |
| Is memory leaking over a session? | Developer Console (`F9`) memory stats such as `LuaHeap`, `InstanceCount`, `PlaceScriptMemory`, physics/render memory |
| Is the server bottlenecked? | Server Heartbeat/CPU stats, server-side MicroProfiler, analytics |
| Is replication/network heavy? | Network stats, MicroProfiler `ProcessPackets` and send scopes, remote call counts |
| Are regions streaming correctly? | Network Stats overlay (`Shift+F3` live, `Shift+Ctrl+F3` Studio), cycle panels with `Shift+1` to the Streaming panel |
| Did the release help? | Platform analytics/monitoring, compared over the same period and scenario |

MicroProfiler scopes named in the docs:

- Script: `RunService.PreRender`, `RunService.PreSimulation`,
  `RunService.PostSimulation`, `RunService.Heartbeat`.
- Physics: `physicsStepped`, `worldStep`.
- Humanoid/animation: `stepHumanoid`, `stepAnimation`,
  `updateInvalidatedFastClusters` (instantiating/modifying avatars).
- Rendering: `Prepare and Perform`, lighting/shadow scopes, `UpdateView`, `RenderView`.
- Network: `ProcessPackets`, `Allocate Bandwidth and Run Senders`.

Scope names help you identify the bucket. Measure the baseline and the change on the
same device and scenario; an isolated microbenchmark is not proof of an end-to-end win.

## Script computation

- Expensive table work (deep clone, serialization, recursive traversal) on a large
  structure or every frame is a common cause. Do it once, cache, or chunk it.
- High-frequency `RunService` events (`PreAnimation`, `PreRender`, `PreSimulation`,
  `PostSimulation`, `Heartbeat`) run expensive code every frame if you attach it.
  Use events for changes; throttle or schedule infrequent work.
- Break a long synchronous task into frame-sized pieces with `task.wait()` so it does
  not stall a frame. For CPU-heavy work without DataModel access, consider
  multithreading/Parallel Luau.
- Native code generation can benefit certain server scripts. It is a targeted tool,
  not a substitute for removing unnecessary work.
- Cache services and repeated values; disconnect connections when no longer needed.
- In the MicroProfiler, a high script bucket under a `RunService` scope points to
  your callbacks. Add temporary profile scopes around suspicious functions.

## Memory and leaks

Memory can grow even when the frame rate is fine. On the server, a leak can
eventually crash the instance and disconnect everyone.

- The engine does not garbage-collect an event connection or values referenced by
  its callback while connected. Disconnect manually, destroy the owning instance or
  script, or use a cleanup object such as Trove.
- `Player` objects and character models are not automatically destroyed when a
  player leaves by default. Their connections and tables survive. Enable
  `Workspace.PlayerCharacterDestroyBehavior` if appropriate, or explicitly destroy
  after `PlayerRemoving`/`CharacterRemoving`; always delete your own player-keyed
  entries.
- Remove entries from per-player or per-object tables when no longer needed.
- Watch `LuaHeap`/`InstanceCount` growth across many join/leave cycles.
- Duplicated assets with different IDs, unused audio loaded at join, and high-pixel
  textures inflate client memory. A 1024×1024 texture uses four times the graphics
  memory of 512×512; compression on disk does not change that.
- More `ReplicatedStorage`/`ReplicatedFirst` content loads before the player can play;
  audit it regularly.

## Rendering

- **Draw calls** are the headline cost. Identical meshes with the same
  `MeshContent` and identical `TextureContent`/`SurfaceAppearance`/Material can be
  instanced into one draw call. Upload a mesh/texture once and duplicate it instead
  of importing a whole map as unique assets.
- Decals, textures, and particles do not batch well and add draw calls. Changes to
  `ParticleEmitter` properties can be especially costly.
- Lower triangle count as a secondary lever after draw calls. Set `RenderFidelity` to
  `Automatic` or `Performance` where detailed meshes do not need precise rendering.
- Avoid partial transparency layering; overlapping transparent surfaces cause
  overdraw. Prefer fully opaque or fully invisible where possible.
- Limit shadow-casting lights and `BasePart.CastShadow` on small/far or moving parts.
  Graphics quality already degrades shadows at lower levels; do not script around
  `SavedQualityLevel`.
- Use reusable assets/packages, texture atlases/trim sheets, and the same asset ID for
  repeats.
- Skinned MeshParts in a moving Model without a Humanoid can force spatial cluster
  rebuilds; sometimes adding a Humanoid to that moving model helps, but profile
  because it costs memory. Too many parts in one Model can also cause expensive
  rebuilds.
- SLIM level of detail (`Workspace.EnableSLIMAvatars`,
  `Model.LevelOfDetail = SLIM`) can keep distant models/avatars visible cheaply.
- Roblox's own example on a baseline device suggests staying below roughly 1,000 draw
  calls and 1,000,000 triangles there. That is a baseline-specific observation, not
  a universal limit; measure your target device.

## Humanoids and NPCs

- A Humanoid is powerful but expensive. Static NPCs can use an `AnimationController`
  with no Humanoid. Moving NPCs can use a custom controller plus `AnimationController`
  when the game does not need Humanoid behavior.
- Disable unused `HumanoidStateType`s with `SetStateEnabled`.
- Animate many NPCs on the client instead of the server; the engine saves simulation
  and replication work. Only animate nearby NPCs where possible.
- Pool respawning NPCs/characters instead of instantiating/modifying/destroying models
  with Humanoids or skinned parts every time.
- Cull/don't spawn NPCs when no player is near.
- Reduce avatar hierarchy changes and repeated scale/property changes during gameplay;
  they can rebuild FastClusters. For procedural animation, prefer
  `Motor6D.Transform` over modifying `JointInstance.C0`/`C1`; attach loose parts
  outside the avatar Model hierarchy if possible.

## Physics

- Anchor parts that do not need simulation.
- Use adaptive physics stepping rather than forcing a fixed high step rate.
- Reduce constraints/joints and self-collision within mechanisms.
- Mesh `CollisionFidelity`: `Box` is cheapest; `Default`/`Precise` cost more memory
  and CPU. Use Box for small anchored parts and custom invisible collision geometry
  for large complex meshes.
- If a part does not collide, touch, or need spatial queries, set `CanCollide`,
  `CanTouch`, and `CanQuery` to `false`; that can reduce memory even if it still has
  collision geometry.
- Network ownership: automatically assigned to a nearby client for unanchored parts,
  which improves responsiveness but means that client simulates them. Anchored parts
  stay server-owned. Use `SetNetworkOwner` deliberately for vehicles/mechanisms;
  forcing server ownership on everything can make physics jittery for clients.

## Networking and replication

- Do not replicate every-frame data that does not need it. Send changes, throttle
  rapid user input, and send only the changed fields.
- Avoid creating/destroying large instance trees at runtime; chunk them in pieces.
  Clean up animation editor metadata inside rigs before publishing; it can bloat
  every clone.
- Do not tween on the server. Tweened properties replicate every frame to every
  client, adding traffic and jitter. Tween locally where possible.
- Keep visual effects (explosions, spell blasts), first-person viewmodels, and
  cosmetic animations client-side; the server only needs the outcome/location.
- In MicroProfiler, `ProcessPackets` covers incoming packet processing (event calls,
  property changes); `Allocate Bandwidth and Run Senders` covers outgoing traffic.

## Streaming, assets, and load time

- Enable instance streaming for large worlds; it is enabled by default for new
  places and cannot be set by script. It streams `Workspace` parts/models in and out
  around the player, improving join time, memory, and frame rate.
- Use the defaults as a starting point: `StreamingMinRadius = 64`,
  `StreamingTargetRadius = 1024`, `ModelStreamingBehavior.Improved`,
  `StreamOutBehavior.Opportunistic`, and `StreamingIntegrityMode.PauseOutsideLoadedArea`
  are the docs' recommended starting settings. Keep target radius larger than min
  radius so there is a buffer.
- Avoid overusing `Persistent` models; they are never streamed out. Use
  `Atomic`/`PersistentPerPlayer`/replication foci only where gameplay needs them, and
  test scripts that access `Workspace` under streaming.
- Streamed-out instances are parented to `nil`, not destroyed. Local property changes
  may be lost when they return. Do not assume `ChildRemoved` means destroyed.
- Keep `ReplicatedStorage` and `ReplicatedFirst` lean. The client receives them
  before it can play. Put big unused models/audio in `ServerStorage` and replicate on
  demand.
- Preload only the loading screen, main menu, and spawn area assets with
  `ContentProvider:PreloadAsync`. Preloading the whole `Workspace` hurts join time.
- Defer nonessential startup: build hidden panels on first open, not at join, and
  spread necessary initialization across frames.
- `StreamingEnabled` is non-scriptable; set it in Studio before publishing.

## Verification checklist

- [ ] Baseline and after numbers on the same low-end target and scenario.
- [ ] Client FPS/frame time and server heartbeat both checked.
- [ ] Frame spikes checked, not just average FPS.
- [ ] Memory/instance count after at least several minutes and repeated joins.
- [ ] Join time and time-to-playable measured.
- [ ] High and low graphics quality levels both tested.
- [ ] Streaming debug view and scripts' handling of streamed-out instances tested.
- [ ] No shift of cost to the other side; no new visual/gameplay regressions.
