---
name: manage-roblox-data-stores-with-open-cloud
description: "use this when reading, creating, updating or listing Roblox standard or ordered data store entries from outside the game with the Open Cloud APIs, for example a customer support tool, an external leaderboard or a schema migration script, and when handling API key scopes, JSON serialization, etags, pagination or cleared attributes on updates (Open Cloud DataStore, Datastore extern bearbeiten, Support-Tool, x-api-key, universe ID, etag)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-28 (markdown versions): cloud/guides/data-stores (universe ID always required, separate create and update methods and permissions, JSON serialization by the caller, non-finite number tags, scopes such as universe-datastores.control:list, objects:list/read/update, ordered entry read/write, optional restriction to one data store, IP restriction and expiration, x-api-key header, base URL https://apis.roblox.com/cloud/v2/, pagination with maxPageSize and pageToken, key from environment variable), cloud/reference/features/storage (PATCH: partial update unsupported, attributes or users cleared if not provided, value always required, allowMissing creates if not found; POST create returns 400 if the entry exists; DELETE marks state DELETED, permanent deletion after 30 days; etag checksum may be sent on update and delete to ensure an up-to-date value; users must be users/{user_id}; additional throttling limits). 2026-12-29: standard vs. ordered entry schemas, etag, deletion and tagged values in the OpenAPI spec shipped with creator-docs c8bbcdb."
  not-checked: "code was not run in Roblox Studio; the Python example was not executed and no Open Cloud request was sent; no API key was used"
  resources: "references/background.md"
  tags: "roblox, open-cloud, data-stores, ordered-data-stores, api-key, support-tools, etag"
  example-task: "Build a small support script that reads a Roblox player's inventory entry through Open Cloud and updates its currency without losing the entry's attributes."
---
# Manage Roblox data stores with Open Cloud

## When to use / not
- Use when tools outside the game, such as a support portal, an external leaderboard or a migration script, must read or write standard or ordered data stores.
- Use when an Open Cloud data store call fails with a permission error, returns tagged non-finite numbers, or clears attributes after an update.
- Not for saving player data from inside the game; use `DataStoreService` there.
- Not for creating or scoping the API key itself beyond choosing the needed scopes.
- Never put the API key in source code or commit it; read it from an environment variable or secret store.
- Never send a standard entry update with only the changed value if the entry has attributes or users you want to keep.

## Steps
1. **Know the differences from the engine API:** Open Cloud is stateless, so always provide the universe ID. Creating and updating entries are separate methods with separate permissions. You serialize and parse entry content as JSON yourself.
2. **Choose scopes:** add only the scopes the tool needs, for example `universe-datastores.objects:list`, `universe-datastores.objects:read` and `universe-datastores.objects:update` for a support tool that edits existing entries, or `universe.ordered-data-store.scope.entry:read` and `universe.ordered-data-store.scope.entry:write` for an ordered leaderboard. Optionally restrict the key to one data store, set an IP restriction and an expiration date. Missing permissions make the call return an error.
3. **Send requests:** base URL `https://apis.roblox.com/cloud/v2/`, API key in the `x-api-key` header. For standard data stores, list entries with `GET universes/{universe}/data-stores/{dataStore}/entries`, read one with `GET .../entries/{entry}`, update with `PATCH .../entries/{entry}`, create with `POST .../entries?id={entry}`. Ordered entries use their own path, `universes/{universe}/ordered-data-stores/{ods}/scopes/{scope}/entries/{entry}`, whose update changes only `value`.
4. **Create vs. update:** creating a standard entry that already exists returns 400 Bad Request. On update, `allowMissing=true` creates the entry if it is not found.
5. **Preserve metadata on standard entries:** partial update is unsupported. If `attributes` or `users` are not provided when updating the value, they are cleared, and `value` must always be provided. Users are resource paths `users/{user_id}`, not bare user IDs.
6. **Avoid lost updates:** a standard entry's `etag` is a server checksum that may be sent on update and delete requests to ensure the client has an up-to-date value before proceeding. The game itself may write the same entry while your tool runs. After a failed write, read the entry again. Store an operation ID in the same conditional write as the change, so a timeout cannot apply the same credit twice.
7. **Handle special values:** non-finite Luau numbers come back as tagged objects, for example `{"m": null, "t": "numeric", "v": "inf"}` for positive infinity, `"-inf"` and `"nan"` likewise. The guide does not say what happens when such an object is written back, so do not write it back blindly.
8. **Paginate and respect limits:** for larger data stores use the `maxPageSize` and `pageToken` query parameters. Data store requests are subject to additional throttling limits beyond the per-key-owner rate limit.
9. **Delete carefully:** deleting a standard entry sets its state to `DELETED`, and permanent deletion follows after 30 days. Ordered stores keep no versions, so deleting an ordered entry is permanent right away.

## Pitfalls
- Forgetting the universe ID, which the engine API does not need.
- Updating a standard entry with `{"value": ...}` only and silently clearing `attributes` and `users`.
- Overwriting a change the live game made between your read and your write.
- Treating tagged `inf`/`nan` objects as normal tables.
- Giving a support tool create or delete scopes it does not need.

The background has a Python example that credits currency once, using `etag` and an operation ID.

Background and sources: [references/background.md](references/background.md).
