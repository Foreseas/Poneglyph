---
name: network-roblox-clients
description: Design server-authoritative Roblox networking with RemoteEvents, RemoteFunctions, unreliable events, compact state replication, input validation, and rate limiting. Use when syncing gameplay state, handling client input, or protecting Roblox remotes from exploiters and lag.
metadata:
  version: "1.0.0"
  tags: "roblox-networking, remotes, security, replication, client-server, validation"
  requires: "code-reading, code-editing"
  example-task: "Make a Roblox combat ability server-authoritative without making it feel laggy."
  resources: "references/remote-patterns.md, references/sources.md"
---

# Network Roblox clients

Every client can send anything to the server. Every remote call can be late, duplicated,
reordered across remote types, or spammed. Design networking around one rule: the
server owns outcomes; clients send small, validated intent and receive state they can
present quickly.

## Choose the message shape

- **RemoteEvent** for one-way messages. Delivery is reliable and ordered per direction
  across all `RemoteEvent` instances, so use it for requests and state changes that
  must arrive.
- **RemoteFunction** only when the caller truly needs a return value and yielding is
  acceptable. It is reliable, but a slow or broken callback blocks the caller. Avoid
  server-to-client invocation: a client error, disconnect, or missing return can hang
  the server. Prefer an event plus a response event/ID when you need round trips.
- **UnreliableRemoteEvent** for high-frequency, noncritical streams such as aim
  vectors, cosmetic motion, or voice-like updates. It guarantees neither order nor
  delivery, drops payloads over 1,000 bytes, and drops excess events instead of
  queuing them. Include a sequence number or timestamp and ignore stale messages.

Do not depend on relative ordering between a `RemoteEvent` and a `RemoteFunction`:
the docs do not guarantee it. If messages must be ordered, use one remote type and
carry a sequence number.

## Define contracts, not ad-hoc payloads

Keep remotes in a named folder or module with one explicit contract per action. Send
primitive DTOs (numbers, strings, booleans, arrays, plain dictionaries), preferably
IDs rather than instance references. Functions do not cross, metatables are lost,
tables are copied, non-string keys become strings, mixed numeric/string-key tables
are unreliable, `nil` values should be omitted, and non-replicated instances arrive as
`nil`.

For client-to-server actions, include the action arguments and, where retries or
duplicates matter, a request ID. The server should look up the player from the
callback's first `player` parameter, never from a payload. For server-to-client
updates, send the minimum changed fields, not the whole inventory. Replicate state on
change or at a bounded rate, not every frame.

## Validate at every layer

At the top of each server handler, reject the message unless all of these pass:

1. **Context/permission**: the player is in the right state (alive, in the shop area,
   owns the tool, on the right round team).
2. **Type and structure**: `typeof` matches, no unexpected keys, table sizes and string
   lengths are bounded, every numeric value is finite (`math.isfinite`). `NaN` passes
   ordinary range checks because comparisons with it are false.
3. **Value and distance**: quantities are positive integers where required, item IDs
   exist, targets are alive/enemies/in range, the claimed shot is near the character
   within a latency tolerance, and static geometry is not blocking it.
4. **Rate/cooldown**: the player has not exceeded a per-action limit, cooldown, or
   resource budget.

Return early on failure and change nothing. Never use a client-supplied instance path
or string to delete arbitrary server objects, dynamically require code, or load
arbitrary assets without an allowlist. Validate against server-side definitions.

## Rate-limit on the server

Use a token bucket or equivalent per player and per action (or group). It permits a
short burst and refills at a steady rate. Client-side rate limits improve feel but
are not enforcement. Clean up the limiter's per-player entries on `PlayerRemoving`.
Use the same discipline for `ProximityPrompt`, `ClickDetector`, and `DragDetector`
events because they are also client-triggerable; only `Triggered` on a prompt has a
server distance check.

## Make it feel responsive

Predict only presentation and low-risk local motion. Play the swing animation, sound,
muzzle flash, or camera kick immediately; let the server decide damage, rewards, and
ammo. Reconcile when authoritative state arrives. Avoid client-side authority over
currency, inventory, hit points, or cooldown timers.

Keep heavy or hidden objects out of replicated containers. Create visual effects on
clients, tween locally, and clean up animation metadata so it does not replicate on
every clone. For physics-controlled objects, decide network ownership deliberately:
clients get responsive simulation for things they own, while critical objects may be
anchored or server-owned. Enabling instance streaming changes what the client's
`Workspace` contains; server code can keep authoritative state regardless, and client
scripts must wait for or request streamed content.

## Verify

In Studio, use two clients and simulate latency/packet loss. Send wrong types, `nil`,
`NaN`, huge strings, spoofed instance paths, rapid bursts, and duplicates. Check that
server state changes once and only for valid input. Watch the MicroProfiler packet/
remote scopes and bandwidth; look for per-frame remotes, whole-inventory sends, and
server-side tweens. Confirm that a disconnected or respawning player cannot leave a
round, turn, or pending action stuck.

Read [remote patterns](references/remote-patterns.md) for the delivery-guarantee
table, a token-bucket limiter, combat validation, streaming/ownership notes, and
patterns from open-source games. Read [sources](references/sources.md) for the docs.
