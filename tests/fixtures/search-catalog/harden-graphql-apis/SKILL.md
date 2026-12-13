---
name: harden-graphql-apis
description: "Protect GraphQL APIs from expensive queries, batching abuse and clients that send too many requests."
metadata:
  version: "1.0.0"
  tags: "graphql, api, query-cost, depth-limit"
  example-task: "Attackers send deeply nested GraphQL queries to our API."
---

# Harden graphql apis

Limit depth and cost per request and throttle clients that exceed their budget.
