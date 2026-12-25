# Background, measurements and failure modes

Use when writing, reviewing or fixing any code that sends SQL to a
database with data in it that the code did not write itself: request
parameters, JSON bodies, headers, values read back from the database,
queue messages, files, configuration and other services' responses. Also
when a scanner, pen test or bug bounty reports SQL injection (CWE-89),
when choosing a driver or ORM pattern for dynamic filters and sorting,
when reviewing raw-SQL escape hatches in an ORM, and when deciding which
database permissions an application role gets. Inputs are the driver and
ORM with versions, the database engine, every place SQL text is built
from variables, every place a request dictionary or object reaches a
query API, and the roles the application connects as. Produce a sink
inventory classified by SQL slot type, the fix for each slot, the driver
settings to use, the database role layout, and a payload suite that runs
against the real engine.

## Knowledge that changes decisions

SQL injection is a parse problem. Su and Wassermann (POPL 2006) define it
formally: an attack is a query in which a substring that came from input
is not a valid syntactic form at its position in the parse tree (for a
value slot, not a single literal). Their checker built on that definition
had no false positives or negatives on their real-world attack set at
about 3 ms per query. The practical form of the definition: each piece of
input may fill exactly one slot that the code chose before seeing it, and
the question for every query is "which slot type is this, and what turns
this input into that slot type and nothing else?" Values have a mechanism
for that (bind parameters). Identifiers, keywords, operators and whole
fragments do not, which is where most current
injection bugs now live. Review by slot, not by keyword.

The 2026 CWE Top 25 ranks CWE-89 third (second in 2025) with 3,901 CVE
records in twelve months. One
bug in one product can be mass-exploited: the MOVEit Transfer zero-day
CVE-2023-34362 was an unauthenticated SQL injection that the CL0P group
used from 27 May 2023 to steal data (CISA AA23-158A); Emsisoft counted
2,773 affected organizations by June 2024.

### Know where the binding happens

"Parameterized" covers two different mechanisms. Server-side binding
sends the SQL text and the values separately (PostgreSQL extended
protocol, MySQL binary prepared statements); the value never passes
through the SQL parser. Client-side binding escapes each value, quotes
it and splices it into the text before sending (psycopg2, psycopg 3's
`ClientCursor`, PyMySQL, Node `mysql`, PHP PDO with emulated prepares,
which is the pdo_mysql default). Client-side binding is safe only while
the library's idea of the SQL grammar, the connection character set and
the value's type all match what the server will do. Consequences:

- A placeholder inside quotes is a bug in every driver, but only
  client-side drivers make it exploitable. Measured with `' OR 1=1 --`:
  psycopg2 turned `name = '%s'` into `name = '''' OR 1=1 --''` and
  returned every row; psycopg 3 sent `'$1'` and PostgreSQL refused it
  ("could not determine data type of parameter $1"); sqlite3 treated
  `'?'` as a literal and raised "Incorrect number of bindings". Grep for
  `'%s'`, `'?'`, `"%s"` and `'{}'` inside SQL strings.
- Client-side escaping depends on server modes. PyMySQL escapes `'` as
  `\'`; with `NO_BACKSLASH_ESCAPES` reported by the server it switches to
  `''`. A library that cannot see the mode, or a multibyte character set
  such as GBK, where `addslashes` turns `0xbf27` into `0xbf5c27` and
  `0xbf5c` is one character that leaves a bare quote, breaks the escape (Shiflett 2006; the reason
  `mysql_real_escape_string` needs the connection charset). Use utf8mb4
  and set the charset in the connection options, not with `SET NAMES`.
  mysql2 up to 3.24.6 always wrote `\'`, so with `NO_BACKSLASH_ESCAPES` on
  the server even `query("... WHERE x = ?", [value])` was injectable
  (CVE-2026-139877, fixed in 3.25.0). Its `execute()` sends real prepared
  statements and was not affected.
- Emulated prepares bring a second parser. PDO scans the statement for
  `?` and `:name` itself; Kues (Assetnote, DownUnderCTF 2025) showed that
  a user-chosen column name like `` `?#\0` `` makes PDO bind a value
  inside the identifier, and that before PHP 8.4 a PostgreSQL query mixing
  `$pdo->quote()` output with a bound `?` is injectable through `\'` when
  emulation is switched on.
  Never mix hand-built fragments and placeholders under emulation; set
  `PDO::ATTR_EMULATE_PREPARES => false` for MySQL.
- Server-side binding has a structural side effect: PostgreSQL refuses
  "multiple commands into a prepared statement", so psycopg 3 with
  server-side binding and parameters cannot be stacked (a `ClientCursor` binds client-side and does accept several statements). psycopg 3 without parameters, and
  psycopg2 always, accept `select 1; drop table audit` (measured: the
  table was gone).

### Placeholders carry values, never structure

A bound value is a literal. Put a placeholder where an identifier or
keyword belongs and it silently becomes a constant: SQLite's
`ORDER BY ?` with `name DESC` sorted nothing, PostgreSQL's
`ORDER BY %s` likewise, and `SELECT %s` returned the string `'name'` for
every row. Developers who see that move to string formatting, which is
where sort, column, table, direction, `LIMIT`/`OFFSET` keywords,
operators and JSON paths become injectable. Measured on SQLite:
`f"select {col}"` with `name from users union select password from
users --` returned all passwords, and so did a naive `f'"{col}"'`
because the payload closes the quote.

The fix is a map from public names to fixed SQL, not a quoting function:
`{"newest": "created_at DESC", "name": "name ASC"}` or, in SQLAlchemy,
`{"name": users.c.name}` then `.asc()`/`.desc()` chosen from a boolean.
Identifier quoting is the fallback when names really are open-ended
(user-defined tables, reporting tools): double the quote character and
wrap (`"` → `""` in standard SQL, `` ` `` → ` `` ` in MySQL), as psycopg's
`sql.Identifier` and mysqljs `escapeId`/`??` do; measured, both kept the
payload inside one identifier and the database raised "column ... does
not exist". Quoting stops injection but not exposure: any column the role
can read is now selectable or sortable, including `password`.

Sorting is an oracle even when it is not injection. Django's
`order_by(user_value)` rejected `username); select 1 --` with
`FieldError` but accepted `password`; SQLAlchemy 2.1 also resolved
`order_by("password")` and rejected free text there with "Can't resolve
label reference", yet
`order_by(text(user_value))` ran `case when substr((select password ...),
1,1)='p' then name end desc` and changed the row order by the secret's
first character. Allowlist sort fields by public name.

Lists need one placeholder per element (or a driver feature: SQLAlchemy
`bindparam(..., expanding=True)`, PostgreSQL `= ANY(%s)` with an array);
generate `?, ?, ?` from the length, never from the values, and handle the
empty list (SQLAlchemy's expanding IN returned no rows for `[]`).

`LIKE` patterns are values with a second grammar: binding `%` matched all
4 rows and `_____` matched every 5-letter name. Escape the escape character,
`%` and `_` in the user part and add an explicit `ESCAPE` clause when the input
is meant literally (measured on PostgreSQL and SQLite with `ESCAPE '\'`: 0 rows
for an escaped `%`; in MySQL the default escape is a backslash unless
`NO_BACKSLASH_ESCAPES` is set, so `'\'` is mode-dependent there: pick `ESCAPE '!'`). Unescaped wildcards are a data
exposure and a cost problem (leading `%` defeats indexes), not injection.

### Client-side escapers turn non-strings into SQL

Escaping functions format by type. Node `mysql` 2.18.1 (and the
`sqlstring` 2.3.3 it uses) renders an object as `` `key` = value `` and
an array as a list, so `... AND password = ?` with a JSON body
`{"password": 1}` became `` password = `password` = 1 ``, which MySQL
evaluates as true for every row (Flatt Security 2022; measured: the same
SQL logged in as `admin` on SQLite). `stringifyObjects: true` turns
objects into `'[object Object]'`. mysql2 3.24.5 now formats through
`sql-escaper` 1.5.2, which stringified the object in `WHERE` position
(after mysql2 issue #4051, February 2026) but still expanded objects
after `SET ?` (`role = 'admin'` from the body: mass assignment) and
arrays anywhere (`'a', 'b'`). PyMySQL 1.2.3 rejects dicts but turns a
list into `('a','b')` and `True` into `1`. Validate types at the
boundary (schema validation that says "string") before any client-side
driver sees the value; do not rely on the driver version.

### ORMs are safe until a dictionary or a string reaches them

ORM query builders bind values, but three patterns hand structure back to
the caller:

- Dictionary expansion: `Model.objects.filter(**request.data)` lets the
  client choose field names, lookups and reserved keywords. Django
  before 5.2.8/5.1.14/4.2.26 accepted `_connector` there and pasted it
  between conditions (CVE-2025-64459). Measured on 5.2.7:
  `{"username": "nobody", "email": "wrong@x", "_connector": "OR 1=1 OR"}`
  produced `email = ... OR 1=1 OR username = ...` and returned every
  user; 5.2.8 raised `TypeError: The following kwargs are invalid:
  '_connector'`. Earlier Django CVEs hit the same pattern through
  `annotate`/`aggregate`/`extra` aliases (CVE-2022-28346), JSONField keys
  in `values()` (CVE-2024-42005) and `FilteredRelation` aliases
  (CVE-2025-57833). Sequelize 6 before 6.37.8 pasted the text after `::` in
  a JSON key into `CAST(... AS ...)` (CVE-2026-30951): keys from a request
  are structure, not data.
- ORM Leak (Brown, elttam 2024): even with no SQL injection, client-chosen
  lookups form an oracle. `filter(**{"password__startswith": "md5$"})`
  returned 1 row, a wrong prefix 0 (measured, Django 5.2.7), so a hash or
  reset token can be read one character at a time, also across relations
  (`created_by__user__password__startswith`). Ransack, Strapi, Ghost,
  Label Studio and Payload CMS had the same class.
- Raw escape hatches: `raw()`, `extra()`, `RawSQL`, SQLAlchemy `text()`,
  `literal_column`, knex `raw`, Sequelize `literal`, Prisma
  `$queryRawUnsafe`/`$executeRawUnsafe`, ActiveRecord string `where`.
  They are fine with bound parameters (`raw(sql, [value])`,
  `text(":p")`, Prisma tagged `$queryRaw`) and injectable with string
  formatting (measured: Django `raw()` and SQLAlchemy `text()` with an
  f-string returned all rows; with parameters, none).

Allowlist filter keys and lookups explicitly (`{"name": "name__icontains",
"from": "created__gte"}`), never pass request objects into query APIs,
and keep reserved keywords (`_connector`, `_negated`) unreachable.

### Data from your own database is still input

Second-order injection: a value stored safely through a bound insert is
later concatenated into SQL by a job, trigger, report or stored procedure
(`EXECUTE` in PL/pgSQL, `sp_executesql`/`EXEC(@sql)` in T-SQL). Measured:
a user named `admin'--` inserted with parameters, then a string-built
`UPDATE ... WHERE name = '{stored}' AND password = 'pw-evil'` changed the
real admin's password and left the attacker's row untouched. Inside the
database, use `format('%I', ...)` / `%L` or `quote_ident`/`quote_literal`
in PL/pgSQL, `EXECUTE ... USING` for values, and `sp_executesql` with
parameters plus `QUOTENAME` for identifiers.

### Stacked statements multiply impact

Whether `; drop table ...` runs depends on the API: SQLite's
`execute()` refused it ("You can only execute one statement at a time")
but `executescript()` ran it; psycopg2 ran it; psycopg 3 refused it when
parameters were present and ran it without; mysqljs and mysql2 keep
`multipleStatements` false by default. Leave multi-statement modes off
for request-serving connections and never pass user-influenced text to
script APIs. Without stacking, injection still reads data (`UNION`),
infers it (boolean and time-based blind: `pg_sleep(2)` added 2.0 s) and
calls functions.

### Blocklists and input "sanitizing" fail both ways

A keyword or character blocklist sees text, not the parse tree. A regex
list copied from a published "SQL query generator" skill blocked
`O'Brien`, `Rock & Roll; live`, `Please update the settings page` and
`delete my account from the list`, and passed `1 or 1=1` and a
`case when substr((select password ...),1,1)=char(112) ...` oracle
written without quotes (measured). WAFs share the problem at larger scale.
Validation is still useful for types, lengths and formats (an id is an
integer, a date parses), because it shrinks the input space, but it is
not the injection defence. The defence is the slot rule above.

### Least privilege limits writes, not reads

A read-only role contains the worst outcomes of stacked queries:
measured on PostgreSQL 17, the injected `drop table audit` failed with
"must be owner of table audit" and the injected `insert` with
"permission denied". The same role still returned every password through
`UNION SELECT`, because it may read `users`. Give each workload its own
role, grant only the tables and columns it needs (column grants or views
for secrets), keep DDL and `pg_read_server_files`/`FILE`/`xp_cmdshell`
style capabilities away from application roles, and use row-level
security where tenants share tables. Privileges reduce blast radius; they
do not replace binding.

## Method

1. Inventory sinks. Search for every API that sends SQL text
   (`execute`, `query`, `raw`, `text(`, `$queryRawUnsafe`, `knex.raw`,
   `literal`, `createNativeQuery`, `EXEC`, `EXECUTE format`), every string
   operation feeding them (`+`, f-strings, `%`, `.format`, template
   literals, `sprintf`, `String.join`), every request object passed into
   a query API (`**request`, `where: req.query`, Ransack-style params),
   and every quoted placeholder. Include migrations, admin tools, report
   builders, cron jobs and stored procedures.
2. Classify each variable piece by slot: value, list of values, `LIKE`
   pattern, identifier (column/table/schema), keyword or direction,
   number of rows (`LIMIT`), operator, or whole fragment (filter
   expressions, JSON paths, full-text query syntax).
3. Fix by slot. Values: bind. Lists: one placeholder per element or an
   array parameter. `LIKE`: bind plus wildcard escaping when literal.
   Identifiers, keywords, operators, directions: map public names to
   fixed SQL, and quote identifiers with the driver's identifier API only
   when the set is genuinely open. `LIMIT`/`OFFSET`: parse as bounded
   integers and bind. Whole fragments: build them from a small grammar
   you parse (allowed fields, operators and types), never accept SQL.
4. Check the driver mode. Note server- versus client-side binding,
   emulated prepares, `stringifyObjects`, multi-statement flags, charset,
   and `NO_BACKSLASH_ESCAPES`. Prefer server-side binding where the
   driver offers it; reject non-string types for string fields before
   client-side escaping.
5. Close ORM pass-throughs. Replace `filter(**params)`, `order_by(param)`
   and `where: req.body` with explicit allowlists of fields and lookups;
   exclude secret columns from filterable and sortable sets; upgrade
   Django to the latest security release (the `_connector` fix is old: also
   CVE-2026-132092, `range`/`in` lookups on aliases or key transforms with
   percent signs, fixed 2026-12-02 in 5.2.20, 6.0.11 and 6.1.4).
6. Trace stored data. For each value read from the database, a file, a
   queue or another service, follow it to the next SQL sink and apply the
   same slot rule; review dynamic SQL inside the database.
7. Contain. Separate roles per workload, no DDL or file/OS functions for
   application roles, read-only replicas or roles for read paths, column
   grants or views for secrets, multi-statement execution off, and
   database errors kept out of responses (error-based extraction): the
   client gets one generic message, the driver error goes to the server log
   (OWASP Error Handling Cheat Sheet); a correlation id in both links them.
8. Prove it against the real engine. For every sink, send a payload suite
   through the public interface and assert what a correct fix produces, not
   "nothing changed". A payload in a value slot is plain data: seed a row
   whose value is exactly the payload and expect exactly that row back; for
   a payload that matches nothing expect an empty result that equals the
   result for a harmless non-matching string (do not compare it with the
   unfiltered list); never expect arbitrary filter input to leave the
   result set as it was. Assert also: no side effects (row counts, tables
   and the audit log unchanged), a generic client error with no SQL text,
   driver name, table or column in the body, and the full error in the
   server log only. Payloads: quote breakers (`'`, `"`, `\'`, `` ` ``),
   tautologies (`' OR '1'='1' --`), comments (`--`, `#`, `/**/`), `UNION
   SELECT`, stacked statements, time delays (`pg_sleep`, `SLEEP`, `WAITFOR
   DELAY`) with a timing assertion, wildcards (`%`, `_` match literally),
   objects and arrays in JSON bodies, extra dictionary keys (`_connector`,
   `password__startswith`), sort keys naming secret columns (rejected, not
   "ignored"), and stored values containing quotes replayed through
   background jobs. SQLite stand-ins miss engine-specific behaviour
   (multi-statement rules, escapes, casts); run the suite on the production
   engine. Add a static check (Semgrep/CodeQL rules for string formatting
   into SQL APIs) to stop regressions, and run sqlmap against staging for
   coverage of blind techniques.

## Boundaries and failure modes

- This skill covers SQL databases. NoSQL operator injection
  (`{"$ne": null}` in MongoDB), LDAP, XPath, OS-command and template
  injection share the type-confusion lesson but have their own grammars.
- Authorization stays separate: a perfectly bound
  `where id = ?` with a user-chosen id is an object-level authorization
  question (see enforce-object-level-authorization).
- Escaping is not obsolete everywhere: some places accept no parameters
  (DDL, `SET` statements, some `COPY`/`LOAD` forms, PostgreSQL `LISTEN`
  channel names). Use the driver's literal and identifier helpers there
  and validate against a strict pattern first.
- Prepared statement caching, connection poolers (PgBouncer transaction
  mode) and server-side binding can conflict; turning prepares off to fix
  a pooler issue may switch a driver back to client-side interpolation.
  Re-check step 4 after such changes.
- Stored procedures are not automatically safe; they are safe when they
  contain no dynamic SQL built from parameters. A PostgreSQL `SECURITY DEFINER`
  function also needs a fixed `search_path` that excludes schemas writable by
  untrusted users, and restricted EXECUTE grants.
- Measurements here are from specific versions; drivers change defaults
  (mysql2's object handling changed in 2026). Re-run the probes in the
  tables for the versions you use.

## Sources

- Su, Wassermann: "The Essence of Command Injection Attacks in Web
  Applications", POPL 2006 (formal definition, SqlCheck evaluation).
- Halfond, Viegas, Orso: "A Classification of SQL-Injection Attacks and
  Countermeasures", ISSSE 2006 (attack types: tautology, union, piggy-
  backed, inference, stored procedures, alternate encodings).
- OWASP SQL Injection Prevention and Query Parameterization Cheat Sheets
  (defence options, identifier allowlisting, least privilege).
- MITRE 2026 CWE Top 25 (CWE-89 at rank 3) and 2025 (rank 2); CISA
  AA23-158A (CL0P, MOVEit CVE-2023-34362); Emsisoft MOVEit tally.
- Django security releases 5.2.8/5.1.14/4.2.26, 5 November 2025
  (CVE-2025-64459, GHSA-frmv-pr5f-9mcr) and earlier advisories
  CVE-2022-28346, CVE-2024-42005, CVE-2025-57833.
- Brown (elttam): "plORMbing your Django ORM", June 2024 (ORM Leak
  conditions, relational filtering, Ransack/Strapi/Ghost precedents).
- Flatt Security (stypr): "Finding an unseen SQL Injection by bypassing
  escape functions in mysqljs/mysql", 2022; node-mysql2 issue #4051 and
  PR #4054 (February 2026, `sql-escaper` object handling);
  GHSA-f763-mv98-7rv9 / CVE-2026-139877 (mysql2, `NO_BACKSLASH_ESCAPES`,
  December 2026); GHSA-6457-6jrx-69cr / CVE-2026-30951 (Sequelize JSON cast).
- Kues (Assetnote/Searchlight Cyber): "A Novel Technique for SQL Injection
  in PDO's Prepared Statements", July 2025.
- Shiflett: "addslashes() Versus mysql_real_escape_string()", 2006 (GBK).
- psycopg 3 documentation, "Server-side binding" and "Differences from
  psycopg2"; PostgreSQL docs on `format()`/`quote_ident` and the extended
  query protocol.
- Local measurements, October 2026, see the [tables](sqli-tables.md).
- GitHub skill file reviewed as comparison (cerbug45 sql-query-generator,
  mirrored in openclaw skill collections): it recommends parameterized
  queries but adds a regex `INJECTION_PATTERNS` blocklist as a defence;
  run against realistic input, that list blocked ordinary names and
  sentences and passed a quote-free blind payload. It has no slot model,
  nothing on identifiers, client-side binding, object expansion, ORM
  dictionary expansion or second-order injection, so it was not used as a
  base.
