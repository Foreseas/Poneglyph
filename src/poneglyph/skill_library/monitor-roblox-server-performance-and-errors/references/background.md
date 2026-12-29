# Monitor Roblox server performance and errors — Background

## Performance dashboard
- Access: game owner or analytics group permissions.
- Starts with current users, number of servers and a device breakdown.
- Client charts: concurrent users, session time, client frame rate, client crash rate (crashes divided by ended sessions), unexpected out-of-memory exits, client crash count, client memory usage, client memory usage percentage, client CPU time.
- Server charts: server CPU time, server frame rate, server memory usage, server memory by age, cores used per server, compute efficiency.
- CPU categories map to MicroProfiler categories; memory tags map to `Enum.DeveloperMemoryTag`, except CoreMemory:Total, which equals `Enum.DeveloperMemoryTag.Internal`.
- Roblox update annotations help cross-reference platform updates.

## Example from the monitoring guide
After adding a new place, client crash rate rose and correlated with client memory usage; session time had increased; longer tests showed memory growing over time on client and server; the Developer Console memory breakdown showed one script adding user data to a table without cleanup. After the fix, crash rate returned to its previous value.

## Error Report
- Filters: date range, place, show version, severity, platform, OS, new errors since.
- Table columns: Count, Severity, Type (server or client), Message, First seen at, First seen version (only when a place is picked).
- Rule actions: Ignore hides matching errors; Group consolidates them under a custom group name.
- Example patterns: `HttpError:.*` groups network errors; `DataStore` groups DataStore warnings; `Players\.\w+\.PlayerGui` groups Player GUI errors.
- Built-in tools for follow-up: Developer Console (F9 in-game), Script Profiler, Output window in Studio.

## ServerLowMemoryWarning
Fires on the server when Roblox detects that the server is under memory pressure. Best-effort opportunity to reduce nonessential memory use. Can fire more than once while the server remains under memory pressure. Make handlers idempotent and avoid memory-intensive work. The event does not guarantee that the server will shut down or that it can avoid shutting down.

## Sources
- https://create.roblox.com/docs/production/analytics/performance
- https://create.roblox.com/docs/production/analytics/error-report
- https://create.roblox.com/docs/performance-optimization/monitor
- https://create.roblox.com/docs/reference/engine/classes/DataModel
