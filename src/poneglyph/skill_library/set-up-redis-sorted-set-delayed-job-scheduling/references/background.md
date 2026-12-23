# Set up Redis sorted-set delayed job scheduling: background

## Notes
Redis 6.2+ unified `ZRANGE ... BYSCORE LIMIT` replaces the deprecated `ZRANGEBYSCORE` command.

## Result format
An atomic, bounded, crash-resilient Redis ZSET delayed job scheduler feeding idempotent workers.

## Failure cases
- Duplicate jobs run after a worker crashes mid-task: add an idempotency key per job execution and move in-flight items with `LMOVE` + lease-reaper sweep.
- Redis memory grows steadily over weeks: job payload hashes (`job:{id}`) are not being deleted on completion—always `DEL` or set a safety `EXPIRE` on payload keys.

## Sources (checked 2026-12-23)
- Redis Official Documentation: ZRANGE Command Reference (BYSCORE & LIMIT) (https://redis.io/docs/latest/commands/zrange/)
- Redis Official Documentation: Programmability — Lua Scripting Atomicity (https://redis.io/docs/latest/develop/programmability/eval-intro/)
- Redis Official Documentation: LMOVE Command Reference (Reliable Queue Pattern) (https://redis.io/docs/latest/commands/lmove/)
