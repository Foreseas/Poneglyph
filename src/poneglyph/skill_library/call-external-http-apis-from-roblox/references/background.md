# Call external HTTP APIs from Roblox: background

## Overview
`HttpService` sends HTTP requests from experience servers through `RequestAsync`, `GetAsync` and `PostAsync`, for third-party services such as analytics, data storage, remote configuration or error reporting, and for a subset of Open Cloud endpoints. It also provides `JSONEncode`, `JSONDecode` and `GenerateGUID`.

## Enabling
`GetAsync`, `PostAsync` and `RequestAsync` are not enabled by default: **Allow HTTP Requests** under **File** ⟩ **Experience Settings** ⟩ **Security**. `HttpService.HttpEnabled` reflects this; for unpublished experiences it can be set to `true` from the Command Bar. A reference sample notes that HttpService cannot be used by LocalScripts.

## Methods
| Method | Signature | Returns |
|---|---|---|
| `RequestAsync` | `HttpService:RequestAsync(requestOptions: Dictionary): Dictionary` | response dictionary |
| `GetAsync` | `HttpService:GetAsync(url: Variant, nocache?: boolean, headers?: Variant): string` | body; `nocache = true` skips caching earlier results for the same URL; `url` may be a `Secret` |
| `PostAsync` | `HttpService:PostAsync(url: Variant, data: string, content_type?: HttpContentType, compress?: boolean, headers?: Variant): string` | body; default `content_type` is `ApplicationJson`; `compress` gzips the body |
| `JSONEncode` | `HttpService:JSONEncode(input: Variant): string` | JSON string |
| `JSONDecode` | `HttpService:JSONDecode(input: string): Variant` | decoded value; the declared return type is Variant, so check for a table |
| `UrlEncode` | `HttpService:UrlEncode(input: string): string` | URL-encoded string |

The reference describes `GetAsync` and `PostAsync` as shorthands and recommends `RequestAsync` in most cases.

### RequestAsync request dictionary
| Field | Required | Notes |
|---|---|---|
| `Url` | yes | `http` or `https` |
| `Method` | no | `GET`, `HEAD`, `POST`, `PUT`, `DELETE`, `OPTIONS`, `TRACE`, `PATCH` |
| `Headers` | no | most headers accepted, not all |
| `Body` | no | any string; excluded for `GET` and `HEAD` |
| `Compress` | no | `Enum.HttpCompression.None` or `Gzip` |
| `Timeout` | no | seconds, > 0 and no greater than the default request timeout |

### Response dictionary
`Success` (status 200–299), `StatusCode`, `StatusMessage`, `Headers`, `Body`.

## Limits
- Per game server: 500 external HTTP requests per minute; a separate 2500 per minute for Open Cloud. The method reference says requests over these thresholds fail. Throttle concurrency before calling.
- Open Cloud from HttpService, listed under "Limitations" on the HTTP guide: only `x-api-key` and `content-type` headers; `x-api-key` must be a `Secret`; `".."` not allowed in URL path parameters; HTTPS only; not port 1194 or ports below 1024 except 80 and 443 (`403 Forbidden` or `ERR_ACCESS_DENIED`).
- The HTTP guide says exceeding the Open Cloud limit can stall request methods for around 30 seconds, and `pcall` may fail with `Number of Open Cloud requests exceeded limit`. Each Open Cloud endpoint also has its own limit per API key owner, wherever the calls come from.
- No request or response body size limit is stated on these pages, so none is given here.

## Best practices from the docs
- Handle errors with `pcall` and plan for failure; strictly validate and sanitize all data from external APIs.
- Exponential backoff for recoverable errors: two seconds, then four, eight, etc.
- Aggregate and send in bulk, using batch endpoints if available.
- Prefer HTTP/2 endpoints; HttpService uses HTTP/2 when available.
- Use secure authentication such as a pre-shared secret, and respect the rate limits of the target servers.

## Code example (Luau `--!strict`)
```luau
--!strict
-- ServerScriptService/ExternalApi (ModuleScript)
-- Calls an external HTTPS API with HttpService:RequestAsync, retries transient
-- failures with exponential backoff, and validates every response field.
local HttpService = game:GetService("HttpService")

local BASE_URL = "https://api.example.com/v1"
local MAX_ATTEMPTS = 4
local FIRST_DELAY = 2 -- docs suggest waiting 2 s, then 4 s, 8 s, ...

export type PlayerStats = {
	level: number,
	wins: number,
}

export type ApiResult = {
	ok: boolean,
	status: number?,
	data: any,
	error: string?,
}

local MAX_IN_FLIGHT = 8 -- example value
local RECEIVER_DEDUPLICATES = false -- set true only if the backend deduplicates eventId atomically
local RETRY_STATUS: { [number]: boolean } = { [429] = true, [500] = true, [502] = true, [503] = true, [504] = true }
-- The reference lists no error strings. Add lowercase fragments of transport
-- errors you have observed and confirmed to be transient.
local TRANSIENT_ERRORS: { string } = { "timeout", "timed out" }
local inFlight = 0

local function isTransientError(message: string): boolean
	local lower = string.lower(message)
	for _, fragment in TRANSIENT_ERRORS do
		if string.find(lower, fragment, 1, true) then
			return true
		end
	end
	return false
end

local function send(method: string, path: string, body: { [string]: any }?, maxAttempts: number): ApiResult
	if not HttpService.HttpEnabled then
		return { ok = false, status = nil, data = nil, error = "HTTP requests are disabled" }
	end
	local options: { [string]: any } = {
		Url = BASE_URL .. path,
		Method = method,
		Headers = {
			["Accept"] = "application/json",
		},
	}
	if body ~= nil then
		local okEncode, encoded = pcall(function()
			return HttpService:JSONEncode(body)
		end)
		if not okEncode then
			return { ok = false, status = nil, data = nil, error = "encode failed: " .. tostring(encoded) }
		end
		options.Body = encoded
		options.Headers["Content-Type"] = "application/json"
	end

	local delaySeconds = FIRST_DELAY
	local lastError = "no attempt made"
	local lastStatus: number? = nil
	for attempt = 1, maxAttempts do
		while inFlight >= MAX_IN_FLIGHT do
			task.wait(0.1)
		end
		inFlight += 1
		local ok, response = pcall(function()
			return HttpService:RequestAsync(options :: any)
		end)
		inFlight -= 1
		if ok then
			local res = response :: { Success: boolean, StatusCode: number, StatusMessage: string, Body: string? }
			if res.Success then
				local raw = res.Body
				if raw == nil or raw == "" then
					return { ok = true, status = res.StatusCode, data = nil, error = nil }
				end
				local okDecode, decoded = pcall(function()
					return HttpService:JSONDecode(raw)
				end)
				if not okDecode then
					return { ok = false, status = res.StatusCode, data = nil, error = "invalid JSON in response" }
				end
				return { ok = true, status = res.StatusCode, data = decoded, error = nil }
			end
			lastError = `HTTP {res.StatusCode} {res.StatusMessage}`
			lastStatus = res.StatusCode
			if not RETRY_STATUS[res.StatusCode] then
				return { ok = false, status = res.StatusCode, data = nil, error = lastError }
			end
		else
			-- Timeouts raise errors, but so do configuration problems.
			lastError = tostring(response)
			if not isTransientError(lastError) then
				break
			end
		end

		if attempt < maxAttempts then
			task.wait(delaySeconds + math.random())
			delaySeconds *= 2
		end
	end
	return { ok = false, status = lastStatus, data = nil, error = lastError }
end

-- Never trust external data: check types and ranges before using it.
-- NaN fails both comparisons; the upper bound (below math.huge) excludes inf.
local function isCountIn(v: any, low: number, high: number): boolean
	return type(v) == "number" and v >= low and v <= high and v % 1 == 0
end

local function fetchPlayerStats(userId: number): PlayerStats?
	local result = send("GET", "/players/" .. tostring(userId) .. "/stats", nil, MAX_ATTEMPTS)
	if not result.ok or type(result.data) ~= "table" then
		warn("fetchPlayerStats failed:", result.error)
		return nil
	end
	local data = result.data :: { [string]: any }
	-- bounds are example values for one game
	if not isCountIn(data.level, 1, 1000) or not isCountIn(data.wins, 0, 1000000) then
		warn("fetchPlayerStats: invalid response fields")
		return nil
	end
	return {
		level = data.level,
		wins = data.wins,
	}
end

local function reportEvent(userId: number, eventName: string): boolean
	-- created once, reused on every retry; send() resends the same body
	local eventId = HttpService:GenerateGUID(false)
	local attempts = if RECEIVER_DEDUPLICATES then MAX_ATTEMPTS else 1
	local result = send("POST", "/events", { eventId = eventId, userId = userId, event = eventName, jobId = game.JobId }, attempts)
	if not result.ok then
		warn("reportEvent failed:", result.error)
	end
	return result.ok
end

return {
	fetchPlayerStats = fetchPlayerStats,
	reportEvent = reportEvent,
}
```

An in-flight cap alone does not enforce the per-minute budget; add a request counter if traffic can approach it.

## Sources
- Roblox Creator Docs, In-game HTTP requests: https://create.roblox.com/docs/cloud-services/http-service
- Roblox Engine API Reference, HttpService: https://create.roblox.com/docs/reference/engine/classes/HttpService
- Roblox Creator Docs, Secrets stores: https://create.roblox.com/docs/cloud-services/secrets
