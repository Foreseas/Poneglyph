---
name: use-luau-buffers-and-tables-efficiently
description: "use this when Roblox Luau code creates many tables or temporary values in hot loops, when you want compact numeric storage with the buffer library, or when you choose between table literals, table.create, table.insert, table.clear, table.clone and table.freeze — buffer.create, buffer.readf32/writef32, buffer.readbits/writebits, little-endian layout, 0-based buffer offsets, avoiding allocations and GC pressure (buffer, Tabellen effizient, Speicherzuweisung, Garbage Collector, Luau Performance, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27: luau/tables (arrays, dictionaries, references, shallow/deep clone, freeze), reference/engine/libraries/buffer (markdown HTTP 200, HTML HTTP 502; cross-checked with the GitHub Roblox/creator-docs buffer.yaml), reference/engine/libraries/table (create, clear, clone, move), luau/native-code-gen (buffers as native candidates); plus luau.org performance (table creation, iteration, allocation and GC) and luau.org library; API names compared with local globalTypes.d.luau. 2026-12-29: buffer reference checked: readbits and writebits take a bitOffset counted in bits."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no allocation, GC or timing measurement was taken"
  resources: "references/background.md"
  tags: "roblox, luau, buffer, tables, performance, garbage-collection, optimization"
  example-task: "Replace thousands of per-point {x, y, z} tables generated every frame with one reusable buffer and preallocated arrays."
---
# Use Luau buffers and tables efficiently

## When to use / not
- Use when hot loops allocate many short-lived tables, closures or other values and you want fewer allocations and less garbage collector work.
- Use when storing large amounts of numeric or binary data compactly with `buffer`, or choosing table construction and reuse patterns.
- Not for finding memory that keeps growing because references are never released (see `find-and-fix-roblox-memory-leaks`).
- Not for deciding whether a compute-heavy script should use `--!native` (see `speed-up-roblox-scripts-with-native-code-generation`).
- Not for sharing data between Actors in Parallel Luau (see `parallelize-roblox-computation-with-actors`).
- Never assume a buffer keeps its identity when passed through Roblox APIs or custom events; the receiver gets a copy.
- Never read or write outside a buffer's bounds; out-of-range access throws an error.

## Steps
1. **Avoid allocations in tight loops:** allocation is optimized but not free, and frequent allocation makes scripts spend more time on garbage collector assists. Reuse temporary tables and avoid creating new tables or userdata per iteration.
2. **Build object-like tables in one literal:** specify all fields in the table literal instead of assigning them afterwards; this enables the table template optimization.
3. **Preallocate arrays:** when the maximum size is known, use `table.create(count, value?)` so the array part is sized once; resizing can be expensive. For small tables this is usually not noticeable.
4. **Fill arrays efficiently:** `table.insert(t, v)` is the fastest way to append when the size is unknown. When filling sequentially into a preallocated table, writing a known index (`t[i] = v`) can be faster.
5. **Reuse tables:** `table.clear(t)` sets all keys to `nil` but keeps the array capacity, so the table can be refilled without a new allocation.
6. **Iterate simply:** generalized iteration (`for k, v in t`) performs comparably to `pairs`/`ipairs`; `for i = 1, #t` tends to be slightly slower.
7. **Copy and freeze deliberately:** `table.clone(t)` returns an unfrozen shallow copy; nested tables need a recursive deep clone. `table.freeze(t)` makes a table read-only permanently. Deep cloning large structures is costly.
8. **Use `buffer` for compact binary or numeric data:** `buffer.create(size)` makes a zero-initialized, fixed-size block (limit 1 GiB, 1,073,741,824 bytes). Offsets are in bytes and 0-based, except `buffer.readbits` and `buffer.writebits`, whose `bitOffset` counts bits from 0. Integer and float reads/writes use little-endian encoding. Use matching pairs such as `buffer.writef32`/`buffer.readf32`, `buffer.writeu8`/`buffer.readu8`, or `buffer.writebits`/`buffer.readbits` (bit count 0 to 32).
9. **Mind buffer boundaries:** buffers are copied when passed through Roblox APIs, including custom events, and the same buffer cannot be used from multiple `Actor` scripts. Buffers with heavy math are also good candidates for native code generation.

## Pitfalls
- Creating a new result table on every call or frame instead of clearing and refilling one.
- Assigning fields one by one to an empty `{}` when all fields are known up front.
- Using 1-based indexes on a buffer (Luau arrays start at 1, buffer offsets start at 0) or forgetting the byte size of each element.
- Expecting `table.clone` or `table.freeze` to act on nested tables.
- Sending a buffer to another script and expecting later writes to be visible there.

```luau
--!strict
local values: { number } = table.create(100, 0)
for i = 1, 100 do
	values[i] = i * i
end
table.clear(values) -- keeps capacity for reuse
```

Background, full code example and sources: [references/background.md](references/background.md).
