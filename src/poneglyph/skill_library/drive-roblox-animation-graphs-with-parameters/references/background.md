# Drive Roblox animation graphs with parameters — Background

## Assets and loading
The editor stores nodes, connections and parameters in an `AnimationGraphDefinition`. Parameters may be set before or during playback; values set before the graph has loaded are applied once it is ready.

## Replication
- `Automatic`: one side owns the graph (owning client for players, server for NPCs). Several `SetParameter` calls in one frame are coalesced and the last one wins. Other clients see changes slightly late.
- `Server`: the server simulates every graph and replicates parameters and node state. The owning client's generated **RunClient** script enables prediction on the `Animator`.
- The generated `IsServerAuthority` attribute records which mode the scripts were made for. `PreviewInStudio` is not supported in `Server` mode.

## Selected limits
- Soft limit: 16 parameters per graph.
- Parameter names and string values: 50 characters each.

## Sources
- https://create.roblox.com/docs/animation/graph-editor
- https://create.roblox.com/docs/reference/engine/classes/AnimationTrack
