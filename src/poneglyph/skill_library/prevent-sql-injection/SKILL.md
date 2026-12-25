---
name: prevent-sql-injection
description: "Keep attacker-controlled input from changing the structure of the SQL an application runs, in raw drivers, query builders, ORMs and stored procedures. Bind every value and know whether the driver binds on the server or splices escaped text on the client, map column names, sort keys and directions through an allowlist because placeholders carry only values, never expand a request dictionary into ORM keyword arguments, check value types before client-side escapers turn objects into SQL, escape LIKE wildcards, treat stored data as untrusted (second-order injection), keep multi-statement execution off, return generic client errors, limit blast radius with least-privilege roles, and test with a payload suite that expects literal handling of the payload, not unchanged results."
metadata:
  version: "1.0.3"
  tags: "sql-injection, sqli, cwe-89, owasp-a03, parameterized-queries, prepared-statements, bind-parameters, placeholders, server-side-binding, client-side-binding, emulated-prepares, pdo-emulate-prepares, dynamic-sql, string-built-sql, f-string-sql, quoted-placeholder, order-by-injection, dynamic-sort, column-name-injection, identifier-injection, identifier-quoting, allowlist-identifiers, like-wildcards, in-list, second-order-sql-injection, stacked-queries, multiple-statements, blind-sql-injection, time-based-blind, union-based-sqli, orm-injection, orm-leak, django-orm, queryset-filter-kwargs, cve-2025-64459, sqlalchemy-text, psycopg, psycopg2, pymysql, node-mysql, mysqljs, mysql2, stringifyobjects, type-confusion-sqli, login-bypass, prisma-queryrawunsafe, knex-raw, sequelize-literal, sqli-blocklist, escaping-vs-parameterization, least-privilege-database, sqlite3-executescript, moveit"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Flask reporting API builds queries with f-strings for the sort column and date range, an admin search passes request.GET straight into Django's User.objects.filter(**params), a Node login checks connection.query('... AND password = ?', [req.body.password]) with the mysql package, and a nightly job re-uses stored usernames in string-built UPDATE statements. A pen test found a time-based blind SQL injection in the report endpoint. Find every injection path, fix each by the kind of SQL slot it fills, and add tests and database permissions that would have caught or contained it."
  resources: "references/sqli-tables.md, references/background.md"
  basis: "OWASP SQL Injection Prevention and Error Handling cheat sheets read 2026-12-12; earlier local driver measurements in the tables file; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  status: "verified"
  verified-by: "compared the Su and Wassermann paper, the OWASP cheat sheets on SQL injection and error handling, the 2026 CWE list, Django's security releases, the articles by elttam, Flatt Security, Assetnote and Shiflett, the PDO, psycopg and mysql2 documentation and the 2026 advisories; the SQLite rows were run again on 3.50.4 with the same results"
  sources-checked: "2026-12-25"
  not-checked: "the measurements on PostgreSQL, Django, SQLAlchemy, PyMySQL and the Node libraries were not run again; the CISA advisory AA23-158A, the Halfond paper and the OWASP Query Parameterization sheet were not opened"
---
# Prevent SQL injection

Use when writing, reviewing or fixing code that sends SQL with data the code did not write itself (request parameters, JSON bodies, headers, values read back from the database, queue messages, files); when a scanner or pen test reports CWE-89; when choosing a driver or ORM pattern for dynamic filters and sorting; when reviewing raw-SQL escape hatches; when deciding database roles. Inputs: driver, ORM and database versions, every place SQL text is built from variables, every place a request dictionary reaches a query API, the roles the app connects as. Output: sink inventory by slot type, the fix per slot, driver settings, role layout, a payload suite for the real engine.

## Decision rules

- Review by slot, not keyword: each input fills one slot the code chose beforehand. Values bind; identifiers, keywords, operators and fragments cannot.
- Bind every value. Know whether the driver binds on the server (PostgreSQL extended protocol, psycopg 3) or splices escaped text on the client (psycopg2, PyMySQL, mysql, `query()` of mysql2, PDO with emulated prepares). Client-side escaping must match the server's SQL mode: mysql2 before 3.25.0 was injectable through bound `?` values when MySQL ran with `NO_BACKSLASH_ESCAPES` (CVE-2026-139877); update, or use `execute()`. A placeholder inside quotes (`'%s'`) is a bug everywhere and exploitable wherever the client substitutes text (what the parser recognises differs: PHP 8.4 PDO changed its emulation parser).
- Placeholders carry values only: `ORDER BY ?` sorts nothing, `SELECT ?` returns a constant. Do not "fix" that with string formatting. Sort column, direction, table and operator come from an allowlist map of public names to fixed SQL (`{"newest": "created_at DESC"}`). Quote identifiers with the driver's identifier API only when names are truly open, and still allowlist: quoting stops injection, not sorting by `password`.
- Lists: one placeholder per element or an array parameter, handle the empty list. `LIMIT`/`OFFSET`: bounded integers, bound. `LIKE`: bind and escape the escape character, `%` and `_` plus an explicit `ESCAPE '!'` (not `'\'`, which MySQL reads mode-dependently) when the input is literal.
- Client-side escapers turn objects and arrays into SQL (`{"password": 1}` became a true condition in mysql): validate types at the boundary before the driver sees a value.
- Never expand a request dictionary into an ORM (`filter(**request.data)`, `where: req.body`): allowlist fields and lookups, keep `_connector` unreachable, keep secret columns out of filterable and sortable sets (ORM leak via `password__startswith`). Raw escape hatches (`raw`, `text`, `$queryRawUnsafe`) get bound parameters only.
- Stored data is input: a name inserted safely and later string-built into a job, trigger or procedure is second-order injection. Use `format('%I', ...)`, `EXECUTE ... USING`, `QUOTENAME` inside the database.
- Blocklists and regex sanitizing block ordinary text and miss quote-free payloads; validate types and lengths for hygiene, not as the defence.
- Multi-statement modes off; separate least-privilege roles per workload, no DDL or file/OS functions, column grants or views for secrets. Grants decide which tables and columns an injected query can read; UNION read `users` only because the role had SELECT on it, so grant per table and column.
- Errors: the client gets one generic message (plus a correlation id); the driver error with SQL text goes to the server log only.

## Tests that must exist (run on the production engine)

- Per sink, a payload suite through the public interface: quote breakers, tautology, comments, UNION, stacked statements, time delay with timing assertion, wildcards, objects/arrays in JSON, `_connector`, `password__startswith`, secret sort keys, stored quotes replayed through jobs.
- Expect literal data handling, not "unchanged results": a row whose value is exactly `' OR '1'='1' --` is found by that payload and only by it; a non-matching payload returns an empty list equal to the result for a harmless non-matching string. Never assert that arbitrary filter input leaves the result set as it was.
- Side effects absent (row counts, tables, audit log); no delay; wildcards match literally.
- Failure responses are generic: same status and body for a syntax error, a type error and an unknown sort key, and nothing from the body names SQL, driver, table or column.
- A static check for string formatting into SQL APIs runs in CI.

Done when every sink is classified and fixed by slot, drivers are in a known binding mode, ORM pass-throughs are allowlisted, roles are least-privilege, and the suite passes.

## Boundaries

Driver measurements, ORM and escaper cases, second-order and privilege data: [background](references/background.md); [tables](references/sqli-tables.md). NoSQL operator injection, authorization of a bound `id` and general code review are separate skills.
