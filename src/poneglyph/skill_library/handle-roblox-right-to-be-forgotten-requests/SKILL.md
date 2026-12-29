---
name: handle-roblox-right-to-be-forgotten-requests
description: "use this when a Roblox game must delete a user's data after a right-to-be-forgotten or right-to-erasure request — configuring automated RTBF deletion templates with the {UserId} token in the Data Stores Manager or the Open Cloud Configs API, handling the Right to Erasure creator webhook, removing keys with RemoveAsync in standard and ordered data stores, and checking that older versions and data outside templates are gone (Löschanfrage, Datenschutz, Recht auf Vergessenwerden, Nutzerdaten löschen, Spielerdaten löschen, DSGVO, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-26 (markdown versions of the pages): cloud-services/data-stores/right-to-be-forgotten (templates, eligibility, Data Stores Manager steps, Configs API, best practices), production/publishing/RTBF-and-creators (daily messages, automation order, creator responsibility), cloud/webhooks/automate-right-to-erasure (webhook payload, secret and signature, Open Cloud delete calls), reference/engine/classes/GlobalDataStore (RemoveAsync tombstone, older versions, ordered stores, 30 days), cloud-services/data-stores/best-practices (automated RTBF preferred, webhook fallback), cloud-services/data-stores/versioning-listing-and-caching (UseCache = false). 2026-12-29: RemoveAsync semantics and data store error codes (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no RTBF template, webhook or deletion was configured or tested on a real game; not legal advice"
  resources: "references/background.md"
  tags: "roblox, rtbf, right-to-erasure, privacy, datastore, deletion, luau"
  example-task: "In a Roblox game, set up deletion for player data stored as User_<UserId> in PlayerData and AllTimeScores, and add a custom step for a store whose keys do not follow a static pattern."
---
# Handle Roblox right-to-be-forgotten requests

## When to use / not
- Use when setting up how a game deletes a user's personal data after an RTBF (right to be forgotten) or right-to-erasure request.
- Use when choosing between automated RTBF deletion templates and a custom webhook workflow, or when checking that deletions really happened.
- Not for restoring or inspecting old versions for support requests (see `restore-roblox-data-store-versions`).
- Not for legal advice; the docs describe Roblox tooling, and the creator remains responsible for deleting the covered personal data.
- Never assume `RemoveAsync` on a standard data store erased earlier versions right away, and never run deletion code while the player's session can still save.

## Steps
1. **Know how requests arrive:** Roblox sends a daily automated message listing RTBF requests and affected games, even if automation is configured. Creators stay responsible for permanently deleting all personal data covered by a request.
2. **Prefer automated RTBF:** define deletion templates that tell Roblox which keys or data stores belong to a user. Up to 100 templates per game. Eligible entries are in a standard or ordered data store, contain the UserId in the `Name` or `Scope`, and match a static pattern such as `User_{UserId}`. Deleting an entire data store is supported for standard data stores only.
3. **Configure in the Data Stores Manager:** Creator Dashboard > game > **Configurations** > **Data stores manager** > **RTBF Deletion** > **Create Template**; choose **Standard Data Store**, **Standard Key** or **Ordered Key**; enter the pattern with `{UserId}` (case-sensitive).
4. **Or use the Open Cloud Configs API:** store templates in the JSON config `user_data_templates` (key templates need `data_store_type` `STANDARD` or `ORDERED`, `data_store_name`, `key_pattern`, optional `scope_pattern`; data store templates support `STANDARD` only). The API key needs `universe:read` and `universe:write`. Flow: overwrite the draft, review it, publish with `Immediate`, then read the live config. If `scope_pattern` is omitted or blank it defaults to `global`.
5. **Use the webhook for the rest:** if data is stored outside data stores, the schema is not supported by templates, or custom logic is needed, configure a creator webhook with the **Right to Erasure Request** trigger. The payload contains the user ID and the Start Place IDs of the games the user joined. Set a webhook secret and verify the `Roblox-Signature` (HMAC-SHA256) and timestamp; the sample rejects messages older than a 300-second window. The sample deletes entries through the Open Cloud data store APIs, which needs **Delete Entry** for standard data stores and **Write** for ordered data stores.
6. **Design keys for deletion:** build keys from static patterns containing the UserId, never from display names.
7. **Understand `RemoveAsync`:** on a standard data store it marks the key deleted with a tombstone; `GetAsync` returns `nil`, but older versions stay accessible through `ListVersionsAsync` and `GetVersionAsync` until they expire. Removed objects are permanently deleted after 30 days. On an `OrderedDataStore`, which has no versioning, `RemoveAsync` permanently deletes the key.
8. **Fence off writes before custom erasure:** accept only authorized erasure jobs. Before deleting, block new sessions and saves for that user on every server, let in-flight writes finish, and invalidate old sessions. A local online check is not enough. Recheck the job's authorization and your lock before each deletion; if the lock expired, acquire it again and recheck authorization first.
9. **Erase each target separately:** list every exact store, scope and key pattern. Never delete by substring match, which can hit other users' IDs. Retry only transient errors (throttling and the codes marked "try again later") with capped backoff; stop on permanent argument, access and configuration errors such as 101–107, 401–403, 509 and 511–513. After a failed removal the outcome can be unknown, so read the key again without cache. Report "removed" separately from "already absent", using the previous value that `RemoveAsync` returns. Memory stores are not covered by the RTBF template docs; handle them explicitly or rely on their expiration.
10. **Verify:** re-read every key with `DataStoreGetOptions.UseCache = false` and report success only when all targets were confirmed. `nil` confirms only that no current value exists; track older versions and external copies separately. Test the flow in a separate test game with a dummy account. When an RTBF request appears in Roblox messages, verify that the corresponding data is removed within 30 days.

## Pitfalls
- Writing `{userId}` instead of the case-sensitive `{UserId}`.
- Keys built from names or other values that change.
- Forgetting ordered leaderboard keys, secondary stores, or data outside data stores.
- A returning or online player whose session saves the data again after deletion.
- Treating a tombstone as proof that older versions are already gone.
- Ignoring the daily RTBF message because automation exists.

The background contains an erasure module that takes an authorized job and is limited to a test game until you configure it.

Background, full code example and sources: [references/background.md](references/background.md).
