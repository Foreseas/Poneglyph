---
name: respect-roblox-data-store-limits-and-errors
description: "use this when Roblox data store calls are throttled, queued or failing, when sizing request budgets, or when handling data store error codes — experience and per-server limits per minute, GetRequestBudgetForRequestType with Enum.DataStoreRequestType, SetRateLimitForRequestType, key and value size limits, per-key throughput, storage quota, request queues, retries with exponential backoff and jitter, and caching (Datenstore-Limits, Fehlercodes, Drosselung, Anfragebudget, Warteschlange, Wiederholung, Roblox DataStore limits)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-26 (markdown versions of the pages): cloud-services/data-stores/error-codes-and-limits (queues of 30, data/metadata/throughput/storage limits, experience and server limits, error code tables), reference/engine/classes/DataStoreService (GetRequestBudgetForRequestType, SetRateLimitForRequestType and its constraints), reference/engine/enums/DataStoreRequestType (legacy vs modern values, OrderedList note), cloud-services/data-stores/best-practices (buffering, staggering, backoff with jitter, UpdateAsync vs SetAsync), cloud-services/data-stores/versioning-listing-and-caching (4-second GetAsync cache, UseCache = false). 2026-12-29: error code names, retry ordering, UpdateAsync cancel and metadata rules, the OrderedList budget exception and both size statements (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; only the regression tests in the background ran in a standalone Luau interpreter; the exact format of live error strings was not confirmed; retry counts and delays are example values"
  resources: "references/background.md"
  tags: "roblox, datastore, limits, error-codes, throttling, request-budget, luau"
  example-task: "Players report lost progress during peak hours; find which Roblox data store limits the game hits, add budget checks and backoff with jitter, and stop retrying invalid requests."
---
# Respect Roblox data store limits and errors

## When to use / not
- Use when data store requests fail with throttle, queue-full or internal errors, or when planning how often a game may read and write.
- Use when checking the remaining request budget of a server or deciding retry, caching and buffering behaviour.
- Not for restoring earlier versions of a key (see `restore-roblox-data-store-versions`).
- Not for designing the player save flow and session locking itself (see `save-roblox-player-data-without-loss`).
- Not for memory store quotas, which use request units and different formulas.
- Never retry errors caused by invalid input, and never retry without a cap on attempts and delay.

## Steps
1. **Know the layers:** limits exist per key (throughput), per data store (backend partitions), per experience (scales with concurrent users) and per server (configurable). Exceeding them throttles requests.
2. **Queues:** throttled requests wait in one of four queues (Set, Ordered set, Get, Ordered get). Each queue holds 30 requests; beyond that, requests are dropped with errors 301-306.
3. **Experience limits per minute** (standard and ordered): read 300 + concurrentUsers × 40, write 300 + concurrentUsers × 20, list 300 + concurrentUsers × 2, remove 300 + concurrentUsers × 40. `UpdateAsync` consumes read and write budget. Game servers and Open Cloud share this budget.
4. **Server defaults per minute:** standard read/write/remove 60 + numPlayers × 40, standard list 5 + numPlayers × 2; ordered read 60 + numPlayers × 40, ordered write and remove 30 + numPlayers × 5, ordered list 5 + numPlayers × 2. Servers get a one-time startup burst.
5. **Check budget:** `DataStoreService:GetRequestBudgetForRequestType(requestType)` returns how many requests the server can still make. Use the modern `Enum.DataStoreRequestType` values (`StandardRead`, `StandardWrite`, `StandardList`, `StandardRemove`, `OrderedRead`, `OrderedWrite`, `OrderedList`, `OrderedRemove`); the legacy values should not be used. Exception: although the limits guide gives `OrderedList` a rate limit of 5 + numPlayers × 2, the enum reference says this function returns 0 for it. Do not wait for that budget; throttle `GetSortedAsync` yourself and handle its errors.
6. **Configure server limits if needed:** `SetRateLimitForRequestType(requestType, baseLimit, perPlayerLimit)`, once per request type at server start. Studio Run mode uses separate static limits.
7. **Size limits:** the limits guide allows 4,194,304 characters per serialized value and tells you to measure names with `string.len` and values with `HttpService:JSONEncode`. The best-practices guide calls the same limit 4 MB. Do not mix units: count bytes (`string.len` of the JSON) and conservatively stay below 4,000,000, and still handle error 105. Store name, key and scope: 50 each. Metadata: key 50, value 250, total 300.
8. **Throughput and storage:** per key 25 MB per minute read and 4 MB per minute write, rounded up to the next KB per request. Storage limit = 500 MB + 1 MB × lifetime users, counted on compressed latest versions.
9. **Reduce requests:** keep player data in a server-local copy, save periodically, on leave, on shutdown and at checkpoints. Use one key per player where it fits.
10. **Retry well:** wrap calls in `pcall`. Classify each error by its whole numeric code or a documented name. Retry only known transient failures (301–306, internal errors, throttling) with exponential backoff, jitter and caps. Stop on invalid input, access and shutdown errors, and surface unknown ones. Serialize writes per key so an older retry cannot overwrite newer data. A failed write may still have happened, so write an operation ID together with the change and check for it with `DataStoreGetOptions.UseCache = false` (the `GetAsync` cache lasts four seconds).
11. **Update conditionally:** in `UpdateAsync`, compare against the version you based the change on and return `nil` on conflict. `nil` cancels the write; it deletes nothing. Return the existing user IDs and metadata, or they are cleared. Report committed, cancelled, conflict and unknown outcomes separately.
12. **Stagger:** give each server or player a random initial offset for recurring loops.

## Pitfalls
- Saving on every small change instead of buffering in memory.
- Retrying immediately in a loop, or all servers retrying at the same moment.
- Treating a failed write as "not written" without verifying.
- Using legacy `DataStoreRequestType` values.
- Ignoring Open Cloud scripts that share the experience budget.
- Pre-compressing data; data stores compress automatically.
- Waiting for `OrderedList` budget, which is reported as 0.

```luau
--!strict
local DataStoreService = game:GetService("DataStoreService")
local budget = DataStoreService:GetRequestBudgetForRequestType(Enum.DataStoreRequestType.StandardWrite)
print("write budget", budget)
```

Background, full code example and sources: [references/background.md](references/background.md).
