---
name: speed-up-roblox-scripts-with-native-code-generation
description: "use this when a Roblox script spends most of its time in Luau number crunching and you want to try Luau native code generation — the --!native comment directive, the @native function attribute, supported platforms (server scripts and Android clients), type annotations such as Vector3 parameters, code that falls back to interpreted execution (getfenv/setfenv, mistyped builtin or function arguments), native code size limits and Output errors, debug.dumpcodesize, and the <native> marker in the Script Profiler (native Codegen, --!native, @native, Skript beschleunigen, Maschinencode, Luau Performance, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: luau/native-code-gen, luau/comments, studio/optimization/scriptprofiler, performance-optimization/improve and the debug library reference (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; no native speedup, code size or platform behaviour was measured"
  resources: "references/background.md"
  tags: "roblox, native-code-generation, luau, performance, optimization, script-profiler"
  example-task: "A Roblox server script fills and sums thousands of numeric samples every frame; decide whether --!native helps and confirm it in the Script Profiler."
---
# Speed up Roblox scripts with native code generation

## When to use / not
- Use when a profiled script spends its time in Luau computation (math on numbers, tables or `buffer`s) and you want to try compiling it to machine code.
- Use when a function marked for native execution does not show `<native>` in the Script Profiler and you need to find why.
- Not for finding which script or frame task is slow in the first place (see `profile-and-speed-up-a-roblox-game`).
- Not for spreading independent work across CPU cores (see `parallelize-roblox-computation-with-actors`).
- Not for reducing allocations, table growth or memory use (see `use-luau-buffers-and-tables-efficiently`, `find-and-fix-roblox-memory-leaks`).
- Never add `--!native` to every script "just in case"; compilation costs startup time and memory, and the total native code size is limited.

## Steps
1. **Check the platform:** native code generation is only supported for server-side scripts and client-side scripts on Android devices. Client code on other devices keeps running as bytecode, so a client-side speedup may not reach most players.
2. **Profile first:** move the frequently executed work into its own function, call it repeatedly (for example every frame), record the Script Profiler (Developer Console > ScriptProfiler) and note that function's CPU time.
3. **Enable it:** `@native` above a single function is enough for that function. `--!native` at the top of a script applies to the whole script. Behaviour stays the same; only performance changes.
4. **Prefer hot functions:** use `@native` on functions called often, for example every frame. The guide's enabling section includes the top-level scope, while its best-practices section says only functions are compiled natively, so do not count on top-level code running natively.
5. **Annotate types:** native code generation infers types and may add checks after mispredictions. Annotate function arguments, especially `Vector3` parameters, so vector-specialized code is generated.
6. **Avoid de-optimizing code:** deprecated `getfenv()`/`setfenv()`, Luau builtins such as `math.asin()` with non-numeric arguments, and wrongly typed arguments to typed functions can cause fallback to interpreted execution.
7. **Measure again:** natively executing functions show `<native>` next to them in the Script Profiler. If a marked function lacks it, check for breakpoints (they disable native execution for those functions), discouraged code, or mismatched annotations. Compare the same function's timings with and without native compilation.
8. **Watch the size budget:** in Server view, run `debug.dumpcodesize()` from the Studio Command Bar to see compiled scripts, functions, memory used and the native code size limit. When the limit is reached, remaining code runs non-natively.
9. **Handle Output errors:** "exceeded single code block instruction limit" (more than 64K instructions in one block), "exceeded function code block limit" (more than 32K internal blocks), "exceeded total module instruction limit" (1 million instructions per script), internal lowering failures, and "Memory allocation limit reached for native code generation" all mean: simplify or split functions, or move large or rarely called functions to a non-native script.

## Pitfalls
- Expecting native speedups for scripts that mostly call Roblox APIs or heavy library functions.
- Judging client performance from a desktop client where native code generation is not supported.
- Leaving breakpoints in functions you are measuring for native speed.
- Hitting the native memory limit because large scripts were marked `--!native` wholesale.

```luau
--!strict
@native
local function horizontalDistance(a: Vector3, b: Vector3): number
	local dx, dz = a.X - b.X, a.Z - b.Z
	return math.sqrt(dx * dx + dz * dz)
end
print(horizontalDistance(Vector3.zero, Vector3.new(3, 10, 4)))
```

Background, full code example and sources: [references/background.md](references/background.md).
