---
name: write-tamper-evident-audit-logs
description: "Use this when building an audit trail for admin actions, financial changes or compliance (who did what, when, from where) that must survive insider tampering. Covers event schema, append-only storage, hash chaining, external anchoring, clock and identity fields, and retention vs privacy deletion."
metadata:
  version: "1.0.0"
  tags: "audit-log, tamper-evident, hash-chain, append-only, compliance, worm, object-lock"
  example-task: "Compliance wants an audit log of all permission changes and payouts that admins cannot quietly edit. Design storage and verification."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write tamper evident audit logs

## Decision table

| Situation | Do |
| --- | --- |
| Need who/what/when | actor id, actor type, action, target, before/after or diff, request id, source IP, UTC timestamp |
| Prevent edits by DB admins | hash-chain each record (hash of previous hash + record) and anchor the head hash externally |
| Storage | append-only table with revoked UPDATE/DELETE grants, plus copy to WORM storage (S3 Object Lock compliance mode) |
| Personal data in events | store references or pseudonyms so erasure requests do not break the chain |

## Commands and code

```sql
CREATE TABLE audit_event (id bigserial PRIMARY KEY, at timestamptz NOT NULL DEFAULT now(),
  actor text NOT NULL, action text NOT NULL, target text NOT NULL, detail jsonb,
  prev_hash bytea NOT NULL, hash bytea NOT NULL);
REVOKE UPDATE, DELETE, TRUNCATE ON audit_event FROM app_user;
-- hash = sha256(prev_hash || canonical_json(row without hash))
-- verifier walks rows in id order and recomputes
```

## Pitfalls

- Concurrent inserts break a single chain unless appends are serialized (advisory lock or single writer); alternatively chain per partition.
- Canonical serialization matters: JSON key order or float formatting differences make verification fail.
- Logging only successes misses denied attempts; audit failures too.
- A hash chain detects tampering only if the head is stored somewhere the attacker cannot write.
