---
name: run-subprocesses-safely-in-python
description: "Use this when Python code runs external commands with subprocess. Covers argument lists vs shell=True, check=True and error handling, timeouts and killing process trees, capturing large output without deadlocks, encoding, environment and PATH, and async subprocesses."
metadata:
  version: "1.0.1"
  tags: "python-subprocess, subprocess, shell-injection, timeouts, process-management, asyncio, python"
  example-task: "Our Python tool runs shell commands with os.system and string formatting, hangs on large outputs, and ignores failures. Rewrite the calls."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Run subprocesses safely in python

## Decision table

| Situation | Do |
| --- | --- |
| Run a program | subprocess.run([...], check=True, capture_output=True, text=True, timeout=60) |
| Need shell features (pipes, globs) | do them in Python or pass a fixed script; never format user input into shell=True |
| Large or streaming output | communicate() buffers everything in memory: stream to files, or drain stdout and stderr concurrently; never wait() with PIPE |
| Timeout must kill children too | start_new_session=True and os.killpg on timeout |

## Commands and code

```python
import subprocess
r = subprocess.run(['git', 'log', '-1', '--format=%H', '--', path],
                   check=True, capture_output=True, text=True, timeout=30)
sha = r.stdout.strip()
try:
    subprocess.run(cmd, check=True, timeout=10)
except subprocess.CalledProcessError as e:
    log.error('cmd failed rc=%s stderr=%s', e.returncode, e.stderr)
```

## Pitfalls

- Popen.wait() with stdout=PIPE deadlocks once the pipe buffer (64 KB) fills.
- timeout in subprocess.run kills only the direct child; grandchildren started by a shell keep running.
- text=True uses the locale encoding; set encoding='utf-8' explicitly for portable output.
- Arguments starting with - can be interpreted as options by the called program; use -- separators.
