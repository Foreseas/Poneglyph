---
name: write-safe-database-seeds-and-fixtures
description: "use this when creating database seed scripts or test fixtures for local development and CI: making seeds idempotent and deterministic, keeping production data and real PII completely out of seeds, separating minimal test fixtures from rich demo datasets, using explicit foreign keys/factories, and guarding seed scripts so they cannot accidentally run against production. Not for database schema migrations."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "testing, database, seeding, fixtures, synthetic-data, dev-environment"
  example-task: "Write an idempotent local database seed script with synthetic users and a safeguard against running in production."
---

# Write safe database seeds and fixtures

## Rules
1. **Hard-block production (no override flag)**: allow seed scripts to run **only** against explicitly verified local/development/test environments and database hosts (e.g. allow-listed `APP_ENV in {development, test}` + allow-listed local/test hostnames); refuse to run everywhere else with no production override flag.
2. **Never use production dumps or real PII**: generate synthetic names/emails (`@example.com`, RFC 2606) and obviously fake test credentials — real customer data in dev leaks quickly and violates privacy laws.
3. **Make seeds idempotent**: use upserts (`INSERT ... ON CONFLICT DO UPDATE/NOTHING`) or deterministic natural keys so running `seed` twice leaves the database in the exact same state without duplicate rows or errors.
4. **Make data deterministic**: seed your PRNG (e.g. `faker.seed(42)`) and fix relative timestamps so snapshots, screenshots and tests do not flake.
5. **Separate three layers**:
   - **Reference/lookup data** (countries, currencies, roles): small, required even in production (belongs in migrations or a dedicated idempotent loader).
   - **Minimal test fixtures**: build only the rows each test needs via factories/builders inside a rolled-back transaction — avoid one giant global fixture that couples every test.
   - **Dev/demo seed**: realistic edge cases (long names, Unicode, empty states, archived records, multi-tenant isolation).
6. **Verify idempotency in CI**: run migrations + seed twice on a fresh DB in CI and compare table row counts and key contents after run 1 vs run 2 to confirm they are identical.

## Pitfalls
- Relying on auto-increment IDs (`user_id = 1`) that shift when seed order changes.
- Seeding passwords with plaintext or weak hashes instead of the app's real password helper.

## Output
Production-guarded, idempotent seed script structure, factory pattern for tests, and edge-case checklist.

## Common failure cases
- Foreign-key order errors on reset: truncate with `TRUNCATE ... RESTART IDENTITY CASCADE` only in local/test envs.
- Slow dev seed: bulk-insert rows in batches rather than one query per record.

See `references/background.md` for background notes, example prompt, and sources.
