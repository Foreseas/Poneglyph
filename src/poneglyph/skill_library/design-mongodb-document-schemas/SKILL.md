---
name: design-mongodb-document-schemas
description: "Use this when modeling data in MongoDB: embed vs reference, array growth, the 16 MB document limit, indexes for query shapes, transactions, and schema validation. Covers the ESR index rule, unbounded arrays, multikey index limits, and shard key choice."
metadata:
  version: "1.0.1"
  tags: "mongodb, document-model, embedding, schema-design, esr-rule, shard-key, indexes"
  example-task: "Our MongoDB orders collection embeds all status events in an array; some documents near 16 MB and updates got slow. Redesign the schema and indexes."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Design mongodb document schemas

## Decision table

| Situation | Do |
| --- | --- |
| Child data read together, bounded size | embed |
| Unbounded or independently queried child data | separate collection with reference (or bucket pattern) |
| Compound index order | Equality fields, then Sort, then Range (ESR) |
| Enforce shape | $jsonSchema validator with validationLevel moderate during migration |

## Commands and code

```javascript
db.orders.createIndex({ customerId: 1, createdAt: -1, total: 1 })  // E, S, R
db.createCollection('events', { validator: { $jsonSchema: { required: ['orderId', 'at'], properties: { at: { bsonType: 'date' } } } } })
db.orders.find({ customerId: 7 }).sort({ createdAt: -1 }).explain('executionStats')
// bucket: one doc per order per day with events array capped at 200
```

## Pitfalls

- $push into ever-growing arrays makes documents move and indexes on the array explode (multikey).
- In a compound multikey index, each document can have at most one indexed field whose value is an array.
- Multi-document transactions exist (4.0+) but have time limits (60s default) and cost; design so most writes touch one document.
- Monotonic shard keys (ObjectId, timestamps) send all inserts to one shard; use hashed or compound keys.
