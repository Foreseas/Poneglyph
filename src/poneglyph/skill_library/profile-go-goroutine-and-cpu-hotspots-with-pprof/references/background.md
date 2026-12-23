# Profile Go goroutine and CPU hotspots with pprof: background

## Notes
Go's CPU profiler uses low-overhead 100 Hz sampling (~1–2% overhead), making short 30-second production captures safe when bound strictly to localhost/admin networks.

## Result format
Saved `.pb.gz` baseline/after profiles, identified top flat/cum hotspot or leaked goroutine stack, and `benchstat` verification.

## Failure cases
- CPU profile is mostly idle (`runtime.futex`) despite high latency—temporarily enable BOTH mutex profiling (`runtime.SetMutexProfileFraction(5)`) and block profiling (`runtime.SetBlockProfileRate(1)`), inspect `/debug/pprof/mutex` and `/debug/pprof/block`, and reset both back to `0` once done.
- Process is inside a distroless container with no shell—port-forward `6060` locally (`kubectl port-forward pod/... 6060:6060`) and run `go tool pprof` from your workstation.
- Goroutine count grows steadily after HTTP calls—verify `defer resp.Body.Close()` AND draining/limiting response reads plus setting explicit `http.Client{Timeout: ...}`.

## Sources (checked 2026-12-23)
- Go Standard Library net/http/pprof Package Docs: https://pkg.go.dev/net/http/pprof
- Go Official Blog Profiling Go Programs: https://go.dev/blog/pprof
- Go Diagnostics Documentation (Profiling & Tracing): https://go.dev/doc/diagnostics
- Go Runtime Package — SetBlockProfileRate: https://pkg.go.dev/runtime#SetBlockProfileRate
