---
name: monetize-roblox-experiences
description: Implement Roblox passes and developer products with correct purchase flows, idempotent receipt processing, free-trial-aware pass access, and clear store UX. Use when adding Robux purchases, a shop, VIP passes, currency packs, or purchase receipt handling to a Roblox game.
metadata:
  version: "1.0.0"
  tags: "roblox-monetization, monetization, gamepass, developer-products, receipts, robux, shop"
  requires: "code-reading, code-editing"
  example-task: "Add a Robux coin pack and a permanent VIP pass to a Roblox game without double-granting purchases."
  resources: "references/receipt-and-pass-flows.md, references/sources.md"
---

# Monetize Roblox experiences

Choose the product type from what the player receives:

- **Pass** (game pass): a one-time Robux purchase for persistent privileges such as
  entry to an area, a permanent speed boost, or a VIP chat tag.
- **Developer product**: a repeatable purchase such as currency, potions, ammo, or a
  one-use boost.

Subscriptions, private servers, paid access, and engagement payouts are other
programs; scope them separately. Whatever the product, the server grants it and the
server records that it was granted. A client finishing a purchase prompt proves
nothing.

## Passes: check live access

Prompts are client calls (`MarketplaceService:PromptGamePassPurchase`), while the
server applies benefits. Check ownership when access matters—on join, on each
character spawn, and before a gated action—not once into a permanent flag.

Use `UserOwnsGamePassAsync(userId, passId)` for current access during a session.
As of the 2026 free-trial behavior, it also returns `true` while a trial is active.
Use `GetPassOwnershipAsync(player, passId)` when you must distinguish a purchase
from a trial: its `Owned` field means bought, `Active` means current access through
purchase or trial, and a trial also has start/end times. Grant permanent or saved
rewards only when `Owned` is true; apply trial benefits at runtime and let them end.

`PromptGamePassPurchaseFinished` also fires with `purchaseSuccess = true` when a
trial starts. Apply the same runtime benefits as on join; do not treat that signal
as proof of a permanent purchase. If a call fails, deny access and retry at the next
check rather than granting on a stale cache.

Selling an item that players can trade or keep after the pass ends belongs in a
developer product, not a saved pass grant. A refund or expired trial can remove pass
ownership even for a buyer.

## Developer products: process receipts idempotently

Create the product in the Creator Hub, use its asset ID, and prompt with
`PromptProductPurchase(player, productId)` (client side). One server script owns the
`MarketplaceService.ProcessReceipt` callback.

For every receipt:

1. Read `receiptInfo.PlayerId`, `receiptInfo.ProductId`, and `receiptInfo.PurchaseId`.
2. Find the online player and wait for a successfully loaded profile. If the player
   is unavailable or data failed to load, return `NotProcessedYet`.
3. If `PurchaseId` is already recorded as saved, return `PurchaseGranted` without
   granting again.
4. Otherwise grant the reward in server memory, record `PurchaseId`, persist the
   profile, and return `PurchaseGranted` only if the save succeeded. If the save
   failed, return `NotProcessedYet` so Roblox retries; the in-memory grant must not
   be applied twice on retry.
5. Unknown `ProductId` or unexpectedly shaped receipts: log and return
   `NotProcessedYet` for retryable cases; do not mark as granted without awarding.

Never use `PromptProductPurchaseFinished` to grant a developer product. It does not
mean the purchase succeeded. Keep the receipt ledger bounded or deduplicate it;
`PurchaseId` is the idempotency key, not the product ID or player ID.

## Show a clear store

Fetch `GetProductInfo(id, Enum.InfoType.GamePass or Enum.InfoType.Product)` for the
current name, description, price, and `IsForSale`; do not hard-code Robux prices or
assume all products are on sale. For a catalog, `GetDeveloperProductsAsync()` returns
a paged result. A price in the UI is information, not a price the client sends back
to the server; server logic uses its own product definitions.

Disable duplicate prompts while a purchase UI is open, show owned/active states for
passes, and show clear success or failure after the server result. Use
`RankProductsAsync` or `RecommendTopProductsAsync` for optional product ranking or
recommendations, loading once rather than per frame: the former is strictly rate
limited, and the latter returns up to 50 items and needs recent sales (the docs cite
28 days). These APIs improve ordering, not correctness; verify every grant from the
product ID and receipt.

## Verify

Test with Studio/local purchase flows and, for real money behavior, a published test
place. Call the receipt handler twice for one `PurchaseId`; simulate a save failure
after granting; simulate a player rejoining before the save. Check that the reward is
granted at most once and eventually recorded. Test pass ownership on join, respawn,
purchase, trial start/end (where available), expiry, and refund. Check that a failed
product info call leaves a usable store with a clear message and that buying an
on-sale product still validates through the server.

Read [receipt and pass flows](references/receipt-and-pass-flows.md) for a receipt
state machine, ownership/access matrices, store data flow, and notes on free trials
and external sales. Read [sources](references/sources.md) for the official docs.
