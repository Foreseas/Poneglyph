# Restore Roblox data store versions: background

## Versioning rules
- `SetAsync()`, `UpdateAsync()` and `IncrementAsync()` create versioned backups using the first write to each key in each UTC hour. Successive writes to a key in the same UTC hour permanently overwrite the previous data.
- Versioned backups expire 30 days after a new write overwrites them. The latest version never expires.
- `RemoveAsync()` marks a key deleted by creating a tombstone version; `GetAsync()` then returns `nil`, but older versions remain accessible through `ListVersionsAsync()` and `GetVersionAsync()` if they have not expired. Removed objects are permanently deleted after 30 days.
- `OrderedDataStore` does not support versioning.

## API summary
| API | Purpose | Notes |
|---|---|---|
| `DataStore:ListVersionsAsync(key, sortDirection?, minDate?, maxDate?, pageSize?)` | List versions as `DataStoreVersionPages` | `minDate`/`maxDate` in Unix ms; default sort ascending; default page size 1024 |
| `DataStore:GetVersionAsync(key, version)` | Read one version | Returns value and `DataStoreKeyInfo` |
| `DataStore:GetVersionAtTimeAsync(key, timestamp)` | Read the version current at a time | Timestamp in Unix ms, > 0, not more than ten minutes in the future; `nil` if none |
| `DataStore:RemoveVersionAsync(key, version)` | Delete one version | **Deprecated**; permanent deletion according to the reference (see below) |
| `GlobalDataStore:UpdateAsync(key, transform)` | Conditional write of the restored value | Returning `nil` cancels; returns value and `DataStoreKeyInfo` |
| `DataStoreObjectVersionInfo` | Page entry | `Version: string`, `CreatedTime: number` (ms), `IsDeleted: boolean` |
| `DataStoreKeyInfo` | Info returned with a version | `Version`, `CreatedTime`, `UpdatedTime`, `GetMetadata()`, `GetUserIds()` |

`DataStore:RemoveVersionAsync`: the versioning guide's table says it creates a tombstone, but the DataStore reference marks it deprecated and says it permanently deletes the version with no tombstone. Follow the stricter reference and never call it during a restore. `RemoveAsync` is the call that marks the current key deleted with a tombstone.

## Restore procedure
1. **Prepare:** confirm there is no erasure request for this user, then take a cross-server lock that blocks sessions and other writes. Read the current value without cache and copy it, with its metadata, to separate storage with restricted access, protected against accidental overwriting but still covered by your erasure process. Keeping only a version ID is unsafe, because a later write in the same UTC hour overwrites that data. Keep player data out of logs.
2. **Choose and validate:** list versions newest first up to the incident time and pick the newest candidate with `IsDeleted == false`. If a page fails to load or you hit your scan limit, report the scan as incomplete. Review the content, restore nothing that was refunded or has expired, and strip old session locks.
3. **Write conditionally:** recheck erasure status, lock ownership and lock expiry. Then use `UpdateAsync`: if the current version differs from the one you backed up, return `nil` to cancel; otherwise return the prepared value with user IDs and metadata, plus a restore ID.
4. **Verify:** re-read with `DataStoreGetOptions.UseCache = false` and compare version, value and metadata. If the write errored, use that read to find out whether the restore ID landed.

## Snapshots
The Snapshot Data Stores Open Cloud API can snapshot all data stores once a day. Example from the docs: an update at 3:30 UTC that corrupts data overwrites data written between 3:00 and 3:30 UTC; a snapshot at 3:29 UTC preserves the latest data written before it.

## Result format
A version table (version id, created time UTC, deleted flag), the chosen version, the restore result, and verification output.

## Code example (Luau `--!strict`)
```luau
--!strict
-- ServerStorage/RestorePlayerData (ModuleScript), for an admin-only tool.
local store = game:GetService("DataStoreService"):GetDataStore("PlayerData")
local noCache = Instance.new("DataStoreGetOptions")
noCache.UseCache = false

-- Hooks your own systems must provide.
export type Hooks = {
	erasureRequested: (userId: number) -> boolean,
	acquireLock: (userId: number) -> boolean,
	lockValid: (userId: number) -> boolean, -- still owned and not expired
	releaseLock: (userId: number) -> (),
	backup: (restoreId: string, userId: number, snapshot: any) -> boolean,
	-- validate and clean up WITHOUT yielding: drop refunds, expired rights, old locks
	prepare: (old: any, current: any) -> (any?, { [string]: any }?),
}

local function same(a: any, b: any): boolean
	if type(a) ~= "table" or type(b) ~= "table" then return a == b end
	for k, v in a do if not same(v, b[k]) then return false end end
	for k in b do if a[k] == nil then return false end end
	return true
end

-- Third result is true only when the listing is complete.
local function listVersions(userId: number, maxMs: number?): ({ any }?, string?, boolean)
	local key = "User_" .. userId
	local ok, pages = pcall(function() return store:ListVersionsAsync(key, Enum.SortDirection.Descending, 0, maxMs or 0) end)
	if not ok then return nil, tostring(pages), false end
	local out = {}
	for page = 1, 5 do
		for _, v in pages:GetCurrentPage() do
			table.insert(out, { version = v.Version, createdTime = v.CreatedTime, isDeleted = v.IsDeleted })
		end
		if pages.IsFinished then return out, nil, true end
		if page == 5 then break end
		local adv, err = pcall(pages.AdvanceToNextPageAsync, pages)
		if not adv then return out, tostring(err), false end
	end
	return out, "scan limit reached", false
end

local function run(h: Hooks, userId: number, version: string, restoreId: string): string
	local key = "User_" .. userId
	local ok1, current, curInfo = pcall(store.GetAsync, store, key, noCache)
	if not ok1 then return "read failed: " .. tostring(current) end
	local ok2, old, oldInfo = pcall(store.GetVersionAsync, store, key, version)
	if not ok2 then return "version read failed: " .. tostring(old) end
	if old == nil then return "no such version" end
	local expected = if curInfo then (curInfo :: DataStoreKeyInfo).Version else nil
	local oi = oldInfo :: DataStoreKeyInfo
	local ci = curInfo :: DataStoreKeyInfo?
	if not h.backup(restoreId, userId, { value = current, version = expected,
		metadata = if ci then ci:GetMetadata() else {}, userIds = if ci then ci:GetUserIds() else {} }) then
		return "backup failed"
	end
	if h.erasureRequested(userId) or not h.lockValid(userId) then return "blocked" end

	local wanted, wantedMeta, aborted = nil, nil, ""
	local ok3, _, newInfo = pcall(store.UpdateAsync, store, key, function(now, info): (any, any, any)
		aborted = ""
		if (if info then info.Version else nil) ~= expected then aborted = "conflict"; return nil, nil, nil end
		local value, meta = h.prepare(old, now)
		if value == nil then aborted = "rejected"; return nil, nil, nil end
		local m = table.clone(meta or oi:GetMetadata())
		m.restoreId = restoreId
		wanted, wantedMeta = value, m
		return value, oi:GetUserIds(), m
	end)
	if ok3 and aborted ~= "" then return aborted end

	local ok4, after, afterInfo = pcall(store.GetAsync, store, key, noCache)
	if not ok4 then return "unknown: verify later" end
	local ai = afterInfo :: DataStoreKeyInfo?
	if ai and ai:GetMetadata().restoreId == restoreId then
		local written = newInfo :: DataStoreKeyInfo?
		if ok3 and (not written or written.Version ~= ai.Version) then return "changed after restore" end
		if same(after, wanted) and same(ai:GetMetadata(), wantedMeta) then return "restored" end
		return "mismatch after restore"
	end
	return if ok3 then "changed after restore" else "not applied or unknown: inspect before retrying"
end

local function restore(h: Hooks, userId: number, version: string): string
	if h.erasureRequested(userId) then return "blocked by erasure request" end
	if not h.acquireLock(userId) then return "could not lock" end
	local id = game:GetService("HttpService"):GenerateGUID(false)
	local ok, res = pcall(run, h, userId, version, id)
	h.releaseLock(userId)
	return if ok then res else "error: " .. tostring(res)
end

return { listVersions = listVersions, restore = restore }
```

An operator should look at the chosen candidate before calling `restore`. For a key that was deleted, check in a test place what `UpdateAsync` passes as `keyInfo`, since the version comparison depends on it.

## Sources
- Roblox Creator Docs, Data store versioning, listing, and caching: https://create.roblox.com/docs/cloud-services/data-stores/versioning-listing-and-caching
- Roblox Engine API Reference, DataStore: https://create.roblox.com/docs/reference/engine/classes/DataStore
- Roblox Engine API Reference, DataStoreObjectVersionInfo: https://create.roblox.com/docs/reference/engine/classes/DataStoreObjectVersionInfo
- Roblox Engine API Reference, DataStoreKeyInfo: https://create.roblox.com/docs/reference/engine/classes/DataStoreKeyInfo
- Roblox Engine API Reference, GlobalDataStore: https://create.roblox.com/docs/reference/engine/classes/GlobalDataStore
