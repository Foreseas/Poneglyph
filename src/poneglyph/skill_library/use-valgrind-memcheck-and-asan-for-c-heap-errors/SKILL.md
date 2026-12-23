---
name: use-valgrind-memcheck-and-asan-for-c-heap-errors
description: "use this when detecting buffer overflows, use-after-free bugs, uninitialized reads, and memory leaks in C and C++ code using AddressSanitizer/UBSan and Valgrind Memcheck. Not for garbage-collected languages like Java or Go."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "testing, c, cpp, memory, sanitizers"
  example-task: "Build two separate C parser binaries—one with `-fsanitize=address,undefined` for ASan/UBSan and one unsanitized `-g -O1` build for Valgrind Memcheck—to pinpoint heap-use-after-free and uninitialized reads."
---
# Use Valgrind Memcheck and ASan for C heap errors

## When to use / not
- A C/C++ program segfaults intermittently, corrupts heap memory, or leaks RAM across test runs.
- You are profiling pure CPU speed—sanitizers and Valgrind add 2x to 20x runtime overhead and distort timings.

## Steps
1. Compile a dedicated sanitizer build with GCC or Clang: `-O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined` (ASan catches heap/stack/global buffer overflows & use-after-free at ~2x slowdown; UBSan catches signed integer overflow, null deref, and misaligned access).
2. Run your unit test suite and reproducer inputs with `ASAN_OPTIONS=detect_leaks=1:abort_on_error=1:halt_on_error=1` and `UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1` so CI fails immediately on the first violation with exact file:line stack traces.
3. To catch uninitialized memory reads (which ASan does NOT detect—use MSan on Clang or Valgrind Memcheck), run a SEPARATE unsanitized `-g -O1` binary under `valgrind --leak-check=full --show-leak-kinds=definite,indirect --errors-for-leak-kinds=definite,indirect --track-origins=yes --error-exitcode=1 ./app <args>` (note `--show-leak-kinds` only controls display; `--errors-for-leak-kinds` controls the non-zero CI exit code).
4. Read the FIRST reported error from top to bottom (later errors are frequently cascading fallout from the first corruption), inspecting both the crash stack and the 'freed by' / 'allocated by' stacks.
5. Fix the root ownership/bounds bug, add a regression unit test that fails before the fix, and keep an ASan+UBSan job running permanently in CI.

## Pitfalls
- Running a binary compiled WITH `-fsanitize=address` INSIDE Valgrind—ASan and Valgrind conflict catastrophically over shadow memory; always run them on separate builds.
- Forgetting `-g -fno-omit-frame-pointer`, producing hex-only stack traces without filenames or line numbers.
- Dismissing 'definitely lost' leaks or 'Conditional jump depends on uninitialised value' warnings because the program happened not to crash on your laptop.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
