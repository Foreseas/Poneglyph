---
name: handle-errors-idiomatically-in-go
description: "Use this when writing or reviewing Go error handling. Covers wrapping with %w, errors.Is/As, sentinel errors vs typed errors, errors.Join (1.20+), not logging and returning the same error, panics only for programmer errors, and HTTP error mapping."
metadata:
  version: "1.0.1"
  tags: "go-errors, error-wrapping, errors-is, errors-as, sentinel-errors, golang, error-handling"
  example-task: "Our Go service compares error strings, logs every error at every layer, and loses the original cause. Refactor error handling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle errors idiomatically in go

## Decision table

| Situation | Do |
| --- | --- |
| Add context while propagating | fmt.Errorf("load user %d: %w", id, err) |
| Caller needs to branch on kind | sentinel (var ErrNotFound = errors.New(...)) checked with errors.Is |
| Caller needs data from the error | custom type checked with errors.As |
| Several independent failures | errors.Join |

## Commands and code

```go
var ErrNotFound = errors.New("not found")
func (r *Repo) User(ctx context.Context, id int64) (*User, error) {
    var u User
    if err := r.db.QueryRowContext(ctx, q, id).Scan(&u.Name); err != nil {
        if errors.Is(err, sql.ErrNoRows) { return nil, ErrNotFound }
        return nil, fmt.Errorf("query user %d: %w", id, err)
    }
    return &u, nil
}
// handler: if errors.Is(err, ErrNotFound) { http.Error(w, "not found", 404); return }
```

## Pitfalls

- %v instead of %w breaks errors.Is/As on the chain.
- Log once at the boundary (handler); intermediate layers wrap and return.
- Wrapping exposes underlying errors as part of your API; wrap deliberately in libraries.
- A nil pointer of a concrete error type returned as error is non-nil; return a literal nil.
