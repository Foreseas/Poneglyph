---
name: restore-roblox-data-store-versions
description: "use this when viewing, listing or restoring earlier versions of a Roblox data store key — ListVersionsAsync with time filters, GetVersionAsync, GetVersionAtTimeAsync, writing an old value back conditionally with UpdateAsync, recovering data deleted with RemoveAsync, and knowing version retention (30 days) and hourly versioning (Datastore Versionen, Version wiederherstellen, Daten zurücksetzen, Backup wiederherstellen, Spielerdaten wiederherstellen, Rollback, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: cloud-services/data-stores/versioning-listing-and-caching and the DataStore, GlobalDataStore, DataStoreObjectVersionInfo and DataStoreKeyInfo references, including the deprecation of RemoveVersionAsync (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally; no restore was performed; locking, backup and cleanup hooks are left to the caller"
  resources: "references/background.md"
  tags: "roblox, datastore, versioning, restore, backup, player-data, luau"
  example-task: "In a Roblox game, a bug wiped a player's inventory on 2026-12-20 at 14:30 UTC; list the versions of User_<UserId>, find the newest usable version before that time, and restore it while the player is offline."
---
# Restore Roblox data store versions

## When to use / not
- Use when a player's or a key's data was corrupted, overwritten or deleted and an earlier version must be inspected or restored.
- Use when answering a support request such as "my progress was lost at this time" by finding the version closest to that time.
- Not for designing the save system itself, session locking or retries (see `save-roblox-player-data-without-loss`).
- Not for `OrderedDataStore` leaderboards — ordered data stores do not support versioning.
- Never restore while the player's session can still save, never restore data covered by an erasure request, and never restore without a separate backup of the current data.

## Steps
1. **Know what versions exist:** `SetAsync`, `UpdateAsync` and `IncrementAsync` create versioned backups using the first write to each key in each UTC hour; later writes to that key in the same UTC hour permanently overwrite the previous data. So you can only go back to hourly checkpoints, not to every single write.
2. **Know retention:** versioned backups expire 30 days after a new write overwrites them; the latest version never expires.
3. **List versions:** `DataStore:ListVersionsAsync(key, sortDirection?, minDate?, maxDate?, pageSize?)` returns `DataStoreVersionPages`. Dates are Unix timestamps in milliseconds. Use `Enum.SortDirection.Descending` with `maxDate` set to the incident time to get the newest version at or before that time first. Each entry (`DataStoreObjectVersionInfo`) has `Version` (string), `CreatedTime` (ms) and `IsDeleted`.
4. **Read a version:** `DataStore:GetVersionAsync(key, version)` returns the value and a `DataStoreKeyInfo` (with `GetMetadata()` and `GetUserIds()`). `DataStore:GetVersionAtTimeAsync(key, timestamp)` returns the version that was current at a given millisecond timestamp, or `nil` if none was available.
5. **Prepare:** confirm there is no erasure request for this user, then take a cross-server lock that blocks sessions and other writes. Read the current value without cache and copy it, with its metadata, to separate storage with restricted access, protected against accidental overwriting but still covered by your erasure process. Keeping only a version ID is unsafe, because a later write in the same UTC hour overwrites that data. Keep player data out of logs.
6. **Choose and validate:** list versions newest first up to the incident time and pick the newest candidate with `IsDeleted == false`. If a page fails to load or you hit your scan limit, report the scan as incomplete. Review the content, restore nothing that was refunded or has expired, and strip old session locks.
7. **Write conditionally:** recheck erasure status, lock ownership and lock expiry. Then use `UpdateAsync`: if the current version differs from the one you backed up, return `nil` to cancel; otherwise return the prepared value with user IDs and metadata, plus a restore ID.
8. **Verify:** re-read with `DataStoreGetOptions.UseCache = false` and compare version, value and metadata. If the write errored, use that read to find out whether the restore ID landed.
9. **Prevent the next loss:** take a snapshot with the Snapshot Data Stores Open Cloud API (once a day) before publishing updates that change data storage logic.

## Pitfalls
- Expecting a version for every write — writes within the same UTC hour overwrite each other.
- Restoring a deleted (tombstone) version without checking `IsDeleted`.
- Restoring while the player is online — the session's next save can overwrite the restored data.
- Calling `DataStore:RemoveVersionAsync`: the versioning guide's table says it creates a tombstone, but the DataStore reference marks it deprecated and says it permanently deletes the version with no tombstone. Follow the stricter reference and never call it during a restore. `RemoveAsync` is the call that marks the current key deleted with a tombstone.
- Forgetting metadata: metadata must be written together with a value.
- Assuming ordered data stores keep versions.

```luau
--!strict
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("PlayerData")
local before = DateTime.fromUniversalTime(2026, 12, 20, 14, 30)
local ok, pages = pcall(function()
	return store:ListVersionsAsync("User_1234", Enum.SortDirection.Descending, nil, before.UnixTimestampMillis)
end)
if ok then
	for _, item in (pages :: DataStoreVersionPages):GetCurrentPage() do
		local v = item :: DataStoreObjectVersionInfo
		print(v.Version, v.CreatedTime, v.IsDeleted)
	end
end
```

Background, full code example and sources: [references/background.md](references/background.md).
