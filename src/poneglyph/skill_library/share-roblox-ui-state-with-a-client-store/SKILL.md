---
name: share-roblox-ui-state-with-a-client-store
description: "use this when a Roblox UI has several screens or widgets that must show the same data — keeping one client-side state store in a ModuleScript with a BindableEvent change signal, subscribing before loading the initial server state, ignoring stale updates, rendering widgets from the store and disconnecting them on removal (UI state, Zustandsverwaltung, Store, client state, coin counter, Münzanzeige)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: ui (on-screen UI lives on the client), scripting/module custom events, scripting/events/bindable (same side, tables copied), scripting/events/remote and client-server-boundary in creator-docs c8bbcdb."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; the server side that supplies revisions is not included"
  resources: "references/background.md"
  tags: "roblox, ui, ui-state, state-store, modulescript, bindableevent, screengui"
  example-task: "In a Roblox game, a shop screen, a HUD coin counter and an inventory grid must all update when the server sends a new coin balance."
---
# Share Roblox UI state with a client store

## When to use / not
- Use when several UI elements must show the same client data and should update together when it changes.
- Not for declarative UI frameworks such as React-lua or Fusion; this skill uses plain Luau.
- Not for laying out or scaling UI across screen sizes (see `scale-roblox-ui-across-phone-tablet-and-desktop`).
- Not for server-side game state, inventories or purchases (see `build-server-authoritative-roblox-inventory-and-shop`).
- Not for communication between server and client beyond receiving updates (see `choose-roblox-remotes-events-functions-unreliable`).
- Not for the basics of bindable events themselves (see `use-roblox-bindable-events-within-one-side`).
- Never treat UI state on the client as proof of ownership, currency or progress; the server validates every client request.

## Steps
1. **Know where UI lives:** on-screen UI objects and their code are stored and changed on the client. Keep UI state in client scripts or client-required `ModuleScript`s.
2. **Create one store per piece of shared state:** a `ModuleScript` holds the state and a `BindableEvent`; it exposes the event (`Store.Changed = bindableEvent.Event`) and setter functions that update the state and call `bindableEvent:Fire(newState)`. `BindableEvent`s communicate between scripts on the same side of the client-server boundary.
3. **Subscribe first, then load:** connect to the server's update `RemoteEvent` before requesting the current state (for example with a `RemoteFunction`), so no update falls into the gap.
4. **Drop stale data:** have the server send a rising revision number with every balance. The store accepts a value only if its revision is newer, so a late initial response cannot overwrite a fresher update. Bindable events copy tables they pass; handing consumers just a notification and letting them read `Store.get()` keeps them on the latest value.
5. **Render and clean up:** each widget subscribes to `Store.Changed`, draws the current state at once, and disconnects when it is destroyed.
6. **Keep authority on the server:** the UI may predict a visual change, but purchases, equips and rewards are decided by the server, which validates every piece of data sent by the client and rate-limits the request for the initial state.

## Pitfalls
- Copying the same value into several UI scripts and updating each one by hand.
- Using `BindableEvent`s to talk across the client-server boundary; they only work on the same side.
- Letting a client-side UI value decide rewards or purchases.
- Requesting the initial state without subscribing first, so an update sent in between is lost.

The full store, loader and widget are in the background.

Background, full code example and sources: [references/background.md](references/background.md).
