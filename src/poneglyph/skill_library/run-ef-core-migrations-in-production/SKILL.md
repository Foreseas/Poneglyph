---
name: run-ef-core-migrations-in-production
description: "Use this when deploying Entity Framework Core schema migrations. Covers not calling Database.Migrate() at app startup in multi-instance deployments, idempotent SQL scripts, migration bundles, reviewing generated SQL for data loss, expand/contract with EF, and handling model snapshot conflicts."
metadata:
  version: "1.0.1"
  tags: "ef-core-migrations, entity-framework, database-migrations, migration-bundle, dotnet, deployment, schema-changes"
  example-task: "Our app calls context.Database.Migrate() on startup in 6 pods; deploys sometimes deadlock and one migration dropped a column with data. Fix the process."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Run ef core migrations in production

## Decision table

| Situation | Do |
| --- | --- |
| Production deploy | generate idempotent script or bundle in CI, run once as a pipeline step or Kubernetes Job before rollout |
| Review | inspect generated SQL; EF renames can appear as drop + add |
| Breaking changes | expand/contract across releases (add column, backfill, switch code, drop later) |
| Merge conflicts in ModelSnapshot | regenerate migration on top of main instead of hand-merging |

## Commands and code

```bash
dotnet ef migrations script --idempotent --output migrate.sql
dotnet ef migrations bundle --self-contained -r linux-x64 --output efbundle
./efbundle --connection "$CONN"
dotnet ef migrations has-pending-model-changes   # EF Core 8+: fail CI if model changed without migration
```

## Pitfalls

- Migrate() on startup from several instances races; EF Core 9 added a migration lock (provider-dependent; see the SQLite caveats), but long migrations still block startup and health checks.
- Renaming a property generates DropColumn/AddColumn unless you edit the migration to RenameColumn.
- Migrations with data transforms in C# cannot appear in SQL scripts; write SQL with migrationBuilder.Sql.
- The migrations user needs DDL rights; the app user should not.
