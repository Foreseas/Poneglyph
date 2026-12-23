---
name: secure-websocket-connections
description: "Use this when adding or reviewing WebSocket or Socket.IO endpoints. Covers Origin checking against cross-site WebSocket hijacking, authenticating the handshake without tokens in URLs, per-message authorization, message size and rate limits, idle timeouts and proxy settings."
metadata:
  version: "1.0.1"
  tags: "websocket, cswsh, socket-io, origin-check, realtime, authentication, rate-limit"
  example-task: "Our chat uses cookies for the WebSocket handshake and no Origin check; a pentest showed another site can read messages. Fix it and add limits."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Secure websocket connections

## Decision table

| Situation | Do |
| --- | --- |
| Cookie-authenticated handshake | verify Origin header against an allow-list (CSWSH); SameSite does not cover all cases |
| Token auth | send a short-lived ticket obtained via authenticated POST, or first message auth; avoid long-lived tokens in the URL |
| Each message | authorize the action (room membership) on the server, not only at connect |
| Abuse | max frame/message size, messages per second per connection, idle timeout |

## Commands and code

```javascript
const wss = new WebSocketServer({ noServer: true, maxPayload: 64 * 1024 });
server.on('upgrade', (req, socket, head) => {
  if (!ALLOWED.has(req.headers.origin)) { socket.destroy(); return; }
  const user = authFromCookie(req); if (!user) { socket.destroy(); return; }
  wss.handleUpgrade(req, socket, head, ws => wss.emit('connection', ws, req, user));
});
// nginx: proxy_read_timeout 3600s; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; (before 1.29.7 also proxy_http_version 1.1)
```

## Pitfalls

- Browsers do not apply CORS to WebSockets; without an Origin check any site can open an authenticated socket.
- Sessions revoked after connect keep working on open sockets; re-check periodically or close sockets on logout.
- Default proxy read timeouts (often 60s) silently drop idle sockets; add ping/pong heartbeats.
- Broadcast fan-out without backpressure lets one slow client consume memory; drop or disconnect slow consumers.
