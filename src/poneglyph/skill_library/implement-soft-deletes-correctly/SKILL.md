---
name: implement-soft-deletes-correctly
description: "Use this when rows should be hidden instead of deleted (deleted_at columns, archiving, undo, retention). Covers partial unique indexes, default query scoping and its leaks, foreign keys to soft-deleted rows, GDPR erasure vs soft delete, and archiving tables as an alternative."
metadata:
  version: "1.0.1"
  tags: "soft-delete, deleted-at, partial-index, unique-constraint, archiving, gdpr, orm"
  example-task: "We added deleted_at to users; now a deleted user's email blocks re-registration and some reports still count deleted users. Fix the design."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Implement soft deletes correctly

## Decision table

| Situation | Do |
| --- | --- |
| Uniqueness among live rows | partial unique index WHERE deleted_at IS NULL |
| Hide rows by default | ORM global scope/query filter, plus a view for raw SQL users |
| Need history, not undo | move rows to an archive table (or temporal table) and hard delete |
| Erasure request | real deletion or anonymization; soft delete is not erasure |

## Commands and code

```sql
CREATE UNIQUE INDEX users_email_live ON users (lower(email)) WHERE deleted_at IS NULL;  -- restore fails if the email was re-registered
CREATE VIEW live_users AS SELECT * FROM users WHERE deleted_at IS NULL;
-- EF Core: modelBuilder.Entity<User>().HasQueryFilter(u => u.DeletedAt == null);
-- Django: custom manager as default; keep all_objects for admin
```

## Pitfalls

- Global ORM filters do not apply to raw SQL, reporting tools or joins written by hand.
- Foreign keys still point to soft-deleted parents; decide whether children are hidden too.
- Indexes should include the deleted_at predicate or queries scan dead rows.
- MySQL lacks partial indexes; use a generated column (NULL when deleted) in the unique key.
