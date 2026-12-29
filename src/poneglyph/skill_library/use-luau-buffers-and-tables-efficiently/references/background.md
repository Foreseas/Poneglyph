# Use Luau buffers and tables efficiently — Background

## Tables
A table stores values of any non-`nil` type and works as an array (ordered numeric indices, starting at 1) or a dictionary (number, string or object keys). Assigning a table to another variable shares a reference; it does not copy.

### Creation and growth
- Object-like tables: use literals and specify all fields at once instead of assigning fields later; this triggers a table template optimization.
- Array-like tables: if the maximum size is known up front, `table.create(count, value?)` creates a table with the array portion preallocated, optionally filled with `value`. Resizing the array portion can be expensive; for small quantities this is typically not noticeable.
- Appending: `table.insert` is the fastest way to append when the table size is not known. When filling sequentially, a known index together with `table.create` can be faster.
- `t[#t + 1] = v` is the other documented way to append.
- Luau caches table length and adjusts it after `table.insert`/`table.remove`, so `#t` is almost always constant time.

### Reuse, iteration, copying, freezing
- `table.clear(t)` sets every key to `nil` (so `#t` is 0) but keeps the allocated array capacity for efficient reuse.
- Generalized iteration `for k, v in t` is comparable in performance to `pairs`/`ipairs`; `for i = 1, #t` tends to be slightly slower because of extra element reads.
- `table.clone(t)` returns an unfrozen shallow copy; nested tables are shared, so deep copies need recursion.
- `table.freeze(t)` makes a table read-only; freezing is permanent and `table.isfrozen(t)` checks it. Nested tables need a recursive deep freeze.
- Intensive operations such as serialization, deserialization and deep cloning cost a lot on large table structures.
- Luau values take 16 bytes each; the native `vector` type stores three 32-bit floats and gives lower GC pressure for code with many vector values.
- Recommendation from the Luau performance notes: avoid allocating memory in tight loops by avoiding temporary table and userdata creation.

## Buffers
A buffer is a fixed-size mutable block of memory for low-level binary data, replacing uses of `string.pack()`/`string.unpack()`. Use cases: binary formats, compact data, custom serialization, fixed-length integers and floats.

| Function | Notes |
| --- | --- |
| `buffer.create(size)` | Zero-initialized; size 0 is allowed (every access out of bounds); negative size errors; limit 1 GiB (1,073,741,824 bytes); large buffers may fail on low memory |
| `buffer.fromstring(str)` / `buffer.tostring(b)` | Convert between string bytes and a buffer |
| `buffer.len(b)` | Size in bytes |
| `buffer.readi8/readu8/readi16/readu16/readi32/readu32`, `readf32`, `readf64` and matching `write*` | Little-endian encoding |
| `buffer.readbits(b, bitOffset, bitCount)` / `buffer.writebits(b, bitOffset, bitCount, value)` | `bitCount` from 0 to 32 inclusive; writes keep the lowest `bitCount` bits |
| `buffer.readvectorf32x2/x3`, `writevectorf32x2/x3` | Two or three float32 values as a vector |
| `buffer.readstring(b, offset, count)` / `buffer.writestring(b, offset, value, count?)` | Byte strings |
| `buffer.copy(target, targetOffset, source, sourceOffset?, count?)` | Source and target may be the same buffer |
| `buffer.fill(b, offset, value, count?)` | Set bytes to a value |

Rules: offsets are bytes from the start, 0 is the first byte; offsets, counts and sizes are non-negative integers; accessing bytes outside the buffer throws an error. When passed through Roblox APIs, including custom events, buffer identity is not preserved and the target receives a copy. The same buffer object cannot be used from multiple `Actor` scripts (Parallel Luau).

## Full standalone example (`--!strict`)
```luau
--!strict
-- Compact numeric storage with buffer, and allocation-friendly table patterns.

local POINT_COUNT = 1024
local STRIDE = 12 -- three little-endian float32 values: x, y, z

-- Preallocate the array part when the maximum size is known.
local heights: { number } = table.create(POINT_COUNT, 0)
for i = 1, POINT_COUNT do
	heights[i] = math.noise(i * 0.01, 0.5) -- known index, no append needed
end

-- One fixed-size buffer instead of POINT_COUNT small tables.
local points = buffer.create(POINT_COUNT * STRIDE)
for i = 0, POINT_COUNT - 1 do
	local offset = i * STRIDE
	buffer.writef32(points, offset, i)
	buffer.writef32(points, offset + 4, heights[i + 1])
	buffer.writef32(points, offset + 8, -i)
end

local function readPoint(data: buffer, index: number): (number, number, number)
	local offset = index * STRIDE
	return buffer.readf32(data, offset), buffer.readf32(data, offset + 4), buffer.readf32(data, offset + 8)
end

-- Reuse one scratch table across calls; table.clear keeps its capacity.
local scratch: { number } = table.create(POINT_COUNT, 0)

local function collectAbove(data: buffer, count: number, threshold: number, out: { number }): number
	table.clear(out)
	local found = 0
	for i = 0, count - 1 do
		local _, y = readPoint(data, i)
		if y > threshold then
			found += 1
			out[found] = i
		end
	end
	return found
end

local above = collectAbove(points, POINT_COUNT, 0, scratch)
local x, y, z = readPoint(points, 0)
print(string.format("bytes=%d above=%d first=(%.1f, %.3f, %.1f)", buffer.len(points), above, x, y, z))

-- Object-like tables: set every field in the literal.
local settings = { name = "terrain", octaves = 4, enabled = true }
local copy = table.clone(settings) -- shallow, unfrozen copy
print(copy.name, copy.octaves, copy.enabled)
```

## Sources
- Roblox Creator Docs, Tables: https://create.roblox.com/docs/luau/tables
- Roblox Engine API Reference, buffer library: https://create.roblox.com/docs/reference/engine/libraries/buffer
- Roblox Engine API Reference, table library: https://create.roblox.com/docs/reference/engine/libraries/table
- Roblox Creator Docs, Native code generation: https://create.roblox.com/docs/luau/native-code-gen
- Roblox Creator Docs, Improve performance: https://create.roblox.com/docs/performance-optimization/improve
- Luau, How we make Luau fast: https://luau.org/performance
- Luau, Standard Library: https://luau.org/library

Licensing: Roblox creator documentation is published under CC-BY-4.0 and its code samples under the MIT license; the Luau project and its documentation are MIT-licensed. This skill was written originally from the documented facts; no documentation text or sample was copied.
