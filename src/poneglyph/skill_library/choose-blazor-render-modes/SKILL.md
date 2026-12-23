---
name: choose-blazor-render-modes
description: "Use this when building Blazor apps on .NET 8+ and choosing between static SSR, Interactive Server, Interactive WebAssembly and Auto. Covers prerendering running initialization twice, state persistence between prerender and interactive, render mode boundaries, component library compatibility, and auth state."
metadata:
  version: "1.0.1"
  tags: "blazor, render-modes, interactive-server, webassembly, prerendering, dotnet, ssr"
  example-task: "Our .NET 8 Blazor app loads data twice on page load and buttons do nothing on some pages. Pick render modes and fix initialization."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 14/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Choose blazor render modes

## Decision table

| Situation | Do |
| --- | --- |
| Content pages, forms with enhanced navigation | static SSR (no interactivity, cheapest) |
| Interactive, low latency to server, data access direct | InteractiveServer (SignalR circuit per user) |
| Offline-ish, scale-out without circuits | InteractiveWebAssembly (code runs in browser, needs APIs) |
| Data loaded twice | prerendering runs OnInitializedAsync on server then again interactive; use PersistentComponentState or disable prerender |

## Commands and code

```csharp
@rendermode InteractiveServer
@inject PersistentComponentState AppState
@code {
  Order[]? orders; PersistingComponentStateSubscription sub;
  protected override async Task OnInitializedAsync() {
    sub = AppState.RegisterOnPersisting(() => { AppState.PersistAsJson("orders", orders); return Task.CompletedTask; }); // register after loading; dispose sub in Dispose()
    if (!AppState.TryTakeFromJson("orders", out orders)) orders = await Api.GetOrdersAsync();
  }
}
// or: @rendermode @(new InteractiveServerRenderMode(prerender: false))
```

## Pitfalls

- A page without a render mode in a static SSR app has no interactivity; @onclick silently does nothing.
- .NET 10 adds a declarative [PersistentState] attribute; on .NET 8/9 use PersistentComponentState manually.
- Interactive components cannot receive non-serializable parameters (RenderFragment, delegates) across a render mode boundary.
- WebAssembly code is public; never put secrets or authorization logic only in the client.
