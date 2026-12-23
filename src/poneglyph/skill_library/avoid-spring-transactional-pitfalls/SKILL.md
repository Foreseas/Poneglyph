---
name: avoid-spring-transactional-pitfalls
description: "Use this when Spring @Transactional does not roll back, does not start, or holds connections too long. Covers proxy-based self-invocation, checked exceptions not rolling back by default, private methods, readOnly hints, propagation REQUIRES_NEW pitfalls, transactions around remote calls, and testing rollback."
metadata:
  version: "1.0.1"
  tags: "spring-transactional, transactions, spring-boot, self-invocation, rollback, jpa, java"
  example-task: "A service method calls its own @Transactional method and nothing rolls back on errors; another transaction wraps an HTTP call and exhausts the connection pool. Fix them."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Avoid spring transactional pitfalls

## Decision table

| Situation | Do |
| --- | --- |
| Calling a @Transactional method from the same class | move it to another bean (proxy is bypassed on self-invocation) |
| Checked exceptions should roll back | @Transactional(rollbackFor = Exception.class) |
| Remote calls (HTTP, messaging) | outside the transaction; use outbox for consistency |
| Read-only queries | @Transactional(readOnly = true) for flush mode and replica routing |

## Commands and code

```java
@Service class OrderService {
  private final OrderWriter writer;  // separate bean with @Transactional methods
  public void place(Order o) {
    var quote = pricingClient.quote(o);   // remote call, no transaction open
    writer.save(o, quote);                // transactional in another bean
  }
}
@Transactional(rollbackFor = Exception.class) public void save(Order o, Quote q) { ... }
```

## Pitfalls

- @Transactional on private or final methods is ignored with proxy-based AOP.
- Catching an exception inside the transactional method and not rethrowing commits the transaction, unless an inner REQUIRED-scoped call already marked it rollback-only; then the outer commit throws UnexpectedRollbackException.
- REQUIRES_NEW takes a second connection while the first is held; nested use can deadlock a small pool.
- Open Session in View keeps connections during view rendering; disable spring.jpa.open-in-view.
