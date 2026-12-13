# Burn-rate math, tables and rule checklist

Numbers below are worked examples to check a design, not recommended
thresholds. Replace them with the service's own SLO, window and traffic.

## Core formulas

```text
budget ratio          = 1 - SLO                      (99.9% -> 0.001)
burn rate             = error ratio / budget ratio
threshold error ratio = burn rate x budget ratio
budget spent at fire  = burn rate x long window / SLO window
time to exhaustion    = SLO window / burn rate
detection time        = long window x burn rate x budget ratio / error ratio
                        (only when error ratio >= threshold; else never)
max possible burn     = 1 / budget ratio             (100% errors)
```

For a burn rate b chosen from a budget fraction f spent in window w:
`b = f x SLO window / w`.

## 99.9% over 30 days (720 hours, budget = 43.2 min of total outage)

| Severity | Long | Short | Burn | Threshold error ratio | Budget spent | Empty in |
| --- | --- | --- | --- | --- | --- | --- |
| Page | 1 h | 5 min | 14.4 | 1.44% | 2% | 50 h |
| Page | 6 h | 30 min | 6 | 0.6% | 5% | 5 days |
| Ticket | 24 h | 2 h | 3 | 0.3% | 10% | 10 days |
| Ticket | 3 days | 6 h | 1 | 0.1% | 10% | 30 days |

Detection for a total outage on the fast page: 60 min x 0.0144 = about 52 s on
the long window (the 5 min window crosses after about 4 s). For a 5% error
ratio: 60 x 0.0144 / 0.05 = about 17 min. A 1% error ratio never meets the
fast page (below 1.44%) but meets the 6 h page after 6 x 60 x 0.006 / 0.01 =
216 min.

Check generated comments with these numbers. Common mistakes in copied
templates: "14.4x = 5% in 1 h" (it is 2%), "14.4x exhausts the budget in 2 h"
(it is 50 h at 30 days), and short windows without the matching long window.

## Other targets, same budget fractions

The burn rates depend only on the budget fractions and window lengths, so
they stay 14.4 / 6 / 3 / 1 for any target with a 30-day window. What changes
is whether they are reachable and how fast a full outage drains the budget.

| SLO | Max burn | 14.4x reachable | Full outage empties 30 days in |
| --- | --- | --- | --- |
| 90% | 10 | No: use lower burn rates or longer windows | 3 days |
| 95% | 20 | Yes (72% errors needed) | 1.5 days |
| 99% | 100 | Yes | 7.2 h |
| 99.9% | 1,000 | Yes | 43 min |
| 99.99% | 10,000 | Yes | 4.3 min |
| 99.999% | 100,000 | Yes, but alerts arrive too late | 26 s |

For a 28-day window (672 h) the 2% / 1 h page is 13.44x and the 5% / 6 h page
is 5.6x. Recompute rather than reuse 14.4 and 6.

## Low-traffic cut-off

One failure among N requests in the long window is an error ratio of 1/N. It
alone trips a rule with burn b when `1/N > b x budget ratio`, that is when
`N < 1 / (b x budget ratio)`.

- 99.9% SLO, 14.4x over 1 h: fewer than about 69 requests per hour and a
  single error pages.
- Same SLO, 6x over 6 h: fewer than about 167 requests in six hours.

Guards, each with a recall cost to state:

- Minimum events: add "and total events in the long window > M" to the page
  rule. A real outage in a quiet hour now waits for the ticket rule.
- Synthetic traffic: probers that exercise the critical journey and count in
  the SLI. They cover only the paths they exercise and can mask real-user
  failures they do not reproduce.
- Aggregation: alert on a group of related services that share a failure
  domain. A total failure of one small member may not move the group.
- Product changes: client retries with backoff or store-and-forward so one
  failure costs less, or a lower SLO agreed with the owner.

## Rule-shape checklist

```text
ratio(window)  = sum(rate(bad[window])) / sum(rate(total[window]))
                 (sum across instances first, divide second)
page   if (ratio(1h)  > 14.4 * budget and ratio(5m)  > 14.4 * budget)
       or (ratio(6h)  > 6    * budget and ratio(30m) > 6    * budget)
ticket if (ratio(24h) > 3    * budget and ratio(2h)  > 3    * budget)
       or (ratio(3d)  > 1    * budget and ratio(6h)  > 1    * budget)
guard  if total events missing or dropped far below normal for N minutes
inhibit slow-burn page and tickets while the fast-burn page fires
```

- Good and total come from the same population and the same label filters.
- Latency "good" uses an exact histogram bucket boundary, or a counter of
  requests under the threshold; interpolated percentiles are not ratios.
- Rate windows are several scrape intervals long; the 5 min short window
  needs a scrape interval of about a minute or less.
- Long windows (3 days, 30 days) come from recording rules of summed counts,
  not from averaging five-minute ratios.
- Duration clauses, if any, are a minute or two of debounce.
- Each page carries SLI name, burn rate, budget remaining, dashboard and
  runbook link.

## Backtest

Replay at least the last one to three months of SLI data through the rules
and list every firing with time, severity and duration. Match against the
incident log and support-ticket spikes:

- Incidents with no firing are recall gaps: check the SLI implementation
  (measured too far from users, retries hiding failures, missing data) before
  lowering thresholds.
- Firings with no user impact are precision gaps: check low traffic, counting
  rules and whether the SLO is stricter than users need.
- Firings per on-call shift is the load figure to review with the owner.
