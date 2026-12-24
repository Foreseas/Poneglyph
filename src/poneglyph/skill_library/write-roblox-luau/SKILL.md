---
name: write-roblox-luau
description: Write idiomatic, typed Luau for Roblox scripts, ModuleScripts, services, and client controllers using modern task scheduling, safe instance access, and clean connection lifecycles. Use when implementing or reviewing Luau code, adding types to a Roblox project, or fixing script errors and leaks.
metadata:
  version: "1.0.0"
  tags: "luau, roblox, scripting, types, task, luau-performance"
  requires: "code-reading, code-editing"
  example-task: "Write a strictly typed Luau service module that loads player data and cleans up connections."
  resources: "references/idioms-and-lifecycles.md, references/sources.md"
---

# Write Roblox Luau

Luau is a gradual, typed superset of Lua 5.1 with Roblox libraries and additional
language features. Write code that makes the server/client boundary, nil cases, and
cleanup obligations visible. Prefer clear module boundaries and typed APIs over clever
metaprogramming.

## Use the type system where it pays

Put `--!strict` at the top of new or well-understood files. For a legacy file, use
`--!nonstrict` while adding annotations rather than leaving everything unchecked.
Define aliases for records and exported types for module boundaries; annotate public
function parameters and returns. Avoid filling code with `:: any` casts; narrow with
a local variable and an early return instead.

Use `nil` to mean absence and handle it explicitly. `if not character then return end`
on a local narrows the type for the rest of the block. Optional fields and unions
(`number?`, `"idle" | "active"`) are clearer than magic sentinel values. Treat `any`
at a remote or data boundary as untrusted input and validate it before use.

## Prefer modern Luau and task APIs

Use `task.wait`, `task.spawn`, `task.defer`, `task.delay`, and `task.cancel` instead of
legacy `wait`, `spawn`, and `delay`. Remember that `task.spawn` resumes its function
immediately through the scheduler, while `task.defer` waits until the current resume
point finishes; neither is a substitute for checking error cases. `task.wait` yields
the current thread and should not be used for busy-wait polling when an event exists.

Use generalized iteration, string interpolation, `+=` and `//` where the project's
Luau version supports them, and `table.clone`/`table.freeze` for defensive copies and
constants. Use `Random.new()` rather than global `math.random` for independent
streams, especially for server-authoritative rewards.

For time, use `time()` for monotonic gameplay intervals, `DateTime` for calendar
timestamps, and `workspace:GetServerTimeNow()` when client and server must agree on
the same clock. Do not use wall-clock or frame counts to prove correctness when a
monotonic clock is available.

## Own every connection and temporary object

An active connection keeps its callback and referenced values alive. `Player` and
character instances are not automatically destroyed when a player leaves, so
connections to them and tables keyed by them can leak for the life of the server.
For each connection, decide who disconnects it:

- short-lived request or character logic: disconnect on completion or
  `CharacterRemoving`;
- player-scoped services: disconnect and clear tables on `PlayerRemoving`;
- UI: disconnect when the screen is destroyed or its controller stops;
- long-lived services: keep one connection and reuse it.

Use a small cleanup abstraction (a Trove/Janitor-style object or your own list of
cleanup functions) when several resources share a lifetime. Do not add a dependency
for its own sake. On shutdown, release data and other resources in `BindToClose`.

## Access instances safely

Fetch services once near the top of a module. Use `WaitForChild` at a defined
startup point for replicated instances that may not exist yet, then keep the
reference; do not call it inside every frame or every remote event. Prefer typed
`FindFirstChild`/`FindFirstChildOfClass` plus an explicit nil check for optional
objects. Direct indexing (`folder.Child`) is fine only when the hierarchy is fixed
and already ready.

## Handle failure at boundaries

Wrap API calls that can fail, such as DataStore and other web requests, in `pcall`.
Return a documented result (`value`, or `nil, message`) and log unexpected failures
with enough context. Do not silently turn every error into `nil`; a caller must be
able to distinguish "not found" from "backend failed". Errors on one player's
session should not stop all other players' handlers. Validate before mutating and
commit once.

## Keep hot paths boring

Write event-driven code first. On `RunService`, do only what genuinely needs that
frequency, and cache values instead of re-reading them each frame. Break a long task
into frame-sized pieces with `task.wait()` when it would block a frame, or use
Parallel Luau for CPU-heavy work that does not need the DataModel. Measure with the
MicroProfiler before optimizing arithmetic; memory leaks and unnecessary per-frame
work usually dominate.

## Verify

Run the project's linter and type checker (for example Selene and Roblox Studio's
Script Analysis). Search the diff for `wait(`, `spawn(`, unguarded remote arguments,
unbounded string/table operations, and per-frame lookups. Playtest join, respawn,
leave, and shutdown paths, watching the Developer Console and memory/instance counts
over repeated joins. A script that runs once on the happy path is not yet verified.

Read [idioms and lifecycles](references/idioms-and-lifecycles.md) for concrete type,
task, class, and cleanup examples. Read [sources](references/sources.md) for the
official pages behind these rules.
