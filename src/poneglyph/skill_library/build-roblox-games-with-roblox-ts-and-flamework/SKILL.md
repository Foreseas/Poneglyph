---
name: build-roblox-games-with-roblox-ts-and-flamework
description: "use this when starting or working on a Roblox game written in TypeScript with roblox-ts and the Flamework framework (services, controllers, lifecycle events, dependency injection, Flamework networking), when Flamework services never start, or when compiled output does not appear in Studio (roblox-ts einrichten, Flamework Service startet nicht, TypeScript Roblox, ignite, kompilieren)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "roblox-ts docs (Quick Start, Setup Guide, Syncing with Rojo) and Flamework docs (Introduction, Installation, Ignition, Creating a Singleton, Lifecycle Events, Networking introduction and remote events) were opened; setup commands, prerequisites, out/ mapping, transformer config, addPaths/ignite, lifecycle semantics and networking caveats below were compared with those pages 2026-12-29: Rojo project-format (paths relative to the project file folder), roblox-ts syncing guide mapping out/server, Flamework installation and ignition, and both unreliable-event limits (900 in Flamework docs, 1000 in the Roblox reference) rechecked."
  not-checked: "nothing was installed or compiled, and code was not run in Roblox Studio; versions seen on npm: roblox-ts 3.0.0, @flamework/core 1.3.2"
  resources: "references/background.md"
  tags: "roblox, roblox-ts, flamework, typescript, framework, tooling"
  example-task: "Set up a new TypeScript Roblox project with Flamework and add a server service that runs on start."
---
# Build Roblox games with roblox-ts and Flamework

## When to use / not
- Projects that prefer TypeScript and Flamework's singletons, lifecycle events and networking.
- Not for plain Luau projects with Rojo.

## Steps
1. Prerequisites: NodeJS 18+, Rojo 7+ and a code editor.
2. Choose one setup path. **Template (new project):** `npx degit rbxts-flamework/template` followed by `npm i`; the manual steps below are then unnecessary. **Manual (existing roblox-ts project,** e.g. one created with `npm init roblox-ts` and the game template):
3. For the manual path only: install rbxts-transformer-flamework as a dev dependency and @flamework/core; enable experimentalDecorators, add the transformer to plugins, and add node_modules/@flamework to typeRoots; map node_modules/@flamework in default.project.json. Use a local roblox-ts install, not a global one.
4. Compile with npm run watch (or npx rbxtsc -w) and run rojo serve in another terminal; connect the Rojo plugin in Studio.
5. In `default.project.json`, every `$path` is resolved from the folder that contains the project file (Rojo project format), so compiled code is referenced with the out prefix, e.g. `"$path": "out/server"` (out is the default outDir). The roblox-ts guide words this as paths "relative to your outDir", but its own mapping writes `out/server`; follow that mapping. Default mapping: out/server to ServerScriptService.TS, out/shared to ReplicatedStorage.TS, out/client to StarterPlayer.StarterPlayerScripts.TS; include and node_modules/@rbxts must be visible to both sides.
6. Write @Service() classes for the server and @Controller() classes for the client. Lifecycle events are opt-in: add implements OnStart (or another lifecycle interface) to the class.
7. Before Flamework.ignite(), preload modules with Flamework.addPaths(...) for each folder of services, controllers or components that actually exists on that side; otherwise they are never registered.
8. Prefer OnStart over OnInit: OnStart calls run at the same time, while OnInit runs sequentially and a yielding or failing OnInit delays the others.
9. Flamework networking generates type guards for declared event types, but still add server-side game-rule checks (ownership, ranges, rate limits) as for plain remotes.

## Example
File `src/server/main.server.ts`:

```ts
import { Flamework } from "@flamework/core";

Flamework.addPaths("src/server/services");

Flamework.ignite();
```

File `src/server/services/RoundService.ts` (inside the preloaded folder):

```ts
import { Service, OnStart } from "@flamework/core";

@Service()
export class RoundService implements OnStart {
	onStart() {
		print("RoundService started");
	}
}
```

## Pitfalls
- Calling Flamework.ignite() without addPaths: services and controllers never load.
- Defining onStart without implements OnStart: lifecycle events are opt-in.
- Pointing Rojo $path at src instead of out: TypeScript files are not Roblox scripts.
- Using a global roblox-ts install with Flamework.
- Treating generated type guards as full validation; they check types, not game rules.
- Unreliable events: the Flamework networking docs mention 900 bytes, the Roblox UnreliableRemoteEvent reference says payloads larger than 1000 bytes are dropped. Plan with the stricter 900 bytes for the serialized message including overhead.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
