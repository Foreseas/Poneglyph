# Handle Roblox right-to-be-forgotten requests: background

This is a summary of Roblox documentation about tooling and behaviour. It is not legal advice.

## How creators are notified
- **Roblox messages:** an automated daily message lists RTBF requests requiring action and the affected games. It is always sent, regardless of automation.
- **Automated data store deletion:** if RTBF deletion templates are configured, Roblox uses them to delete matching keys and data stores when it processes a request.
- **Creator webhooks:** a webhook with the **Right to Erasure Request** trigger is invoked for affected games.
- Recommended order: automated data store deletion for supported data first; webhook for custom logic, unsupported schemas, or personal data outside data stores.
- Creators remain responsible for permanently deleting all personal data covered by an RTBF request.

## Automated RTBF templates
- Up to 100 templates.
- Eligibility: standard or ordered data store (whole data store deletion only for standard); UserId part of the `Name` or `Scope`; identifiable via a static string pattern such as `User_{UserId}`.
- `{UserId}` is case-sensitive; `{userId}` is not accepted.
- Key template fields: `data_store_type` (`STANDARD` or `ORDERED`), `data_store_name`, `key_pattern`, optional but recommended `scope_pattern` (defaults to `global`).
- Data store template fields: `data_store_type` (currently only `STANDARD`), `data_store_pattern`.
- Configs API repository: `DataStoresConfig`; draft overwrite (PUT), read draft (GET), publish (POST, `deploymentStrategy: Immediate`), read live config (GET `.../full`). Publishing can only be undone by restoring a previous version.
- Group games: **View Analytics** to view configs; **Edit and publish experience** to view, edit and publish; the user must be eligible to publish games.
- Best practices: compare patterns with live Luau usage in the Data Stores Manager; test end-to-end on a test game with a dummy account; after onboarding, verify deletion within 30 days when an RTBF request appears in Roblox messages.

## Webhook workflow (custom)
1. Roblox Support receives a right to erasure request.
2. The webhook is triggered with the user ID and a list of Start Place IDs.
3. Your endpoint verifies authenticity (secret, `Roblox-Signature`, timestamp) and deletes the data, e.g. via Open Cloud.
4. Keys must be identifiable by UserId. The guide mentions containing the ID as a substring; in practice build the exact key from a fixed pattern and delete by exact match, so that ID 12 cannot match 123.
- Keep the webhook URL private; a leaked URL can let others send fake messages.

## RemoveAsync behaviour
| Store | Effect of `RemoveAsync(key)` |
|---|---|
| Standard `DataStore` | Creates a tombstone version; `GetAsync` returns `nil`; older versions remain accessible via `ListVersionsAsync`/`GetVersionAsync` if not expired; removed objects are permanently deleted after 30 days |
| `OrderedDataStore` | Permanently deletes the key (no versioning) |

Versioned backups expire 30 days after a new write overwrites them; the latest version never expires. `RemoveAsync` returns the value that existed before removal (`nil` if there was none).

For verification reads after a write or removal, set `DataStoreGetOptions.UseCache = false` because `GetAsync` uses a four-second local cache.

## Checklist
- Inventory every data store, scope and exact key pattern that holds user data, including ordered leaderboards.
- Configure templates for everything that matches static patterns.
- Add webhook or manual handling for the rest, including data outside data stores and temporary memory store entries.
- Block new sessions and saves across all servers, drain running writes and invalidate old sessions before deleting.
- Verify and record the result.

## Code example (Luau `--!strict`)
```luau
--!strict
-- ServerStorage/ErasePlayerData (ModuleScript)
-- Demonstration for a separate test game. Covers only current data store values.
local DataStoreService = game:GetService("DataStoreService")
local TEST_GAME_ID = -1 -- set to the universe ID of your separate test game

type Target = { store: string, scope: string, keyPattern: string, ordered: boolean }
local TARGETS: { Target } = {
	{ store = "PlayerData", scope = "global", keyPattern = "User_{UserId}", ordered = false },
	{ store = "Season", scope = "s1", keyPattern = "User_{UserId}", ordered = false },
	{ store = "AllTimeScores", scope = "global", keyPattern = "{UserId}", ordered = true },
}

-- Supplied by your own cross-server session system; not implemented here.
export type Guard = {
	-- look up a verified erasure job; nil if unknown or not authorized
	authorizedUser: (jobId: string) -> number?,
	-- block sessions and saves everywhere, drain writes, invalidate old sessions
	acquireFence: (userId: number) -> boolean,
	fenceHeld: (userId: number) -> boolean,
	releaseFence: (userId: number) -> (),
}

local MAX_ATTEMPTS = 4
-- Retry only codes and names the error reference marks as throttling or "try again".
-- Everything else (101-107, 401-403, 509, 511-513, unknown) stops.
local RETRY_CODES: { [number]: boolean } = {}
for _, c in { 301, 302, 303, 304, 305, 306, 404, 501, 502, 503, 504, 505 } do
	RETRY_CODES[c] = true
end
local RETRY_MARKERS = { "throttled", "Throttled", "internal server error", "InternalServerError" }
local function isRetryable(err: any): boolean
	local msg = tostring(err)
	local code = tonumber(string.match(msg, "^(%d%d%d):"))
	if code then
		return RETRY_CODES[code] == true
	end
	for _, marker in RETRY_MARKERS do
		if string.find(msg, marker, 1, true) then
			return true
		end
	end
	return false
end

local function ensureFence(guard: Guard, jobId: string, userId: number): boolean
	if guard.authorizedUser(jobId) ~= userId then
		return false
	end
	if guard.fenceHeld(userId) then
		return true
	end
	return guard.acquireFence(userId) and guard.authorizedUser(jobId) == userId
end

local function erase(guard: Guard, jobId: string, userId: number, t: Target): (boolean, string)
	local key = (string.gsub(t.keyPattern, "{UserId}", string.format("%d", userId)))
	local options = Instance.new("DataStoreGetOptions")
	options.UseCache = false
	local unsure = false
	local lastErr = "not attempted"
	for attempt = 1, MAX_ATTEMPTS do
		if not ensureFence(guard, jobId, userId) then
			return false, "authorization or fence lost"
		end
		local removedNow: string? = nil
		local ok, res = pcall(function(): string
			local store: GlobalDataStore = if t.ordered
				then DataStoreService:GetOrderedDataStore(t.store, t.scope)
				else DataStoreService:GetDataStore(t.store, t.scope)
			if (not unsure) or store:GetAsync(key, options) ~= nil then
				local before = unsure
				unsure = true
				local prev = (store:RemoveAsync(key))
				removedNow = if prev ~= nil then "removed" elseif before then "absent after retry" else "already absent"
			end
			if store:GetAsync(key, options) ~= nil then
				return "still present"
			end
			return removedNow or "absent after retry"
		end)
		if ok then
			return res ~= "still present", res
		end
		lastErr = tostring(res)
		if not isRetryable(res) or attempt == MAX_ATTEMPTS then
			break
		end
		task.wait(2 ^ (attempt - 1) + math.random())
	end
	return false, "FAILED: " .. lastErr
end

return function(guard: Guard, jobId: string): (boolean, { string })
	if game.GameId ~= TEST_GAME_ID then
		return false, { "refused: not the configured test game" }
	end
	local userId = guard.authorizedUser(jobId)
	if not userId or userId <= 0 or userId % 1 ~= 0 then
		return false, { "refused: no authorized job" }
	end
	if not guard.acquireFence(userId) then
		return false, { "refused: could not fence off writes" }
	end
	local allOk, report = true, {}
	for i, t in TARGETS do
		local ok, status = erase(guard, jobId, userId, t)
		allOk = allOk and ok
		table.insert(report, `target {i} ({t.store}): {status}`)
	end
	guard.releaseFence(userId)
	return allOk, report
end
```

Success here means only that no current value remains for the listed targets. Handle older versions, external copies and memory stores separately. Error strings in reports can echo the key, so keep them out of shared logs. The docs do not specify the exact format of error strings; confirm that codes appear as a `NNN:` prefix in your environment.

## Sources
- Roblox Creator Docs, Data store right to be forgotten (RTBF): https://create.roblox.com/docs/cloud-services/data-stores/right-to-be-forgotten
- Roblox Creator Docs, RTBF and creators: https://create.roblox.com/docs/production/publishing/RTBF-and-creators
- Roblox Creator Docs, Automate right to erasure using webhooks: https://create.roblox.com/docs/cloud/webhooks/automate-right-to-erasure
- Roblox Engine API Reference, GlobalDataStore: https://create.roblox.com/docs/reference/engine/classes/GlobalDataStore
- Roblox Creator Docs, Best practices for data stores: https://create.roblox.com/docs/cloud-services/data-stores/best-practices
- Roblox Creator Docs, Data store versioning, listing, and caching: https://create.roblox.com/docs/cloud-services/data-stores/versioning-listing-and-caching
- Roblox Creator Docs, Data store error codes and limits: https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits
