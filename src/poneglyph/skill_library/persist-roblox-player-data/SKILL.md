---
name: persist-roblox-player-data
description: Design and implement reliable Roblox player-data persistence with DataStoreService, session locking, autosave, ordered retries, migrations, and purchase-safe writes. Use when saving Roblox inventories, currency, progress, or other data that must survive rejoins, server changes, or crashes.
metadata:
  version: "1.0.0"
  tags: "roblox-data, datastore, persistence, session-locking, data, inventory"
  requires: "code-reading, code-editing"
  example-task: "Save Roblox player inventory and currency safely across servers and rejoining."
  resources: "references/session-locking.md, references/sources.md"
---

# Persist Roblox player data

Player data is authoritative server state that outlives a server. Treat each player's
record as a small database row with one writer at a time. Load once, keep a
server-local copy, change it in memory, and save it at deliberate checkpoints.

## Model the record first

Keep a player's related progress in one key when it fits and changes together, using a
stable key such as `User_<UserId>`; do not use display names. Use a small, fixed set
of data stores, not one store per player. If you split data, keep everything that must
change atomically in the same key and use deterministic prefixes/scopes.

Data store name, key, and scope are each limited to 50 characters; a key value is
limited to 4,194,304 characters (measure it with `HttpService:JSONEncode`), and
metadata is limited to 300 characters total. Store primitive values and arrays/dicts
that survive JSON-style encoding; instances, functions, and metatables do not.
Version the schema from the first release.

## Load before play

Load asynchronously when the player joins, then let dependent systems wait on a
ready signal. Do not let gameplay read a half-loaded profile. A failed load is not
the same as "new player": mark the loaded value as failed and never save defaults
over the real record. Either keep the player in a read-only/default mode with a clear
message and purchases disabled, or disconnect them; choose a policy and apply it
consistently. A default record that failed to load must not be written later.

Cache a server-local copy for reads and normal writes. Store requests are network
calls with rate limits; do not call `GetAsync`/`SetAsync` on every coin pickup.
Saving on a fixed timer (for example every 180 seconds with jitter), on meaningful
checkpoints, on leave, and on server shutdown limits loss. Stagger autosaves by a
random initial delay so servers do not all write in sync.

## Serialize writes with a session lock

`UpdateAsync` reads the latest value and writes in one operation, so prefer it when
a write depends on current state or several servers may touch the key. `SetAsync`
overwrites without reading and can lose updates. Even with `UpdateAsync`, process
requests for the same key in order: an older retried request must not run after a
newer one.

Use a session lock so only one server has the player's record in memory at a time.
Store a unique lock ID and expiry in the key's metadata through `UpdateAsync`; other
servers must wait or retry while a valid lock is present. Refresh the lock on the
autosave cadence, write the data and release the lock on `PlayerRemoving`, and
release all remaining locks in `BindToClose`. `BindToClose` has a 30-second budget,
so stop retrying stale queued requests and save in parallel when shutting down.
Read [session locking](references/session-locking.md) for the exact protocol, lock
edge cases, and a compact implementation shape.

## Retry, but only what is safe

Wrap DataStore calls in `pcall` and retry transient failures with capped exponential
backoff plus random jitter. Do not retry invalid requests or operations that can no
longer help. Keep per-key request order; a failed write with an unknown outcome may
actually have committed, so make retries idempotent. Per-key throughput is limited
(25 MB/min reads and 4 MB/min writes per current docs), and each request queue can
hold 30 entries before new requests fail. Shard only hot read keys, not as a first
resort.

## Keep purchases and migrations safe

For a Developer Product, record its `PurchaseId` and grant the reward in the same
player record; return `PurchaseGranted` only after the record with that ID is saved.
The purchase may be retried on another server, so the check-and-award must be
idempotent. Block purchase processing when the profile failed to load.

Store a schema version and upgrade old records in a pure, tested function on load
or in `UpdateAsync`. Backfill defaults without overwriting valid values; treat
unknown future versions conservatively. For third-party libraries, review ownership,
maintenance, and how to export/migrate data. Roblox's docs call DataStore2 legacy and
point to a migration tool; ProfileService-based modules (as used in Imperium) can
handle session locking, `Reconcile`, and release for you, but still require your own
save policy and purchase logic.

## Make deletion and recovery someone's job

Use deterministic key patterns with `{UserId}` so Roblox's automated
right-to-be-forgotten templates can find and delete a user's records. Inspect the
Data Stores Manager/Observability dashboard, and have a way to remove or correct a
single record. Test: first join, repeated join, failed load, failed save, retry,
server crash, shutdown, and two rapid joins on different servers. Verify that
currency and inventory never duplicate or roll back unexpectedly.

Read [session locking](references/session-locking.md) for the lock protocol, a
queueing retry shape, and the load/save sequence. Read
[sources](references/sources.md) for the official limits and examples.
