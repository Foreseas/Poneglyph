# Background: Write safe database seeds and fixtures

## Example prompt
Write an idempotent seed script for a PostgreSQL SaaS app with 2 tenants, sample users and orders.

## Notes
Transactional test rollbacks or per-test factory helpers keep integration tests fast and isolated.

## Sources
- PostgreSQL documentation, INSERT ON CONFLICT (postgresql.org/docs)
- RFC 2606, Reserved Top Level DNS Names (example.com) (rfc-editor.org/rfc/rfc2606)
