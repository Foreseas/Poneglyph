---
name: fix-rust-borrow-checker-errors
description: "Use this when Rust code fails with borrow checker errors (E0499, E0502, E0505, E0597, lifetimes in structs) and you need idiomatic fixes rather than clone-everything. Covers shortening borrows, splitting borrows, indices instead of references, entry API, Rc/RefCell and Arc/Mutex only when shared ownership is real, and owned vs borrowed struct fields."
metadata:
  version: "1.0.1"
  tags: "rust-borrow-checker, lifetimes, ownership, rc-refcell, entry-api, rust, compiler-errors"
  example-task: "Our Rust graph code fights the borrow checker: mutable borrow while iterating, structs holding references with lifetime errors, and clone() everywhere. Fix idiomatically."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Fix rust borrow checker errors

## Decision table

| Situation | Do |
| --- | --- |
| Mutating a collection while iterating it | collect keys/indices first, then mutate; or retain/drain |
| Insert-or-update in a map | entry API instead of get then insert |
| Struct holding references with lifetime trouble | store owned data (String, Vec) or indices/ids |
| Graphs or cyclic structures | arena with indices (Vec<Node>, usize ids); Rc<RefCell> only if needed |

## Commands and code

```rust
*counts.entry(word).or_insert(0) += 1;
let ids: Vec<usize> = nodes.iter().filter(|n| n.dirty).map(|n| n.id).collect();
for id in ids { nodes[id].recompute(); }  // ids must stay valid: Vec::remove shifts later indices
let (left, right) = v.split_at_mut(mid);   // two disjoint mutable borrows
struct Graph { nodes: Vec<Node>, edges: Vec<(usize, usize)> }  // indices, no lifetimes
```

## Pitfalls

- Cloning to silence errors hides design problems and costs performance in hot paths.
- RefCell moves borrow errors to runtime panics (BorrowMutError).
- Self-referential structs are not expressible safely without pinning crates; redesign.
- Non-lexical lifetimes end borrows at last use; reordering statements often fixes E0502.
