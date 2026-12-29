---
name: monitor-roblox-server-performance-and-errors
description: "use this when checking how a published Roblox game performs in live servers and clients, when client crash rate, memory usage or frame rate changes after an update, when reading the Performance dashboard or the Error Report in the Creator Dashboard, grouping noisy errors with custom rules, or reacting to server memory pressure with ServerLowMemoryWarning (Performance Dashboard, Fehlerbericht, Error Report, Serverleistung, Absturzrate, Crash Rate, Speicherleck, Monitoring)."
metadata:
  version: "1.0.0"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): production/analytics/performance (owner or analytics group permissions, at least 100 DAU for client and server charts, Client and Server tabs, P90/P10/P50 meaning, breakdown by Place Version, client and server chart lists, 60 FPS needs CPU time below 16 ms, server memory guideline below 50% or below 3 GB, dashed line for noisy crash rate), production/analytics/error-report (Monitoring > Error Report, filters, table columns, stack traces, custom rules up to 100 per experience evaluated top to bottom, Ignore and Group, rules affect only later errors, regex restrictions, tracking up to 500 unique errors and 500 unique warnings and top 100 new errors per version, reset every 6 hours, remove unique identifiers), performance-optimization/monitor (dashboard example, ServerLowMemoryWarning), reference/engine/classes/DataModel (ServerLowMemoryWarning fires on the server under memory pressure, can fire more than once, handlers idempotent, no guarantee about shutdown)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no dashboard was opened"
  resources: "references/background.md"
  tags: "roblox, monitoring, performance-dashboard, error-report, serverlowmemorywarning, crashes, memory"
  example-task: "After a Roblox game update, find out whether client crash rate rose, which version caused it, and which new errors appeared."
---
# Monitor Roblox server performance and errors

## When to use / not
- Use after publishing an update to see whether frame rate, crash rate, memory or errors changed in live games.
- Use when the Error Report is flooded with similar messages, or when live servers run low on memory.
- Not for profiling a single script in Studio; use the Script Profiler or MicroProfiler for that.
- Not for player behavior or economy metrics; use analytics dashboards.
- Never treat one noisy crash-rate point from few sessions as a confirmed regression.
- Never do memory-intensive work inside a `ServerLowMemoryWarning` handler.

## Steps
1. **Open the Performance dashboard:** in the Creator Hub, open Creations, select the owner account or group, select the game, then **Monitoring** > **Performance**. You must be the game owner or have analytics group permissions. Client and server charts need at least 100 daily active users (DAU).
2. **Read percentiles:** P90 is the 90th percentile (P90 server heartbeat 59 means 90% of servers run at or below 59 FPS), P10 the 10th percentile, P50 the median.
3. **Compare versions:** set **Breakdown by** to **Place Version** to compare the newest version with earlier ones, for example lower frame rates or more out-of-memory exits.
4. **Watch client charts:** frame rate, crash rate, unexpected out-of-memory exits, crash count, memory usage and CPU time. For 60 FPS, client CPU time must be below 16 ms. A dashed line means the crash rate point is noisy because few sessions ended; check the crash count instead.
5. **Watch server charts:** server frame rate is capped at 60 and drops can reduce client frame rate and increase latency. For server memory, try to stay below 50% of total server memory; since the chart does not show total memory, staying below 3 GB is another guideline. Server memory by age that grows over the server's lifespan points to leaks.
6. **Open the Error Report:** Creator Dashboard > Creations > game > **Monitoring** > **Error Report**. Filter by date range (last 1 hour, 1 day, 7 days or 30 days), place, severity, platform, OS, and **New errors since** a version. Expand a row to see the stack trace.
7. **Group noise:** custom rules ignore or group errors by exact string or regex. Up to 100 rules per experience; rules are evaluated top to bottom and the first match stops processing. Rules only affect errors logged after they are saved. Regex patterns cannot put a repeater (`+` or `*`) inside a repeating group and cannot start with a wildcard like `.*` or `.+`.
8. **Stay within tracking limits:** the system tracks up to 500 unique errors and 500 unique warnings by count and the top 100 new errors per version; counts reset every 6 hours. Remove unique identifiers such as user IDs, coordinates or timestamps from error messages so similar errors count as one.
9. **React to memory pressure:** connect to `game.ServerLowMemoryWarning` on the server to free nonessential memory. It can fire more than once while pressure lasts, so keep the handler idempotent.

## Pitfalls
- Judging an update only in Studio, where live device mix and session length differ.
- Reading server memory without a baseline, because the chart does not show total server memory.
- Logging player IDs in error messages, which splits one problem into many unique entries.
- Expecting a new ignore rule to clean up errors already logged.

```luau
--!strict
-- Script in ServerScriptService: free cosmetic debris under memory pressure.
local debrisFolder = workspace:WaitForChild("Debris")

game.ServerLowMemoryWarning:Connect(function()
	-- Idempotent: the event can fire more than once while pressure lasts.
	debrisFolder:ClearAllChildren()
end)
```

Background and sources: [references/background.md](references/background.md).
