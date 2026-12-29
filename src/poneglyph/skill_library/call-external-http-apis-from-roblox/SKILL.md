---
name: call-external-http-apis-from-roblox
description: "use this when a Roblox server must call an external web API or Open Cloud endpoint with HttpService — enabling Allow HTTP Requests (HttpEnabled), choosing RequestAsync, GetAsync or PostAsync, JSONEncode and JSONDecode, the limits per game server (500 external and 2500 Open Cloud requests per minute), blocked ports and headers, response fields Success, StatusCode, StatusMessage, Headers and Body, retries with exponential backoff for transient failures, 429 and selected 5xx, and validating untrusted responses (HTTP-Anfragen, externe API aufrufen, Webservice, HTTP aktivieren, Anfragen pro Minute, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-26 (markdown versions, HTTP 200): cloud-services/http-service (enabling HTTP, Open Cloud usage and its limitations, rate limits, best practices incl. exponential backoff and validating external data) and reference/engine/classes/HttpService (GetAsync, PostAsync, RequestAsync request/response fields, supported methods, locked headers, Timeout, 500 external requests per minute, HttpEnabled, JSONEncode/JSONDecode rules). 2026-12-29: per-server limits, stall behaviour, endpoint limits, backoff for recoverable errors and optional headers compared in creator-docs commit c8bbcdb (cloud-services/http-service, HttpService)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no real external endpoint was called; the retry error fragments, in-flight cap and bounds are example values"
  resources: "references/background.md"
  tags: "roblox, httpservice, http, requestasync, json, external-api, retry, luau"
  example-task: "Fetch player stats from an external HTTPS API on a Roblox server, retry on 429 or transient 5xx, and reject malformed responses."
---
# Call external HTTP APIs from Roblox

## When to use / not
- Use when server scripts must call a third-party web service or a supported Open Cloud endpoint, and when handling HTTP errors, limits and retries.
- Use when encoding or decoding JSON for such requests.
- Not for keeping API keys or tokens; use the secrets store (see `store-roblox-secrets-for-http-requests`).
- Not for communication between Roblox servers (see `send-roblox-cross-server-messages`) or between client and server (remotes).
- Never put API keys in scripts or send them from the client; never trust data returned by an external service without validation.

## Steps
1. **Enable HTTP:** `GetAsync`, `PostAsync` and `RequestAsync` are not enabled by default. Turn on **Allow HTTP Requests** under **File** ⟩ **Experience Settings** ⟩ **Security**. This sets `HttpService.HttpEnabled`. For unpublished experiences the property can be set from the Command Bar. HTTP requests run on the server.
2. **Prefer `RequestAsync`:** `RequestAsync(requestOptions)` takes a dictionary and returns a dictionary. `GetAsync(url, nocache?, headers?)` and `PostAsync(url, data, content_type?, compress?, headers?)` are shorthands that return only the body.
3. **Request fields:** `Url` (required, `http` or `https`), `Method` (`GET`, `HEAD`, `POST`, `PUT`, `DELETE`, `OPTIONS`, `TRACE`, `PATCH`), `Headers`, `Body` (must be excluded for `GET` and `HEAD`), `Compress` (`Enum.HttpCompression`), `Timeout` (seconds, greater than zero and no greater than the default timeout).
4. **Headers:** `Content-Length` is set from the body; `User-Agent` and `Roblox-Id` are locked by Roblox; `Accept` and `Cache-Control` have defaults but can be overridden. `RequestAsync` does not detect the body format, so set `Content-Type` (e.g. `application/json`) when sending JSON.
5. **JSON:** `JSONEncode(input)` turns a table into JSON; mixed string and number keys make the array win, an empty table becomes `[]`, cyclic references error, and `inf`/`nan` are encoded although they are not valid JSON. `JSONDecode(input)` throws on invalid JSON; its return type is declared as a variant, so confirm you got a table. Both work even when HTTP requests are disabled.
6. **Read the response:** `Success` (true only for status 200–299), `StatusCode`, `StatusMessage`, `Headers`, `Body`. `RequestAsync` raises an error on timeout or rejection, so wrap it in `pcall`.
7. **Limits per game server:** 500 external HTTP requests per minute and, separately, 2500 Open Cloud requests per minute. Each Open Cloud endpoint also has its own limit per API key owner, and third-party APIs have theirs. The method reference says requests over the thresholds fail; the HTTP guide says exceeding the Open Cloud limit can stall calls for around 30 seconds or make them fail. Limit concurrency and request rate before calling, and batch data where the API allows it.
8. **Open Cloud from HttpService:** only HTTPS; only the `x-api-key` and `content-type` headers; `x-api-key` must be a `Secret`; `".."` is not allowed in URL path parameters; ports 1194 and ports below 1024 except 80 and 443 are blocked.
9. **Retry only transient failures:** stop at once on configuration errors. Retry transient transport failures, 429 and 5xx codes your API treats as temporary (for example 500, 502, 503, 504) with exponential backoff (the docs suggest two, four, eight seconds) plus jitter and a small attempt cap, and report the last status. Retry a POST only if it carries an event ID created before the first attempt and the receiver deduplicates that ID atomically. `game.JobId` identifies the server, not one operation.
10. **Validate responses:** decode inside `pcall`, confirm the expected shape (table vs. other value), and accept numbers only as finite values within your game's bounds; counts must be integers. Authenticate your own backend so others cannot pose as your servers.

## Pitfalls
- HTTP requests disabled, so every call errors.
- Calling HTTP from a LocalScript.
- Not setting `Content-Type` for JSON bodies.
- Treating a non-2xx response as success because `RequestAsync` did not throw.
- Retrying immediately in a loop and hitting the per-minute limit.
- Using unvalidated response fields, or `JSONEncode` on tables with `nan` values.

```luau
--!strict
local HttpService = game:GetService("HttpService")
local ok, response = pcall(function()
	return HttpService:RequestAsync({ Url = "https://api.example.com/v1/status", Method = "GET" })
end)
if ok then
	print(response.Success, response.StatusCode)
else
	warn("request failed:", response)
end
```

Background, full code example and sources: [references/background.md](references/background.md).
