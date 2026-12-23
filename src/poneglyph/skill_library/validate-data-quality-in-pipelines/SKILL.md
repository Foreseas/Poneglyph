---
name: validate-data-quality-in-pipelines
description: "Use this when pipelines load bad data silently (nulls, duplicates, schema drift, volume drops) and dashboards show wrong numbers. Covers checks at ingestion and after transformation, dbt tests, Great Expectations/Soda style assertions, freshness and volume anomaly checks, quarantine tables, and fail vs warn policies."
metadata:
  version: "1.0.1"
  tags: "data-quality, dbt-tests, data-validation, great-expectations, freshness, anomaly-detection, data-engineering"
  example-task: "Revenue dashboards showed zero for a day because an upstream feed sent an empty file and the job succeeded. Add data quality checks."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Validate data quality in pipelines

## Decision table

| Situation | Do |
| --- | --- |
| Primary keys and joins | unique + not_null tests; relationships tests for foreign keys |
| Volume | row count within expected range vs trailing average; fail on zero |
| Freshness | max(loaded_at) within SLA (dbt source freshness) |
| Bad rows but job must continue | quarantine table + alert, do not drop silently |

## Commands and code

```yaml
models:
  - name: fct_orders
    columns:
      - name: order_id
        tests: [unique, not_null]
      - name: customer_id
        tests: [{ relationships: { arguments: { to: ref('dim_customers'), field: customer_id } } }]  # arguments: dbt 1.10.5+
sources:
  - name: shop
    freshness: { error_after: { count: 6, period: hour } }
    loaded_at_field: _loaded_at
```

## Pitfalls

- Checks that only warn are ignored; decide which ones block publishing.
- Testing only final tables makes root causes hard to find; test at source and staging too.
- Static thresholds break with growth; compare against recent history.
- An empty input file should fail the job unless emptiness is a valid, expected state.
