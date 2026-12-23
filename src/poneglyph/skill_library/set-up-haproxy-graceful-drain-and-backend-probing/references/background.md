# Set up HAProxy graceful drain and backend probing: background

## Notes
Plain `404`/`503` health-check responses normally mark a server `DOWN` rather than gracefully draining; to trigger backend-driven draining, explicitly configure `option httpchk` with `http-check disable-on-404` (returning `404` puts the server into `NOLB`/drain mode). Avoid `shutdown sessions` in zero-disruption deploys because it terminates active client connections immediately.

## Result format
Zero-downtime HAProxy backend probing and socket-driven graceful drain workflow with verified `scur=0` cutovers.

## Failure cases
- `scur` never drops to `0` during drain: long-lived WebSocket or HTTP/2 streams are pinned to the server—enforce a bounded client/server timeout or graceful server `GOAWAY` after a drain deadline.
- Server flaps UP/DOWN rapidly: increase `fall`/`rise` thresholds or fix slow `/readyz` endpoint exceeding `timeout check`.

## Sources (checked 2026-12-23)
- HAProxy Official Configuration Manual: option httpchk & Server Check Parameters (https://docs.haproxy.org/2.8/configuration.html#4.2-option%20httpchk)
- HAProxy Runtime API Documentation: set server state (drain / maint / ready) (https://docs.haproxy.org/2.8/management.html#9.3-set%20server)
