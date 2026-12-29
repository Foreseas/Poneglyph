# Store Roblox secrets for HTTP requests: background

## Overview
Each game has a secrets store for API keys, passwords and access tokens used to authenticate with external services. Copying a key into a script or a data store carries unnecessary security risks; the store is accessed through a small set of secure methods.

## Managing secrets
- Only the game owner or group owner can view, create or edit secrets.
- Up to 500 secrets per game; secrets up to 1,024 characters.
- Creator Dashboard ⟩ game ⟩ **Secrets** ⟩ **Create Secret**: name (unique identifier), secret, domain.
- Domain: limited wildcard syntax, `*` for any domain (not recommended), `*.example.com` for subdomains; specific domains are better.
- Open Cloud can manage secrets too.

## Local secrets
The hosted store is only available to live servers or collaborative testing environments, so local playtesting gets `Can't find secret with given key`. To supply secrets to the local test server, use Studio ⟩ **File** ⟩ **Experience Settings** ⟩ **Security** ⟩ **Local Secrets**. Client scripts have no access and always get the same error.

## API
| Member | Signature | Notes |
|---|---|---|
| `GetSecret` | `HttpService:GetSecret(key: string): Secret` | content not printable; the hosted store is unavailable in local playtests |
| `AddPrefix` | `Secret:AddPrefix(prefix: string): Secret` | new Secret with the prefix prepended |
| `AddSuffix` | `Secret:AddSuffix(suffix: string): Secret` | new Secret with the suffix appended |
| `addPrefix` / `addSuffix` | lowercase aliases | deprecated |
| `RequestAsync` | accepts a `Secret` in the headers or as the URL (secrets guide) | prefer headers |
| `GetAsync` / `PostAsync` | `url` also accepts a `Secret` | |

Before use, enable **Allow HTTP Requests**. Printing a Secret outputs its name, e.g. `Secret(test_secret)`. Secrets cannot be included in the HTTP request body, only in the URL and headers. The guide notes that a secret can also be inserted directly into a header.

## Code example (Luau `--!strict`)
```luau
--!strict
-- ServerScriptService/WeatherApi (ModuleScript)
-- Uses secrets from the game's secrets store. The Secret object is never
-- converted to a string, printed, or put into the request body.
local HttpService = game:GetService("HttpService")

local SECRET_NAME = "weather_api_key" -- name chosen in Creator Hub > Secrets
local BASE_URL = "https://api.example.com/v1/weather"

-- Loaded per request; no long-lived cache.
local function getKey(): Secret?
	local ok, secret = pcall(function()
		return HttpService:GetSecret(SECRET_NAME)
	end)
	if not ok then
		warn("Secret unavailable:", SECRET_NAME)
		return nil
	end
	return secret
end

export type Weather = {
	temperatureC: number,
}

-- Secret in a header, with a "Bearer " prefix added inside the Secret.
local function fetchWithHeader(city: string): Weather?
	local key = getKey()
	if key == nil then
		return nil
	end
	local ok, response = pcall(function()
		return HttpService:RequestAsync({
			Url = BASE_URL .. "?city=" .. HttpService:UrlEncode(city),
			Method = "GET",
			Headers = {
				["Authorization"] = key:AddPrefix("Bearer "),
				["Accept"] = "application/json",
			},
		})
	end)
	if not ok then
		warn("Weather request failed")
		return nil
	end
	if not response.Success or response.Body == nil then
		warn("Weather request returned status", response.StatusCode)
		return nil
	end
	local okDecode, decoded = pcall(function()
		return HttpService:JSONDecode(response.Body :: string)
	end)
	if not okDecode or type(decoded) ~= "table" then
		return nil
	end
	local temperature = (decoded :: { [string]: any }).temperatureC
	if type(temperature) ~= "number" then
		return nil
	end
	-- Expected range (example limits); this check also rejects NaN and both infinities.
	if not (temperature >= -100 and temperature <= 70) then
		return nil
	end
	return { temperatureC = temperature }
end


return {
	fetchWithHeader = fetchWithHeader,

}
```

## Sources
- Roblox Creator Docs, Secrets stores: https://create.roblox.com/docs/cloud-services/secrets
- Roblox Engine API Reference, Secret: https://create.roblox.com/docs/reference/engine/datatypes/Secret
- Roblox Engine API Reference, HttpService: https://create.roblox.com/docs/reference/engine/classes/HttpService
- Roblox Creator Docs, In-game HTTP requests: https://create.roblox.com/docs/cloud-services/http-service
