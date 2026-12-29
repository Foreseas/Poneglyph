# Respect Roblox data store limits and errors: background

## Queues
If an experience exceeds limits, requests are placed in one of the queues Set, Ordered set, Get, Ordered get, handled in arrival order. The call keeps yielding while queued; a throttled key is queued but temporarily skipped. Each queue holds 30 requests; when full, requests fail with codes 301-306.

## Data and metadata limits
| Component | Maximum characters |
|---|---|
| Data store name | 50 |
| Key name | 50 |
| Scope | 50 |
| Data (key value, serialized) | 4,194,304 per key |
| Metadata key name | 50 |
| Metadata value | 250 |
| Metadata key-value pairs total | 300 |

JSON nesting depth is limited to 400 (`InvalidJson`).

Size: the limits guide states 4,194,304 characters and suggests `string.len` for names; the best-practices guide says 4 MB. Measure the byte length of the JSON and plan below 4,000,000 bytes. Handle `ValueTooLarge` (105) regardless.

## Throughput and storage
- Per key, over the last 60 seconds: reads 25 MB per minute, writes 4 MB per minute. Each request is rounded up to the next kilobyte.
- Throttling from per-key or per-data-store load shows as `KeyThrottled` or `DatastoreThrottled`.
- Storage: `500 MB + 1 MB × lifetime user count`, measured on the compressed size of the latest version of each key. Deleted keys and superseded versions do not count; data stores deleted via Open Cloud `DeleteDataStore` still count during their 30-day deletion processing period.

## Request limits per minute
| Scope | Type | Standard | Ordered |
|---|---|---|---|
| Experience | Read | 300 + concurrentUsers × 40 | 300 + concurrentUsers × 40 |
| Experience | Write | 300 + concurrentUsers × 20 | 300 + concurrentUsers × 20 |
| Experience | List | 300 + concurrentUsers × 2 | 300 + concurrentUsers × 2 |
| Experience | Remove | 300 + concurrentUsers × 40 | 300 + concurrentUsers × 40 |
| Server default | Read | 60 + numPlayers × 40 | 60 + numPlayers × 40 |
| Server default | Write | 60 + numPlayers × 40 | 30 + numPlayers × 5 |
| Server default | List | 5 + numPlayers × 2 | 5 + numPlayers × 2 |
| Server default | Remove | 60 + numPlayers × 40 | 30 + numPlayers × 5 |

Standard list covers `ListDataStoresAsync`, `ListKeysAsync`, `ListVersionsAsync`; ordered list covers `GetSortedAsync`. `UpdateAsync` consumes read and write budgets. Game server and Open Cloud share the experience budget. The 5 + numPlayers × 2 for ordered list is its rate limit; see the budget note below.

## Budget APIs
- `DataStoreService:GetRequestBudgetForRequestType(requestType: DataStoreRequestType): int` — requests the current place can still make for that type.
- `DataStoreService:SetRateLimitForRequestType(requestType, baseLimit, perPlayerLimit)` — per-server limit = `baseLimit + perPlayerLimit × numPlayers`. Call once per request type during server initialization. `OnUpdate` and `UpdateAsync` cannot be configured. For modern types, `baseLimit` is in [0, 10000] and `perPlayerLimit` in [0, 200].
- `Enum.DataStoreRequestType`: legacy values (`GetAsync`, `SetIncrementAsync`, `UpdateAsync`, `GetSortedAsync`, `SetIncrementSortedAsync`, `OnUpdate`, `ListAsync`, `GetVersionAsync`, `RemoveVersionAsync`) should not be used; modern values are `StandardRead`, `StandardWrite`, `StandardList`, `StandardRemove`, `OrderedRead`, `OrderedWrite`, `OrderedList`, `OrderedRemove`. The `OrderedList` entry notes that `GetRequestBudgetForRequestType` with it returns 0. Exclude it from loops that wait for a positive budget, and pace `GetSortedAsync` calls separately (for example at most one every 12 seconds per server at the base limit of 5 per minute).

## Error codes (selection)
| Code | Name | Meaning |
|---|---|---|
| 101 | KeyNameEmpty | Empty key |
| 102 | KeyNameLimit | Key longer than 50 characters |
| 103 / 104 | ValueNotAllowed / CantStoreValue | Value type not allowed or not serializable |
| 105 | ValueTooLarge | Serialized value too large |
| 106 | MinValueInvalid, MaxValueInvalid, PageSizeGreater, PageSizeLesser | Invalid `GetSortedAsync` argument; stop |
| 107 | MinMaxOrderInvalid | Max below min; stop |
| 301-306 | ...Throttle | Request dropped, queue full; retry |
| 401 / 402 | DataModelNoAccess / LuaWebSrvsNoAccess | Experience shutting down; stop |
| 403 | StudioAccessToApisNotAllowed | Studio API access disabled; stop |
| 404 | InternalError | Ordered store doesn't exist; docs: might be corruption, try again later |
| 501, 503, 504, 505 | InternalError | Parse or lookup problems; retry |
| 502 | RequestRejected | Rejected by API services; retry later |
| 509 | OperationNotAllowed | Blocked on a Personal RCC; stop |
| 511 | AttributeSizeTooLarge | Metadata too large; stop |
| 512 | UserIdLimitExceeded | Too many user IDs; stop |
| 513 | AttributeFormatError | Invalid user ID or metadata format; stop |

Named errors without a code. Retry: `InternalServerError` (with exponential backoff), `KeyThrottled`, `DatastoreThrottled`, and the `...Throttled` / `...Throttle` family. Stop: `DatastoreDeleted`, `InvalidJson`, `InvalidTarget`, `InvalidUserIds`, `InvalidExclusiveStartKey`, `InvalidTimestamp`. `KeyNotFound` means the key doesn't exist.

A failed write means the server did not receive a successful response; the backend may still have written. Verify with a follow-up read without cache.

## Caching
`GetAsync` keeps retrieved values in a local cache for four seconds, per data store instance. For verification reads use `DataStoreGetOptions` with `UseCache = false`. `GetVersionAsync`, `ListVersionsAsync`, `ListKeysAsync` and `ListDataStoresAsync` do not use the cache.

## Recommended practices
- Buffer player data in memory; save periodically, on leave, on shutdown and at checkpoints.
- Stagger recurring requests with random offsets and jitter.
- Retry transient failures with exponential backoff and jitter; cap delay and attempts; skip invalid requests.
- Keep retries ordered per key.
- Prefer `UpdateAsync` over `SetAsync` when the write depends on the current value or several servers write the same key.
- Rate-limit operational Open Cloud scripts.

## Code example
`ServerStorage.DataStoreCore` (ModuleScript). Dependencies are injected so it can be tested.
```luau
--!strict
-- Returns "retry", "permanent", "missing" or "unknown".
-- The docs list codes, names and messages but not the exact string layout;
-- this assumes a leading "NNN:" prefix. Confirm it against errors you log.
local BY_CODE: { [number]: string } = {}
local function mark(kind: string, codes: { number })
	for _, c in codes do
		BY_CODE[c] = kind
	end
end
mark("permanent", { 101, 102, 103, 104, 105, 106, 107, 401, 402, 403, 509, 511, 512, 513 })
mark("retry", { 301, 302, 303, 304, 305, 306, 404, 501, 502, 503, 504, 505 })

-- name or fragment of the documented message
local NAMED: { { string } } = {
	{ "InvalidJson", "permanent" }, { "JSON nesting depth", "permanent" },
	{ "InvalidTarget", "permanent" }, { "The provided target is invalid", "permanent" },
	{ "InvalidExclusiveStartKey", "permanent" }, { "exclusive start key (cursor)", "permanent" },
	{ "InvalidTimestamp", "permanent" }, { "Timestamp must be positive", "permanent" },
	{ "DatastoreDeleted", "permanent" }, { "The data store is deleted", "permanent" },
	{ "InvalidUserIds", "permanent" }, { "user IDs have an invalid format", "permanent" },
	{ "KeyNotFound", "missing" }, { "The requested key doesn't exist", "missing" },
	{ "InternalServerError", "retry" }, { "An internal server error occurred", "retry" },
	{ "Throttled", "retry" }, { "Throttle", "retry" }, { "request was throttled", "retry" },
	{ "exceeds the allowed maximum", "retry" },
}

local function classify(err: any): string
	local msg = tostring(err)
	local code = tonumber(string.match(msg, "^(%d+):"))
	if code then
		return BY_CODE[code] or "unknown"
	end
	for _, entry in NAMED do
		if string.find(msg, entry[1], 1, true) then
			return entry[2]
		end
	end
	return "unknown"
end

export type Result = { status: string, value: any, keyInfo: any, err: string? }
export type Env = {
	budget: (kind: string) -> number,
	wait: (s: number) -> (),
	now: () -> number,
}

local Core = { classify = classify }

function Core.new(env: Env)
	local function waitForBudget(kinds: { string }): boolean
		local deadline = env.now() + 30
		for _, kind in kinds do
			-- the budget lookup for OrderedList reports 0, so never wait on it
			while kind ~= "OrderedList" and env.budget(kind) < 1 do
				if env.now() >= deadline then
					return false
				end
				env.wait(1)
			end
		end
		return true
	end

	-- onFail may return a Result that settles an unclear outcome
	local function attempt(kinds: { string }, fn: () -> (any, any), onFail: (() -> Result?)?): Result
		local delay = 1
		local unsure = false
		local last = "not attempted"
		for i = 1, 5 do
			if not waitForBudget(kinds) then
				last = "no request budget"
				break
			end
			local ok, value, info = pcall(fn)
			if ok then
				return { status = "ok", value = value, keyInfo = info, err = nil }
			end
			last = tostring(value)
			local kind = classify(last)
			local code = tonumber(string.match(last, "^(%d+):"))
			if not (code and code >= 301 and code <= 306) and not (code and kind == "permanent") then
				unsure = true
			end
			if kind ~= "retry" then
				if unsure and onFail then
					return onFail() or { status = "unknown", value = nil, keyInfo = nil, err = last }
				end
				return { status = kind, value = nil, keyInfo = nil, err = last }
			end
			if onFail then
				local settled = onFail()
				if settled then
					return settled
				end
			end
			if i < 5 then
				env.wait(delay + math.random() * delay / 2)
				delay = math.min(delay * 2, 30)
			end
		end
		return { status = if unsure and onFail then "unknown" else "exhausted", value = nil, keyInfo = nil, err = last }
	end

	-- One FIFO queue per key on this server.
	local busy: { [string]: { thread } } = {}
	local function serial(key: string, body: () -> Result): Result
		local q = busy[key]
		if q then
			table.insert(q, coroutine.running())
			coroutine.yield()
		else
			q = {}
			busy[key] = q
		end
		local ok, res = pcall(body)
		local nxt = table.remove(q, 1)
		if nxt then
			task.defer(nxt)
		else
			busy[key] = nil
		end
		return if ok then res else { status = "unknown", value = nil, keyInfo = nil, err = tostring(res) }
	end

	local api = {}
	api.read = function(store: any, key: string, options: any?): Result
		return attempt({ "StandardRead" }, function()
			return store:GetAsync(key, options)
		end)
	end

	-- opId: unique per logical change. expected: Version from the read, or nil for a new key.
	-- change(old) must return a fresh table or nil to cancel, and must not yield.
	api.update = function(store: any, key: string, opId: string, expected: string?, noCache: any, change: (any) -> any): Result
		return serial(key, function(): Result
			local outcome = ""
			local function applied(v: any): boolean
				return type(v) == "table" and v.lastOpId == opId
			end
			local function reconcile(): Result?
				local r = api.read(store, key, noCache)
				if r.status == "ok" and applied(r.value) then
					r.status = "committed"
					return r
				end
				return nil
			end
			local r = attempt({ "StandardRead", "StandardWrite" }, function()
				return store:UpdateAsync(key, function(old: any, info: any): (any, any, any)
					if applied(old) then
						outcome = "committed"
						return nil, nil, nil
					end
					if (if info then info.Version else nil) ~= expected then
						outcome = "conflict"
						return nil, nil, nil
					end
					local new = change(old)
					if new == nil then
						outcome = "cancelled"
						return nil, nil, nil
					end
					new.lastOpId = opId
					outcome = "committed"
					return new, if info then info:GetUserIds() else {}, if info then info:GetMetadata() else {}
				end)
			end, reconcile)
			if r.status == "ok" then
				r.status = outcome
				if r.value == nil and outcome == "committed" then
					return reconcile() or { status = "committed", value = nil, keyInfo = nil, err = nil }
				end
			end
			return r
		end)
	end
	return api
end

return Core
```

Wiring in a server script:
```luau
--!strict
local DataStoreService = game:GetService("DataStoreService")
local Core = require(game:GetService("ServerStorage"):WaitForChild("DataStoreCore")) :: any

local api = Core.new({
	budget = function(kind: string): number
		return DataStoreService:GetRequestBudgetForRequestType((Enum.DataStoreRequestType :: any)[kind])
	end,
	wait = function(s: number) task.wait(s) end,
	now = os.clock,
})
local store = DataStoreService:GetDataStore("PlayerData")
local noCache = Instance.new("DataStoreGetOptions")
noCache.UseCache = false

local key = "User_123" -- example key
local loaded = api.read(store, key, noCache)
if loaded.status == "ok" then
	local opId = game:GetService("HttpService"):GenerateGUID(false)
	local expected = if loaded.keyInfo then loaded.keyInfo.Version else nil
	local res = api.update(store, key, opId, expected, noCache, function(_old: any)
		return { coins = 10 }
	end)
	print(res.status) -- committed | cancelled | conflict | exhausted | permanent | missing | unknown
end
```

Limits of the example: the queue orders writes only on one server, and for keys in more than one store prefix the queue key with the store name. Only the latest operation ID is kept. If another server overwrote it after an unclear outcome, the retry reports `conflict` even though the change may have landed, so inspect the data before repeating a credit. Throttle errors without a code are treated as possibly applied.

Regression tests (`runTests(Core)`):
```luau
-- Regression tests; run with the Core module defined above.
local function check(cond: any, what: string)
	assert(cond, what)
end
local function runTests(Core: any)
	for _, c in { 101, 105, 106, 107, 401, 402, 403, 509, 511, 512, 513 } do
		check(Core.classify(c .. ": x") == "permanent", "code " .. c)
	end
	check(Core.classify("302: queue full") == "retry", "302")
	check(Core.classify("1302: other") == "unknown", "whole code only")
	check(Core.classify("something new") == "unknown", "unknown")

	local api = Core.new({ budget = function() return 10 end, wait = function() end, now = function() return 0 end })
	local stored: any, version = nil, nil
	local function info()
		return version and { Version = version, GetUserIds = function() return { 7 } end, GetMetadata = function() return { a = 1 } end }
	end
	local savedIds, savedMeta, calls = nil, nil, 0
	local store = {}
	function store:GetAsync() return stored, info() or nil end
	function store:UpdateAsync(_, f)
		local v, ids, meta = f(stored, info() or nil)
		if v ~= nil then calls += 1; stored, version, savedIds, savedMeta = v, "v" .. calls, ids, meta end
		return v, if v ~= nil then info() else nil
	end
	local r = api.read(store, "k")
	check(r.status == "ok" and r.value == nil, "missing value is ok with nil")
	r = api.update(store, "k", "op1", nil, {}, function() return { n = 1 } end)
	check(r.status == "committed" and r.keyInfo ~= nil, "commit with keyInfo")
	r = api.update(store, "k", "op2", r.keyInfo.Version, {}, function() return { n = 2 } end)
	check(r.status == "committed" and savedIds[1] == 7 and savedMeta.a == 1, "keeps ids and metadata")
	r = api.update(store, "k", "op3", nil, {}, function() return { n = 3 } end)
	check(r.status == "conflict" and stored.n == 2, "conflict")
	r = api.update(store, "k", "op4", version, {}, function() return nil end)
	check(r.status == "cancelled" and stored.n == 2, "cancel")
end

return runTests
```

## Sources
- Roblox Creator Docs, Data store error codes and limits: https://create.roblox.com/docs/cloud-services/data-stores/error-codes-and-limits
- Roblox Engine API Reference, DataStoreService: https://create.roblox.com/docs/reference/engine/classes/DataStoreService
- Roblox Engine API Reference, DataStoreRequestType: https://create.roblox.com/docs/reference/engine/enums/DataStoreRequestType
- Roblox Creator Docs, Best practices for data stores: https://create.roblox.com/docs/cloud-services/data-stores/best-practices
- Roblox Creator Docs, Data store versioning, listing, and caching: https://create.roblox.com/docs/cloud-services/data-stores/versioning-listing-and-caching
- Roblox Engine API Reference, GlobalDataStore: https://create.roblox.com/docs/reference/engine/classes/GlobalDataStore
