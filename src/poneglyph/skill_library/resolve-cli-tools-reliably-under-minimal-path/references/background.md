# Resolve CLI tools reliably under minimal PATH: background

## Notes
cron uses a minimal PATH such as /usr/bin:/bin.

## Result format
Context, PATH seen, resolved tool path, version, fix applied.

## Failure cases
- Tool exists but wrong version first: order PATH entries.
- Shim requires init: call the binary directly.

## Sources (checked 2026-12-21)
- Python docs, shutil.which (docs.python.org)
- rustup book, toolchain overrides (rust-lang.github.io/rustup)
