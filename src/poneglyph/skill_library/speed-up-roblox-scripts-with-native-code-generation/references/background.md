# Speed up Roblox scripts with native code generation — Background

## What native code generation does
Luau can compile scripts directly into CPU machine code instead of the bytecode the Luau VM interprets. It can improve execution speed for scripts with a lot of numerical computation and few calls to heavy Luau libraries or Roblox APIs. Behaviour is exactly the same with or without it; all Luau features and Roblox APIs remain supported. It is currently only supported for server-side scripts and client-side scripts on Android devices; more devices may be supported later. You have to opt in manually: with `--!native` for a script or `@native` for one function. (A footnote in the guide mentions only `--!native` as required, but the same section documents `@native` as an alternative.)

## Enabling it
- `--!native` at the top of a script enables native code generation for the script's functions if deemed profitable.
- `@native` above a function is sufficient to enable it for that individual function.
- The guide's enabling section includes the top-level scope, while its best-practices section says only functions are compiled natively, so do not count on top-level code running natively.
- Keep the hot path inside a function, measure it there, and look for `<native>` in the Script Profiler.
- `--!native` is listed among the Luau comment directives (`--!strict`, `--!nonstrict`, `--!nocheck`, `--!native`, `--!nolint`, `--!optimize 0|1|2`); `@native` is a function attribute.

## When it pays off
- Best in scripts that compute a lot directly in Luau, for example many mathematical operations on tables and especially `buffer` types.
- Only functions benefit meaningfully; top-level code often runs once, while functions called every frame benefit most.
- Measure with and without native compilation, for example with the Script Profiler.
- Drawbacks of marking everything: compilation time can increase server startup time, natively compiled code occupies extra memory, and there is a limit on the total amount of natively compiled code in a game. Judicious use of `@native` addresses these.

## Code that does not run natively
These still behave the same but may cause de-optimization or fallback to interpreted execution:
- Deprecated `getfenv()` / `setfenv()` calls.
- Luau builtins such as `math.asin()` called with non-numeric arguments.
- Improperly typed parameters passed to typed functions, for example `foo(true)` when `foo` takes a `string`.

## Type annotations
Native code generation infers likely types (for example that `a + b` is numeric or `t.X` is a table field). Mispredictions trigger extra checks and slower code. Annotations on function arguments are checked; annotating `Vector3` arguments is especially recommended, because an unannotated parameter used as `v.X` is assumed to be a table.

## Studio tooling
- **Debugging:** supported, but locals/upvalues views may be incomplete for natively executing call stack frames. Breakpoints placed in code selected for native compilation disable native execution for those functions.
- **Script Profiler:** natively executing functions display `<native>`. A missing marker on a marked function can be caused by breakpoints, discouraged code, or mismatched annotations.
- **Luau heap:** memory taken by native functions appears as `[native]` elements.
- **Size analysis:** in Server view, `debug.dumpcodesize()` from the Command Bar prints a native code size report to Output: number of compiled scripts and functions, memory consumed, the size limit, then per-script tables in descending size order. Function sizes are precise; script memory is rounded up to the nearest page size. `debug.dumpcodesize()` is only available in the Studio Command Bar and errors elsewhere.

## Limits and error messages
| Output message | Meaning | Remedy |
| --- | --- | --- |
| Function 'f' at line N exceeded single code block instruction limit | One block inside a function used more than 64K instructions | Simplify or split the function |
| Function 'f' at line N exceeded function code block limit | One function contains more than 32K internal blocks | Simplify control flow or split |
| Function 'f' at line N exceeded total module instruction limit | The script reached 1 million instructions in total | Move large functions to a separate non-native script or use `@native` on the others |
| Internal lowering failure / native code generation failed (assembly lowering) | Compiler cannot handle a complex piece of code | Split or simplify complex expressions |
| Memory allocation limit reached for native code generation | Overall memory limit for native code data reached | Remove `--!native` from memory-intensive scripts; move large or infrequent functions to non-native modules |

When compiled code reaches the predefined size limit, native compilation stops and remaining code runs non-natively.

## Full standalone example (`--!strict`)
```luau
--!strict
--!native
-- Server Script (or a client script on Android) with hot numeric loops.
-- Measure with and without --!native before keeping it.

local SAMPLE_COUNT = 4096
local BYTES_PER_SAMPLE = 4

-- Typed parameters help native code generation pick the right code path.
local function fillSamples(target: buffer, count: number, frequency: number): ()
	for i = 0, count - 1 do
		local t = i / count
		buffer.writef32(target, i * BYTES_PER_SAMPLE, math.sin(t * frequency * math.pi * 2))
	end
end

local function sumSamples(source: buffer, count: number): number
	local total = 0
	for i = 0, count - 1 do
		total += buffer.readf32(source, i * BYTES_PER_SAMPLE)
	end
	return total
end

local samples = buffer.create(SAMPLE_COUNT * BYTES_PER_SAMPLE)

-- Run the hot path every frame so it shows up in the Script Profiler.
local total = 0
game:GetService("RunService").Heartbeat:Connect(function()
	fillSamples(samples, SAMPLE_COUNT, 3)
	total = sumSamples(samples, SAMPLE_COUNT)
end)
task.wait(10)
print("total:", total)
```

## Sources
- Roblox Creator Docs, Native code generation: https://create.roblox.com/docs/luau/native-code-gen
- Roblox Creator Docs, Luau comments (comment directives): https://create.roblox.com/docs/luau/comments
- Roblox Engine API Reference, debug library (`debug.dumpcodesize`): https://create.roblox.com/docs/reference/engine/libraries/debug
- Roblox Creator Docs, Script Profiler: https://create.roblox.com/docs/studio/optimization/scriptprofiler
- Roblox Creator Docs, Improve performance: https://create.roblox.com/docs/performance-optimization/improve

Attribution: prose adapted from Roblox's Native code generation guide and the other Roblox Creator Documentation pages listed above (https://github.com/Roblox/creator-docs), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). The code examples here were written for this skill and follow that guide's advice on `@native`, `--!native`, typed `Vector3` arguments and `buffer` loops; the repository licenses its own code samples under MIT.
