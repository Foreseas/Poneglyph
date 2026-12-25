---
name: secure-websocket-connections
description: "Use this when adding or reviewing WebSocket or Socket.IO endpoints. Covers Origin checking against cross-site WebSocket hijacking, authenticating the handshake without tokens in URLs, per-message authorization, message size and rate limits, idle timeouts and proxy settings."
metadata:
  version: "1.1.0"
  tags: "websocket, cswsh, socket-io, origin-check, realtime, authentication, rate-limit"
  example-task: "Our chat uses cookies for the WebSocket handshake and no Origin check; a pentest showed another site can read messages. Fix it and add limits."
  status: "verified"
  verified-by: "compared the decision table, framework defaults, limits, close codes and proxy settings against the OWASP WebSocket Security Cheat Sheet, RFC 6455, the IANA close code registry, the ws, Socket.IO, gorilla/websocket, Python websockets, Django Channels, Spring, ASP.NET Core, Rails and Phoenix docs, nginx, MDN and the AWS article on jitter; ran the Node example on ws 8.18.1 and 8.23.1 and the Python defaults on websockets 17.1"
  sources-checked: "2026-12-25"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without (version 1.0.1)"
  not-checked: "the other frameworks were read, not run; the ticket flow is an own example that was not executed"
---

# Secure websocket connections

## Decision table

| Situation | Do |
| --- | --- |
| Cookie-authenticated handshake | verify Origin header against an allow-list (CSWSH); SameSite does not cover all cases, sibling subdomains are the same site |
| Token auth | first message auth, or a short-lived ticket obtained via authenticated POST; avoid long-lived tokens in the URL |
| Each message | authorize the action (room membership) on the server, not only at connect |
| Abuse | max frame/message size, messages per second per connection, connections per user, idle timeout, close sockets that do not authenticate within about 10 s |

## Commands and code

```javascript
const wss = new WebSocketServer({ noServer: true, maxPayload: 64 * 1024 }); // default: 100 MiB
const logError = err => console.error('ws', err.message);
const refuse = (socket, status) => socket.end(`HTTP/1.1 ${status}\r\nConnection: close\r\n\r\n`);
server.on('upgrade', (req, socket, head) => {
  socket.on('error', logError);
  if (!ALLOWED.has(req.headers.origin)) return refuse(socket, '403 Forbidden');
  const user = authFromCookie(req); if (!user) return refuse(socket, '401 Unauthorized');
  socket.removeListener('error', logError);
  wss.handleUpgrade(req, socket, head, ws => wss.emit('connection', ws, req, user));
});
wss.on('connection', (ws, req, user) => {
  ws.on('error', logError); // without it one message over maxPayload ends the Node process for everyone
  ws.on('message', data => { /* parse in try/catch, check the shape, authorize for user, then act */ });
});
// nginx: proxy_read_timeout 3600s; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; (before 1.29.7 also proxy_http_version 1.1)
```

## Origin check by framework

| Stack | Default | Set |
| --- | --- | --- |
| Node `ws` | no check | check in the `upgrade` event as above; `verifyClient` is discouraged |
| Socket.IO | `cors` covers only HTTP long-polling, not WebSocket | `allowRequest: (req, cb) => cb(null, ALLOWED.has(req.headers.origin))`; lower `maxHttpBufferSize` (1 MB) |
| gorilla/websocket (Go) | rejects an Origin with another host, accepts a missing one, ignores the scheme | `CheckOrigin` with an exact set, never `return true`; `conn.SetReadLimit(65536)`, no limit otherwise |
| Python `websockets` | `origins=None` accepts every Origin | `origins=["https://app.example"]`; this also refuses a missing Origin unless the list contains `None` |
| Django Channels | no check unless wrapped | `AllowedHostsOriginValidator(...)` or `OriginValidator(app, ["https://app.example"])` |
| Spring | same origin only | `setAllowedOrigins("https://app.example")`, never `"*"` |
| ASP.NET Core | all origins allowed | `AllowedOrigins.Add("https://app.example")` |
| Rails Action Cable | only listed origins, plus localhost:3000 in development | `allowed_request_origins`; never `disable_request_forgery_protection` in production |
| Phoenix | compared with the endpoint `url` host if the header is present | keep `check_origin: true` or list origins; `false` leaves the hijacking open |

## Ticket flow

1. The page requests a ticket with an authenticated `POST` (session cookie, CSRF protection as usual).
2. The server stores a random value with user id and origin for 30 to 60 seconds and returns it.
3. The page opens `wss://app.example/ws?ticket=...`. The server fetches and deletes the ticket in one step (Redis: `GETDEL`), compares
   the origin and binds the user to the socket. A second use fails.
4. Keep the query string out of access logs. If that is not possible, send the token as the first message instead, accept nothing before
   it, and close with 1008 on failure or timeout.

## Reconnecting clients

```javascript
let attempt = 0; // set back to 0 after the socket stayed open for a minute, not on 'open'
const reconnect = code => // full jitter; 1012 = service restart, 1013 = try again later
  setTimeout(connect, Math.random() * Math.min(30_000, (code === 1013 ? 5_000 : 1_000) * 2 ** attempt++));
```

A deploy or proxy timeout disconnects everybody at once. With a fixed delay of one second 10,000 clients return within the same 100 ms; with
full jitter over 16 seconds it is about 90 per 100 ms (simulated).

## Pitfalls

- Browsers do not apply CORS to WebSockets; without an Origin check any site can open an authenticated socket.
- Compare the whole Origin with a set. `startsWith`, `includes` and regexes without anchors or with unescaped dots accept
  `https://app.example.evil.example` or `https://evilapp.example`. Sandboxed iframes send `null`; never list it.
- Origin is no authentication: scripts and native clients send any value or none. They need their own credentials.
- Sessions revoked after connect keep working on open sockets; re-check periodically or close sockets on logout.
- Default proxy read timeouts (often 60s) silently drop idle sockets; add ping/pong heartbeats.
- Broadcast fan-out without backpressure lets one slow client consume memory; drop or disconnect slow consumers.

## Sources

- OWASP WebSocket Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html
- RFC 6455, section 10.2 (Origin) and 7.4 (close codes): https://www.rfc-editor.org/rfc/rfc6455
- IANA WebSocket close codes: https://www.iana.org/assignments/websocket/websocket.xhtml
- ws, README and API docs: https://github.com/websockets/ws
- Socket.IO, handling CORS and server options: https://socket.io/docs/v4/handling-cors/
- gorilla/websocket, Upgrader: https://pkg.go.dev/github.com/gorilla/websocket#Upgrader
- Python websockets, authentication and server reference: https://websockets.readthedocs.io/en/stable/topics/authentication.html
- Django Channels, security: https://channels.readthedocs.io/en/latest/topics/security.html
- Spring Framework, allowed origins: https://docs.spring.io/spring-framework/reference/web/websocket/server.html
- ASP.NET Core, WebSocket origin restriction: https://learn.microsoft.com/en-us/aspnet/core/fundamentals/websockets
- Rails, Action Cable allowed request origins: https://guides.rubyonrails.org/action_cable_overview.html
- Phoenix.Endpoint, `check_origin`: https://hexdocs.pm/phoenix/Phoenix.Endpoint.html
- nginx, WebSocket proxying: https://nginx.org/en/docs/http/websocket.html
- MDN, Origin header: https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Origin
- AWS, Exponential Backoff And Jitter: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
