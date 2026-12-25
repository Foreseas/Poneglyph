---
name: prevent-nosql-injection
description: "Use this when querying MongoDB or other document stores with values taken from JSON bodies, query strings or GraphQL variables. Covers operator injection ({\"$ne\": null}, $where, $regex), qs-style bracket parsing turning strings into objects, type checks at the boundary, and disabling server-side JavaScript."
metadata:
  version: "1.0.2"
  tags: "nosql-injection, mongodb, operator-injection, express, qs, mongoose, sanitize"
  example-task: "POST /login does users.findOne({user: req.body.user, pass: req.body.pass}); attackers send {\"pass\": {\"$ne\": null}} and log in. Fix and add a test."
  status: "verified"
  verified-by: "compared the table, code and pitfalls against the MongoDB manual, the Mongoose source, changelog and migration guide, the Express docs and source and the PortSwigger page on NoSQL injection; ran the zod example (3.25.76) and the query and form parsers of Express 4.21.2 with qs 6.13.0"
  sources-checked: "2026-12-25"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without (version 1.0.1)"
  not-checked: "MongoDB, Mongoose and Express 5 were read, not run; GraphQL variables"
---

# Prevent nosql injection

## Decision table

| Situation | Do |
| --- | --- |
| Field should be a scalar | validate type (string/number) before building the query; reject objects and arrays; wrap user strings in aggregation expressions with $literal |
| Query string parser builds objects (a[$ne]=1) | configure the parser for flat values or validate after parsing |
| Need user-driven regex search | escape the input and anchor it; cap length |
| $where, $function, mapReduce with user input | do not; disable server-side JS (security.javascriptEnabled: false) |

## Commands and code

```javascript
const { z } = require('zod');
const Login = z.object({ user: z.string().max(100), pass: z.string().max(200) }).strict();
const { user, pass } = Login.parse(req.body); // objects like {$ne:null} fail here
// Mongoose: mongoose.set('sanitizeFilter', true) wraps $-keys in $eq (6.0+; gaps were closed up to 8.24.10 and 9.12.2, so update)
// regex: new RegExp('^' + escapeRegExp(q)) with q.length <= 50
```

## Pitfalls

- Stripping keys that start with $ is incomplete: dotted keys and nested objects still change query meaning; validate shape instead.
- Mongoose casting is no protection, not even for a `String` field: `{ $ne: null }`, `$gt`, `$in` and `$regex` are valid filters for it,
  raise no CastError and reach the database. Fields typed Mixed and raw filter objects are open as well.
- Never compare passwords in the query; fetch by user and verify the hash in code.
- Express 5 changed the default query parser to 'simple'; Express 4 uses qs and creates nested objects from brackets, in the query string and in `express.urlencoded()` bodies. JSON bodies carry objects in every version.

## Sources

- MongoDB manual, server-side JavaScript: https://www.mongodb.com/docs/manual/core/server-side-javascript/
- MongoDB manual, `$literal`: https://www.mongodb.com/docs/manual/reference/operator/aggregation/literal/
- Mongoose, operators of the String type: https://github.com/Automattic/mongoose/blob/master/lib/schema/string.js
- Mongoose, sanitizeFilter and trusted(): https://mongoosejs.com/docs/migrating_to_6.html
- Mongoose changelog: https://github.com/Automattic/mongoose/blob/master/CHANGELOG.md
- Express, moving to version 5: https://expressjs.com/en/guide/migrating-5.html
- PortSwigger, NoSQL injection: https://portswigger.net/web-security/nosql-injection
