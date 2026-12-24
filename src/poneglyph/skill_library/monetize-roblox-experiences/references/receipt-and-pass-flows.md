# Receipt and pass flows

## Choosing the right product

| Player should get | Product | Grant rule |
| --- | --- | --- |
| Permanent VIP tag or access to a zone | Pass | Runtime benefit derived from live ownership; do not save the "owns" fact. |
| Permanent stat upgrade purchased once | Pass, if it is not saved as an item/currency and not tradeable | Recompute effective stats from live ownership; `Owned` gates permanent effects. |
| 100 coins, a potion, ammo, a one-use boost | Developer product | Each receipt grants once; the currency/item is saved. |
| An item the player can trade or keep after refund/trial ends | Developer product | Grant as an owned item in data, not as a live pass benefit. |

Passes can be sold again and can end (trial, refund, removal from inventory), so a
saved pass benefit outlives the entitlement. Developer products have durable receipt
records and are repeatable.

## Receipt state machine

`ProcessReceipt` returns `Enum.ProductPurchaseDecision.PurchaseGranted` or
`NotProcessedYet`. Roblox retries a receipt until it receives `PurchaseGranted`.
The callback can run again on the same or another server after a restart/rejoin.

For one receipt ID, the safe state progression is:

```text
OPEN
  -> reward applied in memory + PurchaseId recorded in memory (not yet saved)
  -> save succeeds -> PURCHASE_GRANTED (record is durable)

OPEN -> reward applied in memory + PurchaseId recorded -> save fails
  -> return NotProcessedYet
  -> retry sees PurchaseId already in this server's memory
     -> do not apply reward again; attempt save again
     -> save succeeds -> PURCHASE_GRANTED

OPEN -> profile not loaded, player gone, or data load failed
  -> return NotProcessedYet (no grant)
```

At the top of the handler, a `PurchaseId` found in the player's *saved* record means
grant it no more; return `PurchaseGranted`. If it is recorded in memory but not yet
successfully saved, retry the save before returning `PurchaseGranted`. This requires
session locking or another single-writer guarantee; otherwise the in-memory copy may
not be the newest record. See the data persistence skill.

Receipt information includes the purchasing `PlayerId`, `ProductId`, and
`PurchaseId` (plus currency and place details). Do not grant to the local player or
to a player whose UserId does not match. `Players:GetPlayerByUserId(receiptInfo.PlayerId)`
is the normal lookup. If the player is not in this server, return `NotProcessedYet`;
Roblox retries when conditions allow. The single owning script should wait for a
loaded, non-errored profile and should not yield forever if the player leaves: that
delays all other receipts for the server.

Each product ID maps to one server-side grant function. Keep those functions
idempotent under the receipt check (they should only be called after the PurchaseId
has been checked) and return success/failure clearly. Marketplace product history is
not automatically stored by Roblox per user; your record is the dedupe ledger.

## Pass ownership: what each API means

| Check | Returns | Use it for |
| --- | --- | --- |
| `UserOwnsGamePassAsync(userId, passId)` | whether the player has access now; `true` during a free trial | temporary access checks on join/spawn/before use |
| `GetPassOwnershipAsync(player, passId)` | `Owned` (bought), `Active` (bought or trial), trial start/end when active | deciding whether to grant a permanent/saved reward |

On the client, `GetPassOwnershipAsync` can only query the local player. On the
server, it can query any player. Always wrap marketplace calls in `pcall`; if the
call failed, deny rather than guessing ownership.

Free-trial behavior (docs read 2026-12-24; started 2026-12-02 for passes that have
it enabled, new passes default disabled):

- A trial lasts one game session; a player gets one trial per pass and only one
  active trial at a time.
- `UserOwnsGamePassAsync` returns `true` while the trial is active.
- Starting a trial fires `PromptGamePassPurchaseFinished` with `purchaseSuccess = true`,
  just like buying.
- No event fires when a trial ends; ownership checks then return `false`. Re-check at
  the point access matters. Roblox caches internally, so repeated checks are not
  necessarily expensive.
- Apply pass benefits at runtime from a live check, not by writing them into data.
  If you already saved pass-granted benefits, you must remove only items known to
  have come from that pass; never remove an item a player might have earned/traded.
- For gifts, check the recipient's `Owned` (not just `Active`) so a trial user can
  receive the pass. New code should sell tradeable items as developer products.

## Store data flow

1. Server configuration: `productId -> { kind = "pass"|"product", grants... }`.
2. Client fetches display data with `GetProductInfo` for each visible ID (respecting
   rate limits; cache per session) or receives a server-built catalog DTO.
3. Client renders name, description, icon, price, sale status, and owned/active state.
   Do not send price/quantity back as trustworthy data; only the product ID and
   action intent.
4. Client prompts:
   - `PromptProductPurchase(player, productId)` for a developer product;
   - `PromptGamePassPurchase(player, passId)` for a pass (after a live ownership check).
5. Product: server `ProcessReceipt` grants and saves.
   Pass: the prompt/trial event prompts a live ownership refresh; server applies
   runtime benefits. Re-apply on next spawn as needed.
6. The server updates replicated state; the client shows the confirmed result.

Use `MarketplaceService.PromptProductPurchaseFinished` only as a UI hint (for
example, close a spinner); the authoritative product result is the receipt callback.

## Ranking and recommendations

Product intelligence APIs can personalize order:

- `RankProductsAsync(productIdentifiers)` accepts a list of
  `{ InfoType = Enum.InfoType.GamePass | Enum.InfoType.Product, Id = number }` and
  returns a ranked list with product info. It has a strict rate limit; load once at
  join, not on every open.
- `RecommendTopProductsAsync(productTypes)` returns up to 50 items for the user.
  The docs say it returns an empty list if there have been no sales in the past
  28 days, and any passes already owned are excluded (passes docs). Handle empty
  results with your normal catalog.
- Both are presentation ordering. Your product IDs, prices, and grant logic remain
  server-owned. Wrap calls in `pcall`; missing/empty recommendations should not
  break the store.

## Listing and policy notes

- A developer product sold outside the game must be **Listed** and have a correct
  `ProcessReceipt` implementation. Roblox can flag a listed product and remove it
  from external surfaces while the callback needs a fix. Passes must also be Listed
  to appear externally but do not use the `ProcessReceipt` report.
- The developer-products and passes docs read on 2026-12-24 state that cross-game
  developer-product and pass sales were disabled starting 2026-05-30. Verify current
  policy before relying on cross-game sales.
- Prices shown in the client come from the product info/price display; price
  optimization may personalize prices, so never hard-code the Robux amount in the
  grant logic. `receiptInfo` contains the actual Robux amount paid if you need it
  for analytics.
- Free trials and recommendations require a published, accessible game and product
  configuration in Creator Hub; local Studio tests do not prove live behavior.

## Test matrix

| Scenario | Expected |
| --- | --- |
| Same receipt callback called twice | One reward, both return `PurchaseGranted` once durable |
| Grant applied, save fails | Return `NotProcessedYet`; retry does not re-add reward; save succeeds eventually |
| Player offline when receipt is processed | Return `NotProcessedYet`; grant when player is available |
| Profile failed to load | No grant, no overwrite of real data |
| Unknown ProductId | Log, no false grant; decide retry policy |
| Pass owner joins/spawns | Runtime benefits applied from live ownership |
| Trial user starts, plays, trial ends | Temporary benefits while active; no permanent reward saved |
| Trial start signal fires | Refresh ownership; do not grant permanent effect on signal alone |
| Pass refunded/removed | Permanent benefit stops at next live check / spawn |
| Product info call fails | Store still usable, clear error, no crash |
| Rapid double click on purchase button | Prompt not duplicated or UI safely ignores extra input |
