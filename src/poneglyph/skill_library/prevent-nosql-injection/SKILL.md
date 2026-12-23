---
name: prevent-nosql-injection
description: "Use this when querying MongoDB or other document stores with values taken from JSON bodies, query strings or GraphQL variables. Covers operator injection ({\"$ne\": null}, $where, $regex), qs-style bracket parsing turning strings into objects, type checks at the boundary, and disabling server-side JavaScript."
metadata:
  version: "1.0.1"
  tags: "nosql-injection, mongodb, operator-injection, express, qs, mongoose, sanitize"
  example-task: "POST /login does users.findOne({user: req.body.user, pass: req.body.pass}); attackers send {\"pass\": {\"$ne\": null}} and log in. Fix and add a test."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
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
// Mongoose: mongoose.set('sanitizeFilter', true) wraps $-keys in $eq (6.0+)
// regex: new RegExp('^' + escapeRegExp(q)) with q.length <= 50
```

## Pitfalls

- Stripping keys that start with $ is incomplete: dotted keys and nested objects still change query meaning; validate shape instead.
- Mongoose casting does not protect fields typed Mixed or queries built with raw filter objects.
- Never compare passwords in the query; fetch by user and verify the hash in code.
- Express 5 changed the default query parser to 'simple'; Express 4 uses qs and creates nested objects from brackets.
