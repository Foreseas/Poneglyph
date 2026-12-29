---
name: store-roblox-secrets-for-http-requests
description: "use this when a Roblox server must authenticate HTTP requests with an API key, password or access token without writing it into a script — creating and domain-scoping secrets in the Creator Hub secrets store, Local Secrets for Studio playtests, HttpService:GetSecret, the Secret data type with AddPrefix and AddSuffix, passing secrets in RequestAsync headers or the URL, and the error Can't find secret with given key (Secrets, API-Schlüssel sicher speichern, Geheimnisse, Zugriffstoken, Secret Store, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: cloud-services/secrets, cloud-services/http-service and the Secret and HttpService references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no secret was created in Creator Hub or Studio and no request with a secret was sent"
  resources: "references/background.md"
  tags: "roblox, secrets, httpservice, getsecret, secret, api-key, http, luau"
  example-task: "Call a weather API from the server with an API key stored as a Roblox secret, sent as a Bearer header, without the key ever appearing in a script."
---
# Store Roblox secrets for HTTP requests

## When to use / not
- Use when server scripts call external services or Open Cloud with API keys, passwords or access tokens.
- Use when a secret works on live servers but fails in a local Studio playtest.
- Not for general HTTP request structure, limits and retries (see `call-external-http-apis-from-roblox`).
- Not for player data storage; secrets are credentials, not game data.
- Never paste keys into scripts, attributes or data stores, and never send secrets from client scripts.

## Steps
1. **Create the secret:** only the game owner or group owner can view, create or edit secrets. In the Creator Dashboard select the game, then **Secrets** ⟩ **Create Secret**, and enter a name, the secret and the domain. Open Cloud can also manage secrets.
2. **Scope the domain:** a limited wildcard syntax is allowed, e.g. `*.example.com` for subdomains; `*` means any domain (not recommended). Specific domains such as `my.example.com` are better.
3. **Know the limits:** up to 500 secrets per game; each secret up to 1,024 characters.
4. **Enable HTTP:** turn on **Allow HTTP Requests** in **File** ⟩ **Experience Settings** ⟩ **Security**.
5. **Load on the server:** `local key = HttpService:GetSecret("name")` returns a `Secret`. The hosted secrets store is only available to live servers or collaborative testing, so a local playtest gets `Can't find secret with given key`. For the local server, add separate secrets under **File** ⟩ **Experience Settings** ⟩ **Security** ⟩ **Local Secrets**. Client scripts never get access and receive the same error. Wrap `GetSecret` in `pcall`.
6. **Keep it opaque:** printing a `Secret` shows only its name, e.g. `Secret(test_secret)`. Build values with `Secret:AddPrefix(prefix)` and `Secret:AddSuffix(suffix)`, which return new `Secret` values, e.g. `key:AddPrefix("Bearer ")`. The lowercase `addPrefix`/`addSuffix` are deprecated; use the capitalized names.
7. **Send it:** prefer a header (URLs tend to end up in logs). Pass the `Secret` as a header value in `RequestAsync` (`Headers = { Authorization = key:AddPrefix("Bearer ") }`) or, only if the service requires it, as the `Url`, built with `AddPrefix`/`AddSuffix`. `GetAsync` and `PostAsync` also accept a `Secret` URL. Secrets cannot go in the HTTP request body, only in the URL and headers. For Open Cloud, `x-api-key` must be a `Secret`.
8. **Rotate:** edit the secret in the dashboard (or through Open Cloud) and keep the same name. The docs do not promise that an already loaded `Secret` picks up the new value, so call `GetSecret` per use, or give any cache a short lifetime and drop it after a 401/403 response. Log only fixed messages and status codes, not raw error text.

## Pitfalls
- Hard-coding an API key in a ModuleScript in `ReplicatedStorage`, which replicates to clients.
- Testing locally without Local Secrets and assuming the secret is missing.
- Trying to put a secret in the request body.
- Concatenating a secret with `..` instead of `AddPrefix`/`AddSuffix`.
- Using domain `*` when a specific domain would do.
- Logging request URLs that contain a key in plain text on your own backend.

```luau
--!strict
local HttpService = game:GetService("HttpService")
local ok, key = pcall(function()
	return HttpService:GetSecret("weather_api_key")
end)
if ok then
	print(key) -- prints Secret(weather_api_key), never the value
end
```

Background, full code example and sources: [references/background.md](references/background.md).
