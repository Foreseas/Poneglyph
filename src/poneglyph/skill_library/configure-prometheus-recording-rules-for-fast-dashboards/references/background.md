# Configure Prometheus recording rules for fast dashboards: background

## Notes
Rules within the same `group` execute sequentially in file order, allowing a second rule to safely build on a metric recorded by the first rule.

## Result format
Validated, canonically named Prometheus recording rules delivering sub-second dashboard loads with bounded TSDB cardinality.

## Failure cases
- `promtool check rules` passes but dashboards show gaps: rule group evaluation time exceeded `interval`—split heavy queries into separate parallel rule groups or reduce label cardinality.
- Recorded series missing expected labels: `sum by (...)` omitted a label required by dashboard dropdowns—include only the exact filter labels needed.

## Sources (checked 2026-12-23)
- Prometheus Official Documentation: Recording Rules & Best Practices (https://prometheus.io/docs/practices/rules/)
- Prometheus Official Documentation: Defining Recording Rules & promtool Validation (https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/)
