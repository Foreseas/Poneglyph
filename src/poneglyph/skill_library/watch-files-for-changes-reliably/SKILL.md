---
name: watch-files-for-changes-reliably
description: "Use this when a tool or service reacts to file changes (hot reload, sync, ingestion folders). Covers inotify/FSEvents/ReadDirectoryChangesW differences, editors saving via rename, inotify watch limits, debouncing bursts, partially written files, network filesystems and Docker bind mounts needing polling, and missed events on overflow."
metadata:
  version: "1.0.0"
  tags: "file-watching, inotify, fsevents, chokidar, watchdog, hot-reload, debounce"
  example-task: "Our ingestion service watches a folder for CSVs but sometimes processes half-written files and misses files after bursts; dev hot-reload does not fire in Docker on macOS. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Watch files for changes reliably

## Decision table

| Situation | Do |
| --- | --- |
| Producers write files you consume | require write to temp name + rename into the folder, or a .done marker |
| Bursts of events | debounce per path (100-500 ms) and rescan the directory on overflow |
| Linux many directories | raise fs.inotify.max_user_watches |
| Network shares, Docker Desktop bind mounts | polling mode (chokidar usePolling, watchdog PollingObserver) |

## Commands and code

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
class H(FileSystemEventHandler):
    def on_moved(self, e):       # producers rename *.tmp -> *.csv
        if e.dest_path.endswith('.csv'): enqueue(e.dest_path)
# sysctl fs.inotify.max_user_watches=524288
# periodic full rescan as a safety net for missed events
```

## Pitfalls

- Editors (vim, IntelliJ) save via write-temp-and-rename; watching a single file inode loses it after the first save. Watch the directory.
- IN_Q_OVERFLOW drops events silently unless handled; always support a full rescan.
- Event order and granularity differ by OS; test on each target platform.
- Processing the same file twice must be harmless (idempotent ingestion).
