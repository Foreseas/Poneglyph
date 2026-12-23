---
name: avoid-common-go-gotchas
description: "Use this when reviewing Go code for subtle bugs: nil interface values holding typed nil pointers, loop variable capture before Go 1.22, slices sharing backing arrays after append, map iteration order, defer in loops, range over pointers, and copying structs with mutexes."
metadata:
  version: "1.0.1"
  tags: "go-gotchas, nil-interface, slices, loop-variable, defer, golang, code-review"
  example-task: "Code review of a Go service: an error check fails although no error occurred, appended slices change each other, and deferred file closes pile up. Explain and fix."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Avoid common go gotchas

## Decision table

| Situation | Do |
| --- | --- |
| Function returns error interface | return nil literally, never a typed nil pointer (*MyErr)(nil) |
| Sub-slices then append | copy (slices.Clone) or use full slice expression s[a:b:b] |
| defer inside long loops | wrap the body in a function or close explicitly |
| Struct with sync.Mutex | pass by pointer; go vet copylocks |

## Commands and code

```go
func find() error {
    var e *NotFoundError // nil pointer
    if missing { e = &NotFoundError{} }
    return e             // BUG: non-nil interface even when e == nil
}
b := a[:2:2]           // cap limited: append to b will not overwrite a[2]
for _, f := range files { func() { fh, err := os.Open(f); if err != nil { log.Print(err); return }; defer fh.Close(); process(fh) }() }
```

## Pitfalls

- Go 1.22 made variables declared by the for statement (:=) per-iteration, only in modules declaring go 1.22+ in go.mod; a variable declared outside the loop and assigned with = is still shared.
- Map iteration order is randomized; never rely on it in output or tests.
- time.Time comparisons with == compare monotonic clock and location; use t.Equal.
- Goroutines in tests outliving the test produce confusing failures; wait for them.
