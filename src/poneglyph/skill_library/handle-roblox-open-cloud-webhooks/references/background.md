# Handle Roblox Open Cloud webhooks — Background

## Workflow
Webhooks send data to your endpoint as soon as an event occurs, instead of requiring you to poll an API. Roblox fully supports webhook notifications for Discord and Slack; other third-party tools carry the risk of not receiving all notifications.

## Supported triggers
- Subscription: Resubscribed, Renewed, Refunded, Purchased, Cancelled (cancelled includes the reason).
- Compliance: Right to Erasure / Deletion Request.
- Commerce: Commerce Product Order Refunded (refund or cancellation); Commerce Product Order Paid (duplicate events possible, deduplicate by the unique commerce order ID).
- Refunds: Transaction Refunded, covering developer products, passes, private servers and paid access, not subscriptions. The `EventPayload` includes the buyer's user ID, product type and product ID, the Robux amount (the product's original price, not the amount paid), the universe and place, the transaction or receipt ID, and the refund time. Passes or avatar items refunded through Customer Service are revoked automatically; developer product benefits exist only in experience code and must be removed from save data, as must extra functionality granted beyond a pass or item.
- Experiments: Early Harm Detection during the first 24 hours.

## Configuration
Creator Hub > experience > Configurations > Webhooks > Add Webhook. Fields: URL, name, optional secret, triggers. Up to 5 webhooks in total. Group-owned games: only group owners can configure and receive webhook notifications. If webhooks handle personal data, comply with applicable data protection regulations.

## Custom endpoint requirements
- Publicly accessible.
- Handles POST requests.
- Responds with a 2XX response within 5 seconds.
- Handles HTTPS requests.

## Delivery failure retry policy
On failure Roblox retries 5 times using a fixed window size. After 5 failed attempts it stops and assumes the URL is no longer valid; update the configuration with a reachable URL.

## Signature
Header (custom endpoints) or footer (third-party servers): `t=<timestamp>,v1=<signature>`. Without a secret only `t=<timestamp>`.

Custom endpoints:
1. Extract `t` and `v1`.
2. Base string: timestamp as string, `.`, JSON string of the request body.
3. HMAC-SHA256 with the secret as key, converted to Base64.
4. Compare with `v1`.
5. Replay protection (optional in the docs, recommended here): reject timestamps outside a window in both directions; the docs give 10 minutes as an example.

The sample server multiplies the timestamp by 1000 and compares it with `Date.now()`, using a 300 second window; it returns 403 for expired requests and 401 for a wrong signature. The sample checks only timestamps in the past.

Third-party servers: extract the timestamp from the `Timestamp` footer and the message body, concatenate timestamp, `.` and the message body, then HMAC-SHA256 and Base64 as above.

## Payload schema
Fixed fields: `NotificationId` (string; the same ID twice is a duplicate), `EventType` (string), `EventTime` (string). Variable: `EventPayload` (object).

Right to erasure example:
```json
{
  "NotificationId": "string",
  "EventType": "RightToErasureRequest",
  "EventTime": "2023-12-30T16:24:24.2118874Z",
  "EventPayload": {
    "UserId": 1,
    "GameIds": [1234, 2345]
  }
}
```

Sample notification from Test Response: `EventType` is `SampleNotification` and `EventPayload` contains `UserId`.

## Availability
The right-to-erasure automation guide warns that scripts handling messages should keep running; if the device goes offline, missed messages must be managed manually.

## Node.js example
Adapted from the signature verification and erasure handling in the Roblox sample "Extracting PII from Payload" (see the license note below). It needs Node.js with the built-in `node:sqlite` module. Put an HTTPS-terminating proxy in front of the loopback listener. A separate worker, not shown, must read rows from `jobs`, carry them out idempotently and mark them done. Before production, confirm with Test Response that deliveries arrive as `application/json`.

```javascript
const crypto = require("crypto");
const http = require("http");
const { DatabaseSync } = require("node:sqlite");

const secret = process.env.ROBLOX_WEBHOOK_SECRET;
if (!secret) throw new Error("ROBLOX_WEBHOOK_SECRET is required");
const WINDOW_S = 300;
// start place ID -> universe ID, only for your own games
const UNIVERSES = new Map([[1234, 5678]]);

const db = new DatabaseSync("webhooks.db");
db.exec("PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;");
db.exec("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, type TEXT, job TEXT NOT NULL, done INTEGER DEFAULT 0)");
// one row holds both the dedupe key and the job, so the insert is atomic
const insert = db.prepare("INSERT INTO jobs (id, type, job) VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING");

const isId = (n) => Number.isSafeInteger(n) && n > 0;
const isStr = (s) => typeof s === "string" && s.length > 0;

function toJob(n) {
  if (!n || typeof n !== "object" || !isStr(n.NotificationId) || !isStr(n.EventType) || !isStr(n.EventTime)) return null;
  const p = n.EventPayload;
  if (!p || typeof p !== "object" || Array.isArray(p)) return null;
  if (n.EventType === "SampleNotification") return { kind: "noop" };
  if (n.EventType === "RightToErasureRequest") {
    if (!isId(p.UserId) || !Array.isArray(p.GameIds) || !p.GameIds.every(isId)) return null;
    const universes = p.GameIds.filter((g) => UNIVERSES.has(g)).map((g) => UNIVERSES.get(g));
    const unmapped = p.GameIds.filter((g) => !UNIVERSES.has(g));
    return { kind: "erase", userId: p.UserId, universes, unmapped };
  }
  // Other event types: keep for review until you add handlers with their real field names.
  return { kind: "review", payload: p };
}

http.createServer((req, res) => {
  const reply = (code) => { res.writeHead(code); res.end(); };
  if (req.method !== "POST" || req.url !== "/roblox-webhook") return reply(404);
  const type = String(req.headers["content-type"] || "").split(";")[0].trim().toLowerCase();
  if (type !== "application/json") return reply(415);
  const m = /^t=(\d{1,12}),v1=([A-Za-z0-9+/=]+)$/.exec(String(req.headers["roblox-signature"] || ""));
  if (!m) return reply(401);
  const chunks = []; let size = 0;
  req.on("data", (c) => { size += c.length; if (size > 65536) req.destroy(); else chunks.push(c); });
  req.on("end", () => {
    const raw = Buffer.concat(chunks);
    const want = Buffer.from(crypto.createHmac("sha256", secret).update(m[1] + ".").update(raw).digest("base64"));
    const got = Buffer.from(m[2]);
    if (want.length !== got.length || !crypto.timingSafeEqual(want, got)) return reply(401);
    if (Math.abs(Date.now() / 1000 - Number(m[1])) > WINDOW_S) return reply(403);
    let n, job;
    try { n = JSON.parse(raw.toString("utf8")); job = toJob(n); } catch { return reply(400); }
    if (!job) return reply(400);
    try { insert.run(n.NotificationId, n.EventType, JSON.stringify(job)); }
    catch (e) { console.error("webhook store failed", e.code || "unknown"); return reply(503); }
    reply(200);
  });
}).listen(8080, "127.0.0.1");
```

Notes for the worker:
- Delete handled rows' contents promptly; keep the ID only as long as you need duplicate protection.
- For commerce and refund events, read the `EventType` string and ID field names from a real delivery or the current docs before writing a handler. Enforce uniqueness on (order ID, event type) for commerce and on the original transaction or receipt ID for refunds, because different notifications can describe the same order.
- A persistent 4xx or 5xx makes Roblox give up after its retries, so alert on rejections and on unmapped start place IDs.

## Sources
- Roblox Creator Docs, Webhook notifications: https://create.roblox.com/docs/cloud/webhooks/webhook-notifications
- Roblox Creator Docs, Automate right to erasure: https://create.roblox.com/docs/cloud/webhooks/automate-right-to-erasure

## Attribution
Based on the Roblox Creator Documentation pages listed above (https://github.com/Roblox/creator-docs), prose licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) and adapted here. The Node.js example adapts parts of the sample "Extracting PII from Payload" from the webhook notifications page, used under the MIT license:

Copyright (c) 2023 Roblox Corporation

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
