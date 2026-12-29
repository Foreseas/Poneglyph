# Manage Roblox data stores with Open Cloud — Background

## Use cases named in the docs
- A customer support portal that lets the team modify user inventories or issue refunds.
- Global leaderboards displayed on an external website.
- Schema updates with scripts that read entries from the current data store, map them to the new schema, and write them to a new data store.

## Differences from the Engine API
- Universe ID: Open Cloud APIs are stateless and can come from anywhere, so the universe ID must always be provided.
- Separate permissions for creating and updating: `SetAsync` creates missing entries, while Open Cloud create and update methods are separate. A support tool can be allowed to edit an existing profile but not create a new one.
- Data serialization: the engine API serializes automatically; Open Cloud callers generate and parse JSON themselves.

## Non-finite numbers
- Positive infinity: `{"m": null, "t": "numeric", "v": "inf"}`
- Negative infinity: `{"m": null, "t": "numeric", "v": "-inf"}`
- NaN: `{"m": null, "t": "numeric", "v": "nan"}`

## Endpoints (standard data stores)
| Method | Purpose | Notes |
| --- | --- | --- |
| GET .../data-stores | List data stores | scope `universe-datastores.control:list` |
| GET .../data-stores/{ds}/entries | List entries | pagination |
| POST .../data-stores/{ds}/entries?id=... | Create entry | 400 if the entry exists; id 1-50 characters |
| GET .../data-stores/{ds}/entries/{entry} | Get entry | |
| PATCH .../data-stores/{ds}/entries/{entry} | Update entry | partial update unsupported; attributes or users cleared if not provided; value always required; `allowMissing` creates if not found |
| DELETE .../data-stores/{ds}/entries/{entry} | Delete entry | marks state DELETED; permanent deletion after 30 days; 404 if missing |
| POST .../entries/{entry}:increment | Increment | existing value and amount must be integers |
| GET .../entries/{entry}:listRevisions | List revisions | |

Ordered data stores use `universes/{universe}/ordered-data-stores/{ods}/scopes/{scope}/entries`; the leaderboard example lists with `orderBy=value desc`. An ordered entry has only `path`, `id` and a numeric `value` (no attributes, users, etag or state). Its DELETE simply deletes the entry; the engine reference states that removing an ordered key is permanent because ordered stores have no versioning.

## etag (standard entries)
The `etag` checksum is computed by the server based on the value of other fields, and may be sent on update and delete requests to ensure the client has an up-to-date value before proceeding.

## Concurrency note
The guide example reads each entry, changes a field and writes it back. Sending the `etag` from the read makes the server check that nothing changed in between. The reference gives no status code for a mismatch, so after any failed write this example reads again: an unchanged `etag` stops the run, a changed one leads to a fresh attempt.

The operation ID protects the retry only while it stays in the entry. Game servers must preserve `appliedOps` when they save, and must not overwrite the entry with stale session data. Bound or archive that list in a real schema.

```python
import json, os, time, urllib.error, urllib.request

def tagged(v):
    if isinstance(v, dict):
        return (v.get("t") == "numeric" and "m" in v) or any(map(tagged, v.values()))
    return isinstance(v, list) and any(map(tagged, v))

def credit(universe, user_id, op_id, amount):
    """op_id must be fixed before the first attempt and reused on manual reruns."""
    if type(amount) is not int or not 0 < amount <= 1000:
        raise ValueError("amount out of range")
    url = (f"https://apis.roblox.com/cloud/v2/universes/{int(universe)}"
           f"/data-stores/Inventory/entries/{int(user_id)}")

    def call(method, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "x-api-key": os.environ["API_KEY"], "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.load(resp)

    failed = None
    for attempt in range(4):
        entry = call("GET")
        value = entry.get("value")
        if entry.get("state") == "DELETED" or not entry.get("etag") or not isinstance(value, dict):
            raise ValueError("entry missing or unusable")
        if tagged(value) or tagged(entry.get("attributes")):
            raise ValueError("tagged non-finite value present; review manually")
        cur, ops = value.get("currency"), value.get("appliedOps", [])
        if type(cur) is not int or not 0 <= cur <= 10**12 or not isinstance(ops, list):
            raise ValueError("unexpected value shape")
        if op_id in ops:
            return "already applied"
        if failed and entry["etag"] == failed[0]:
            raise failed[1]
        value["currency"] = cur + amount
        value["appliedOps"] = ops + [op_id]  # same conditional write
        body = {"value": value, "etag": entry["etag"]}
        body.update({k: entry[k] for k in ("attributes", "users") if k in entry})
        try:
            call("PATCH", body)
            return "applied"
        except (OSError, ValueError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code in (401, 403, 404):
                raise
            failed = (entry["etag"], e)
            time.sleep(2 ** attempt)
    raise RuntimeError("outcome unknown; rerun later with the same op_id")
```

## Sources
- https://create.roblox.com/docs/cloud/guides/data-stores
- https://create.roblox.com/docs/cloud/reference/features/storage
- https://create.roblox.com/docs/reference/engine/classes/GlobalDataStore
