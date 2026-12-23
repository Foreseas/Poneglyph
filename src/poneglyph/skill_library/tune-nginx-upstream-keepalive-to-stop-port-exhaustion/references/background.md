# Tune Nginx upstream keepalive to stop port exhaustion: background

## Notes
Nginx's `keepalive` parameter defines the maximum number of *idle* cached connections per worker process, not a hard cap on total concurrent upstream connections.

## Result format
A tuned Nginx upstream keepalive configuration with verified socket reuse and eliminated ephemeral port exhaustion.

## Failure cases
- Occasional 502 errors appear right after enabling keepalive: backend idle timeout is shorter than Nginx's `keepalive_timeout`—raise backend keepalive timeout above Nginx's or lower Nginx's `keepalive_timeout`.
- WebSockets break after setting `Connection ""`: use a `map $http_upgrade $connection_upgrade` directive so `upgrade` requests keep `Connection: upgrade` while normal HTTP requests send `""`.

## Sources (checked 2026-12-23)
- Nginx Official Documentation: ngx_http_upstream_module — keepalive Directive (https://nginx.org/en/docs/http/ngx_http_upstream_module.html#keepalive)
- Nginx Official Documentation: ngx_http_proxy_module — proxy_http_version (https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_http_version)
- NGINX Blog: Keep-Alive to Upstreams Is Now Default in NGINX 1.29.7 (https://blog.nginx.org/blog/keep-alive-to-upstreams-is-now-default-in-nginx-1-29-7)
