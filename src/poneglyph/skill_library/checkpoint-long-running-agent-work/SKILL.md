---
name: checkpoint-long-running-agent-work
description: "use this when an AI agent or script works for a long time in a session that can time out, restart or lose memory: writing intermediate results to files with checksums immediately, running long commands in the background with a wait, resuming from checkpoints, and stopping after repeated hangs. Not for database backups."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "ai-agents, checkpointing, long-running-tasks, resilience, scripting, sessions"
  example-task: "An agent analyses 40 large files in one session; make the work survive a session restart."
---
# Checkpoint long-running agent work

## When to use / not
- Use for multi-hour agent sessions, notebooks and remote shells.
- Not for production backup strategy or database backups.

## Steps
1. **Write, don't hold**: code and results go into files right away, never only into session variables or chat memory.
2. **Checksums**: record sha256 of each important output in a results log (file, size, hash, time); verify before final use.
3. **Unique names per round**: new script or output file per iteration (`run_03.py`), never overwrite earlier rounds; earlier results stay comparable.
4. **Long commands in the background**: start with `nohup … > log 2>&1 &` (or the tool's background mode) and poll or wait for completion; do not block a session with a single command longer than its timeout.
5. **Atomic progress marker**: write checkpoints atomically (write to a temp file, fsync, then rename) after each item; on restart verify the expected output file exists and passes its checksum before skipping completed work.
6. **Start and end markers**: a missing end marker means the run was interrupted — check partial files before restarting.
7. **Two hangs in a row**: stop retrying the same way; check machine load, disk space and the session, then switch approach.
8. **Summarise at the end** from the results log, not from memory.

## Pitfalls
- A restart wipes variables; work since the last file write is lost.
- Re-running a half-finished step can duplicate data; make steps idempotent.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
