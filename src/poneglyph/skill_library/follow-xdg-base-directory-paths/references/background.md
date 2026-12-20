# Follow XDG Base Directory paths: background

## Notes
Honoring XDG_STATE_HOME and XDG_CONFIG_HOME keeps home directories clean, simplifies backups and makes automated tests hermetic.

## Result format
Path resolution table (precedence order), code snippet using platform helpers, and unit tests for set/empty/relative/read-only cases.

## Failure cases
- Legacy `~/.app` exists: read legacy path if new path does not exist, and log a migration hint.
- Directory creation fails with EACCES/EROFS: degrade to read-only or return a clear error naming the path.

## Sources (checked 2026-12-20)
- freedesktop.org, XDG Base Directory Specification (specifications.freedesktop.org/basedir-spec)
- Python platformdirs / Go os.UserConfigDir documentation
