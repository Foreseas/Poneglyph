# Sources

Roblox Creator Hub documentation, read 2026-12-24:

- [Passes](https://create.roblox.com/docs/production/monetization/passes)
  — pass ownership checks, prompt events, free trials (docs state the free-trial
  rollout date of 2026-12-02), trial handling, gifting/trading, analytics
- [Developer products](https://create.roblox.com/docs/production/monetization/developer-products)
  — product IDs, prompting, `ProcessReceipt`, external sales and listing, receipt
  analytics, ranking/recommendations
- [Player data and purchasing systems](https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing)
  — `ReceiptProcessor` approach, purchase confirmation only after save, session-lock relationship
- [Securing the client-server boundary](https://create.roblox.com/docs/scripting/security/client-server-boundary)
  — marketplace purchases are validated on the server; `ProcessReceipt`; never trust
  `PromptProductPurchaseFinished` as proof
- [Data store best practices](https://create.roblox.com/docs/cloud-services/data-stores/best-practices)

Open-source examples inspected on 2026-12-24:

- [Skekdog/Imperium](https://github.com/Skekdog/Imperium) demonstrates pass-related
  features in a shipped game and ProfileService-backed data; its README notes the
  codebase is imperfect. The repository was inspected for product/data patterns, not
  receipt-correctness.
- [thegamerbay/simple-roblox-game](https://github.com/thegamerbay/simple-roblox-game)
  shows a server-validated upgrade shop using player attributes and remote functions.

Time-sensitive policy: free trials, cross-game sales, recommendation eligibility, and
Robux payout/analytics rules change. The skill records what the docs said on
2026-12-24; re-check Creator Hub before launch.
