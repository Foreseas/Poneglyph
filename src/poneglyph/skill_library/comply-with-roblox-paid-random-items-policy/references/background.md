# Comply with the Roblox paid random items policy — Background

## What counts
Paid random items are random items purchased directly or indirectly with Robux, including random items purchased with paid in-game currency. Examples: paying Robux to spin a prize wheel; paying Robux to buy gems or spin tickets spent at a prize wheel.

Randomized virtual rewards for completing an action that does not involve payment of Robux or other in-game currency do not require odds disclosure, for example a key found in the world that opens a chest.

## Treatments for restricted players
When `ArePaidRandomItemsRestricted` is true, the user cannot interact with paid random item generators, through Robux directly or currency bought with Robux. Creators must apply one of these:
| Treatment | Example |
| --- | --- |
| Unpaid, earnable path | mystery eggs granted free at gameplay milestones |
| Pre-determined, non-random order disclosed before purchase | first spin always 5 gems, second always 10 gems |
| Direct guaranteed purchase priced on expected value | sword with 5% odds in a 10 Robux lootbox offered for 200 Robux |
| Remove or hide | replace a prize wheel with a direct-purchase shop |
| Block purchase with error message | "Sorry, this item is unavailable for users in your region" |
| Remove the user from those parts of the game | teleport them away |

## Trading
When `IsPaidItemTradingAllowed` is true, the user can trade virtual items purchased with game currency or Robux. Otherwise creators must not allow trading of paid random item outcomes or other paid items.

## PolicyService errors
- Instance was not a player.
- Players not found.
- This method cannot be called on the client for a non-local player.
- GetPolicyInfoForPlayerAsync is called too many times (more than 100, current setting, before an HTTP response comes back).

## Client-changeable values
Attributes set on the Player from the server replicate to the client and are convenient for UI, but a client can change what its own UI shows. The server must check `ArePaidRandomItemsRestricted` again before processing a purchase or granting a paid random outcome.

## Overlap
A separate economy skill mentions paid random item disclosure in one step. This skill covers the compliance rules in full.

## Sources
- https://create.roblox.com/docs/production/monetization/paid-random-items
- https://create.roblox.com/docs/reference/engine/classes/PolicyService
