---
name: design-slo-alerts
description: "Replace noisy threshold alerts with alerts that wake a human only when users are at risk: define SLIs as good over total events, set SLO targets and windows, page on multiwindow multi-burn-rate rules, ticket on slow burns, guard low traffic and missing data, and backtest. Use when on-call is flooded, an outage was missed, a new service needs alerts, or when reviewing Prometheus, Sloth, Pyrra or vendor SLO rules. Gives the numbers and traps models usually miss: 14.4x over 1 h with a 5 min confirm window and 6x over 6 h with 30 min for a 30-day window, histogram buckets that must contain the latency threshold, absent() for silent targets, minimum-event guards, and never averaging quantiles."
metadata:
  version: "1.0.1"
  tags: "slo, sli, slo-alerting, error-budget, burn-rate, multiwindow, multi-burn-rate, alerting, paging, on-call, alert-fatigue, pager-noise, symptom-alert, cause-alert, availability-slo, latency-slo, good-total-ratio, recording-rule, prometheus-alert, low-traffic, absent-metric, nodata, runbook, golden-signals, precision-recall, backtest-alerts, error-budget-policy, burn-rate, multiwindow, prometheus, sloth, pyrra, error-budget, histogram-buckets"
  requires: "code-reading, metrics-access"
  example-task: "Our on-call gets paged twenty times a night by error-rate and CPU alerts and still missed last week's checkout outage; replace them with alerts tied to our 99.9% availability and latency SLOs."
  resources: "references/burn-rate-math.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text and Google SRE Workbook alerting-on-SLOs burn-rate table from general knowledge, not re-read in this pass"
  not-checked: "Sloth and Pyrra current rule output"
---

# Design SLO alerts

Inputs: user journeys and request types that matter, metrics available
(load balancer, server, client, probes), SLO targets and window, traffic
volume and daily shape, on-call setup, recent incident timelines. Output:
SLI definitions, urgent and ticket rules, low-traffic and missing-data
guards, runbook links, alerts to delete or demote, backtest evidence.

## Decision rules

- SLI = good events / total events over the same population (successful requests / valid requests; requests under 300 ms / requests). Measure as close to the user as possible (load balancer or client), exclude only what users do not experience.
- Budget for a 30-day window: 99.9 percent allows 43.2 minutes of full outage; burn rate 1 spends it exactly in 30 days.
- Alert urgently on two burn-rate rules, each with a long and a short window that must both exceed the rate: 14.4x over 1 h and 5 min (2 percent of budget), 6x over 6 h and 30 min (5 percent). Ticket on 1x over 3 days and 6 h (10 percent). The short window makes alerts stop soon after recovery.
- Latency SLIs from histograms need a bucket boundary exactly at the threshold (for example `le="0.3"`); otherwise you count interpolated guesses. Count good as the bucket's cumulative count, never compute from `histogram_quantile`, and never average quantiles across instances.
- Low traffic: one failure in ten requests is a 10 percent error rate; add a minimum event count to urgent rules, use synthetic probes to create traffic, or aggregate related services.
- Missing data must alert: a scrape target that disappears makes ratios empty, not bad; add `absent()` or up-checks with their own ticket or page.
- Every urgent alert links a runbook and names the user impact; causes (CPU, disk, queue depth) become dashboards or tickets, not urgent alerts, unless they predict imminent user impact with no SLI signal.
- Use recording rules for the ratios over each window; generators such as Sloth or Pyrra produce these, but review their windows and thresholds.
- Backtest against recent incidents and quiet weeks before switching; delete or demote the old threshold alerts in the same change.

## Method

1. Choose journeys and SLIs; write each as a good/total query.
2. Set targets with the product owner; compute budgets.
3. Write recording rules and the burn-rate urgent and ticket rules; math in [burn rate math](references/burn-rate-math.md).
4. Add low-traffic and missing-data guards; attach runbooks.
5. Backtest and inject failures (error spike, latency spike, dropped target); then retire old alerts.

Background: [background](references/background.md).

## Boundaries

Rollout gates that use SLIs: progressive rollouts skill. Health checks:
graceful shutdown and health checks skill. Done when urgent alerts fire for budget
threats in backtests, stay quiet otherwise, and old noise is gone.
