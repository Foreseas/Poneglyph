---
name: write-contract-tests-between-services
description: "Use this when services or a frontend and backend break each other with API changes despite unit tests. Covers consumer-driven contracts with Pact, provider verification in CI, can-i-deploy gates, schema-based alternatives (OpenAPI diff), and what contract tests should not cover."
metadata:
  version: "1.0.1"
  tags: "contract-testing, pact, consumer-driven-contracts, openapi-diff, can-i-deploy, microservices, api-testing"
  example-task: "Our mobile app broke after the orders service renamed a field; integration environments are flaky. Introduce contract tests."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write contract tests between services

## Decision table

| Situation | Do |
| --- | --- |
| Known consumers you control | Pact consumer tests generate contracts, provider verifies in its CI |
| Public API with unknown consumers | OpenAPI as contract + breaking-change diff (oasdiff, openapi-diff) in CI |
| Deploy safety | pact-broker can-i-deploy before releasing either side |
| Provider needs specific data | provider states set up fixtures per interaction |

## Commands and code

```bash
pact-broker publish ./pacts --consumer-app-version $GIT_SHA --branch $BRANCH
pact-broker can-i-deploy --pacticipant orders-api --version $GIT_SHA --to-environment production
oasdiff breaking base.yaml head.yaml --fail-on ERR
```

## Pitfalls

- Contract tests verify shape and interaction, not business logic; keep assertions on fields the consumer actually uses.
- Overly strict matchers (exact values) create brittle contracts; use type and regex matchers.
- Contracts only help if the provider verifies against the deployed consumer versions, not just main.
- Record deployments (record-deployment, or record-release for apps with several live versions) or can-i-deploy cannot know what is live.
