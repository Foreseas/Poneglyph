# Use Valgrind Memcheck and ASan for C heap errors: background

## Notes
ASan catches stack and global out-of-bounds accesses that Valgrind Memcheck misses, whereas Valgrind Memcheck catches uninitialized reads without recompiling third-party shared libraries—note both dynamic tools only check code paths actually executed during your test suite.

## Result format
Clean zero-error ASan+UBSan CI test pass AND zero definite/indirect leaks or uninitialized errors under `valgrind --leak-check=full --errors-for-leak-kinds=definite,indirect --track-origins=yes --error-exitcode=1`, plus regression test.

## Failure cases
- Third-party system library triggers noisy 'still reachable' leaks in Valgrind—focus first on `definitely lost` and `indirectly lost`, and generate targeted `--gen-suppressions=all` rules ONLY for verified external library one-time globals.
- ASan fails to symbolize stack frames—ensure `llvm-symbolizer` is in `$PATH` (`ASAN_SYMBOLIZER_PATH=$(which llvm-symbolizer)`).
- Thread data race suspected instead of heap corruption—compile a separate build with `-fsanitize=thread` (TSan) rather than ASan.

## Sources (checked 2026-12-23)
- Clang AddressSanitizer (ASan) Official Documentation: https://clang.llvm.org/docs/AddressSanitizer.html
- Clang UndefinedBehaviorSanitizer (UBSan) Official Documentation: https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html
- Valgrind Memcheck Manual (Leak Check & Track Origins): https://valgrind.org/docs/manual/mc-manual.html
