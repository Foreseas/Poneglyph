# Build Roblox games with roblox-ts and Flamework: background

## Notes
Lifecycle mapping: OnTick connects to RunService.Heartbeat (after physics), OnPhysics to RunService.Stepped (before physics), OnRender to RunService.RenderStepped (client only). loadOrder defaults to 1; lower loads earlier; dependency injection normally determines order. Flamework networking: create events with Networking.createEvent<ClientToServer, ServerToClient>(), export createServer()/createClient() in separate files so server config and type guards are not exposed to the client. roblox-ts works best with npm.

## Result format
A compiling project with tsconfig transformer config, Rojo mapping to out/, entry scripts that add paths and ignite, and services/controllers with explicit lifecycle interfaces.

## Failure cases
- No output from services: addPaths missing or wrong folder.
- Decorator errors: experimentalDecorators or transformer missing.
- Studio shows empty TS folders: compiler not running or Rojo pointing at the wrong folder.

## Sources
- roblox-ts, Quick Start: https://roblox-ts.com/docs/quick-start
- roblox-ts, Setup Guide: https://roblox-ts.com/docs/setup-guide
- roblox-ts, Syncing with Rojo: https://roblox-ts.com/docs/guides/syncing-with-rojo
- Flamework, Installation: https://flamework.fireboltofdeath.dev/docs/installation
- Flamework, Ignition: https://flamework.fireboltofdeath.dev/docs/guides/ignition
- Flamework, Creating a Singleton: https://flamework.fireboltofdeath.dev/docs/guides/creating-a-singleton
- Flamework, Lifecycle Events: https://flamework.fireboltofdeath.dev/docs/guides/lifecycle-events
- Flamework, Networking remote events: https://flamework.fireboltofdeath.dev/docs/additional-modules/networking/remote-events
- Roblox Engine API, UnreliableRemoteEvent: https://create.roblox.com/docs/reference/engine/classes/UnreliableRemoteEvent
- Rojo, Project Format: https://rojo.space/docs/v7/project-format/
