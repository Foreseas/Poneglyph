# Session locking, retries, and save sequence

## Why a lock is needed

Roblox allows a player only one server connection at a time, but that does not prove
their previous session finished saving. The old server may be retrying a final write,
throttled, delayed, or running slow code before saving. If a new server loads the old
record in the meantime, the old server can later overwrite the new value or the new
server can overwrite the old one's latest progress. Trades and currency make these
races exploitable.

The official player-data sample solves this with a session-locked wrapper:

1. Every operation for a loaded key goes through `UpdateAsync`, because it can read
   and conditionally write atomically.
2. The key carries a `LockId` in its metadata. On first load, the server generates a
   GUID, stores it in metadata, and keeps it in memory.
3. A request checks that no *unexpired, unrecognized* lock exists. A lock has an
   expiry time; once expired, another server may take over.
4. The same server must still see its own `LockId`; if another server took over the
   lock and later removed it, `LockId` could be `nil`, so "no lock" alone is not
   enough to prove ownership.
5. Writes refresh the lock's expiry; final write and release clear the lock.
6. If a request was aborted because the session is locked, retry it through the
   normal backoff path. If a server loses its lock (for example, after a long stall),
   its reads and writes fail until it establishes a new one.

The lock is a lease, not a distributed transaction. A long server stall longer than
the expiry can let another server take over. Keep saves timely, refresh on the
autosave interval, and make each save replace the whole consistent record.

## Metadata shape

The sample uses a metadata object roughly like:

```lua
type LockMetadata = {
	LockId: string?,
	LockExpiration: number?, -- absolute timestamp, e.g. os.time() + ttl
}
```

`UpdateAsync(key, transform)` receives `(oldValue, oldMetadata)` and returns
`(newValue, newMetadata)`. Returning `nil` for the new value abandons the write.
Use the returned metadata to decide whether you still own the key. The official
sample maps every `GetAsync`, `SetAsync`, `UpdateAsync`, and `RemoveAsync` request
through this wrapper; choose one implementation and keep all writes inside it.

Sketch of a lock-owning write or release. `mode` is `"acquire"` for the first
locked write, `"refresh"` for a save by the current owner, and `"release"` for the
final save:

```lua
type LockMetadata = {
	LockId: string?,
	LockExpiration: number?,
}

local function writeOwned(store, key, sessionId, data, mode: "acquire" | "refresh" | "release")
	return store:UpdateAsync(key, function(_oldValue, oldMetadata)
		local now = os.time()
		local meta: LockMetadata = oldMetadata or {}
		local lockId = meta.LockId
		local expiresAt = meta.LockExpiration or 0

		local owned = lockId == sessionId
		local free = lockId == nil or expiresAt <= now

		if mode == "acquire" and not owned and not free then
			return nil -- abandon; caller retries or reports lost lock
		end
		if mode ~= "acquire" and not owned then
			return nil -- lock is held by another server, or was taken and released
		end

		local newMeta: LockMetadata = if mode == "release"
			then { LockId = nil, LockExpiration = nil }
			else { LockId = sessionId, LockExpiration = now + LOCK_TTL }
		return data, newMeta
	end)
end
```

The `owned` check on refresh/release is what catches a lock that another server took
over and then removed: `LockId` is `nil`, which is not proof that the original owner
still holds it. An expired lock may be taken by an acquirer even if it still carries
the old owner's ID; the old owner's next refresh/release then sees `LockId ~= sessionId`
and abandons. This is a sketch: it leaves metadata-shape compatibility, HTTP failure
handling, and queued retry to the implementation. Follow the official sample or a
maintained library for production.

## Ordered retries per key

A plain retry loop can reorder writes:

1. request A sets the key to 1 and fails, so its retry is delayed;
2. request B sets the key to 2;
3. A's retry runs and overwrites the value with 1.

The official `DataStoreWrapper` puts each request in a per-key queue and runs one at
a time. Retries happen inside the queue item, so A completes (successfully or after
its attempts) before B begins. Callers yield until their request resolves. A failed
request's write may still have committed, so state-changing operations must be
idempotent (for example, "set coins to 120" rather than "add 10" when retried).

Backoff pattern: attempts are capped, delay is `min(maxDelay, base * 2^(attempt-1))`,
plus bounded random jitter. Skip retries for invalid requests. On shutdown, the
official sample clears pending queued writes and saves the latest in-memory value
directly so it fits in `BindToClose`'s 30 seconds.

## Load, cache, save

The official player-data/purchasing sample structure:

1. A singleton `PlayerDataServer` loads a profile per player.
2. If load fails, it uses default data and marks the profile "errored" so it is never
   written later. It recommends letting the player play with a clear message rather
   than kicking; another valid policy is to kick when integrity matters more.
3. It waits for dependent systems to finish through `waitForDataLoadAsync`/a loading
   screen once, instead of checking load state inside every interaction.
4. Server code changes keys synchronously in memory (`setValue`, `updateValue`) and
   emits an update signal. Only public keys are replicated to a client-side data
   module; private keys stay server-only.
5. Saves occur on `PlayerRemoving`, in a periodic loop (180 seconds in the sample),
   on `BindToClose`, and before confirming purchases. The sample offsets each
   player's first autosave by `math.random() * AUTO_SAVE_INTERVAL`.
6. On leave, if load failed or is unfinished, do not write. Otherwise save, release
   the lock, and remove the in-memory record.

## Purchase receipts in the record

For a Developer Product:

1. Verify the player's data is loaded and not errored.
2. If the `PurchaseId` is already recorded and the record is known saved, return
   `PurchaseGranted`.
3. Award the reward in memory, record the `PurchaseId`, request a save, and return
   `PurchaseGranted` only if that save succeeded; otherwise return `NotProcessedYet`.

Session locking makes the in-memory check authoritative for that session. If the
reward is applied before the save and the save fails, the player has it for this
session; the next receipt retry must not award it again. See the monetization skill
for the full purchase flow.

## Session locking with a third-party library

Imperium's open-source `ProfileManager.luau` wraps ProfileService:

```lua
local ProfileStore = ProfileService.GetProfileStore("PlayerData_v2", template)
local profile = ProfileStore:LoadProfileAsync("Player" .. player.UserId)
if profile then
	profile:AddUserId(player.UserId)
	profile:Reconcile()
	profile:ListenToRelease(function()
		profiles[player] = nil
	end)
	if player:IsDescendantOf(Players) then
		profiles[player] = profile
	else
		profile:Release() -- left before load finished
	end
else
	player:Kick("You have been kicked to maintain data integrity. Try again later.")
end
```

This illustrates the must-have edges: associate the user ID for automated data
deletion, reconcile missing default keys, release the profile if the player left
before loading finished, and choose an explicit policy when loading/acquiring the
lock fails. A library removes boilerplate, not your responsibility for save timing,
receipts, or migrations.

## Right to be forgotten

Roblox's automated RTBF uses deletion templates with a case-sensitive `{UserId}`
token, for example `PlayerInventory_{UserId}` in a key pattern or data store name.
Use a static, discoverable pattern for any record that contains user data. Test the
templates against a dummy account and verify deletions within the documented
window.
