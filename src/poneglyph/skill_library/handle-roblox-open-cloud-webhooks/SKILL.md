---
name: handle-roblox-open-cloud-webhooks
description: "use this when Roblox should notify your own server or a chat tool about events — configuring Open Cloud webhooks on the Creator Dashboard (Configurations > Webhooks, up to 5, secret, triggers such as right to erasure, subscription, refund and commerce events), meeting custom endpoint requirements (public HTTPS POST, 2XX within 5 seconds), verifying the roblox-signature header (t= timestamp, v1= HMAC-SHA256 Base64 of timestamp.body), rejecting replays, and deduplicating by NotificationId (Webhook, Signatur, Open Cloud, Löschanfrage, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): cloud/webhooks/webhook-notifications (triggers, dashboard setup, endpoint requirements, retry policy, test notification, signature format and verification, replay window, payload schema, duplicates) and cloud/webhooks/automate-right-to-erasure (third-party footer format, offline warning). 2026-12-29: webhook security, duplicate and refund rules and the start place to universe mapping compared in creator-docs c8bbcdb."
  not-checked: "no endpoint was deployed and no Roblox webhook delivery was received; the Node.js example was only exercised locally with made-up signed requests; the job worker is not included; field names of commerce and refund events were not checked"
  resources: "references/background.md"
  tags: "roblox, open-cloud, webhooks, signature, hmac, right-to-erasure, refunds, idempotency"
  example-task: "Receive Right to Erasure and refund webhooks on a small HTTPS server, verify that they came from Roblox, and process each notification only once."
---
# Handle Roblox Open Cloud webhooks

## When to use / not
- Use when Roblox should push event notifications (right to erasure requests, subscription changes, refunds, commerce orders, experiment harm) to your endpoint, Discord or Slack.
- Use when verifying that a webhook request came from Roblox and handling retries and duplicates.
- Not for deleting player data inside the game itself (see `handle-roblox-right-to-be-forgotten-requests`).
- Not for calling Open Cloud APIs from outside, such as publishing places (see `publish-a-roblox-place-with-open-cloud-in-ci`).
- Never process a webhook payload before checking the signature. Roblox makes the secret optional, but require one for any handler that changes state (erasure, refunds, orders).
- Never assume each notification arrives exactly once; retries and duplicate events are possible.

## Steps
1. **Configure the webhook:** on Creator Hub select the experience, open **Configurations** > **Webhooks**, click **Add Webhook**, enter the URL and a name, add a secret (optional in the form, required here for state-changing handlers), choose one or more supported triggers, optionally use **Test Response**, and save. Up to 5 webhooks can be configured. For group-owned games, only group owners can configure and receive webhook notifications.
2. **Know the triggers:** subscription resubscribed, renewed, refunded, purchased and cancelled; right to erasure / deletion request; commerce product order paid or refunded; transaction refunded (developer products, passes, private servers, paid access, not subscriptions); early harm detection for experiments.
3. **Meet the endpoint requirements:** a custom endpoint must be publicly accessible, handle POST and HTTPS requests, and respond with a 2XX response within 5 seconds. If your app listens on plain HTTP, terminate HTTPS in front of it (reverse proxy or load balancer) and keep the HTTP port off the public network.
4. **Expect retries:** when delivery fails, Roblox retries 5 times using a fixed window size; after that it stops and assumes the URL is no longer valid, so the configuration must be updated with a reachable URL.
5. **Verify the signature:** with a secret, custom endpoints receive a `roblox-signature` header of the form `t=<timestamp>,v1=<signature>`; without a secret it only contains `t=<timestamp>`. Build `timestamp + "." + JSON body`, compute HMAC-SHA256 with the secret, Base64-encode it, and compare with `v1`. For third-party servers the signature is in the footer.
6. **Reject replays:** require exactly one integer timestamp and reject requests too far in the past or the future. The docs give 10 minutes as an example and the sample server uses 300 seconds; prefer the tighter 300 seconds and confirm that retried deliveries still carry a fresh timestamp.
7. **Validate, store, then acknowledge:** check content type, keep the raw body for the signature, and validate `NotificationId`, `EventType`, `EventTime` and `EventPayload`. In one durable, atomic write, record the `NotificationId` with the job to do. Return 2XX only after that write succeeds or when the ID is already stored; return an error if storage fails. A worker processes stored jobs later. Do not log personal payload data such as user IDs.
8. **Handle the event:** for right to erasure, `GameIds` are start place IDs; map them to your allowed universe IDs before deleting. Key commerce jobs by order ID plus event type, and handle paid and refunded orders separately. Match transaction refunds to the original transaction by its transaction or receipt ID. Remove developer product benefits from save data yourself; passes refunded through Customer Service are revoked automatically, but extra perks your game grants on top of them are yours to remove.
9. **Test:** **Test Response** sends a `SampleNotification` with the triggering user's ID, and with a secret it also generates a `roblox-signature`.

## Pitfalls
- Parsing the body and re-serializing it before verifying, if the framework changes the JSON text; the signature covers the JSON string of the request body.
- Doing slow work before returning 2XX, so delivery exceeds 5 seconds and is retried.
- Granting or removing benefits twice because a retried notification was processed again.
- Forgetting that a webhook secret is only useful if the endpoint actually checks the signature.

Background, Node.js example and sources: [references/background.md](references/background.md).
