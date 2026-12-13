# Design SLO alerts: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when a service needs alerts that wake a human only for problems that
threaten users: a new service getting its first alerts, an on-call rotation
drowning in noise, an outage that alerts missed, a move from threshold alerts
(error rate > 1%, CPU > 80%, p99 > 500 ms) to SLO-based alerting, or a review
of generated burn-rate rules. Inputs are the user journeys and request types
that matter, the metrics that exist (load balancer, server, client, probers),
the SLO targets and window, traffic volume and its daily shape, who is on call
and when, and recent incidents with their timelines. Produce SLI definitions
as good/total ratios, page and ticket rules with burn rates and windows, the
guards for low traffic and missing data, a runbook link per page, the list of
existing alerts to delete or demote, and evidence from backtests or injected
failures that the rules fire when they should and stay quiet otherwise.

## Knowledge

An alert is a request for human action. Pages and tickets are the only two
forms worth having; email alerts and chat notifications nobody owns decay into
noise. A page must be urgent, actionable, user-visible now or imminently,
novel, and need judgment; a page with a rote response should be automated, and
a page someone can safely ignore should not exist. Alert on symptoms (users
get errors or slowness) and keep cause signals (CPU, queue depth, replica lag,
one dead task) on dashboards for diagnosis. The exceptions are definite,
imminent causes with no symptom yet, such as a disk that fills in four hours or
zero remaining redundancy.

Express every SLI as good events / total events over the same population:
successful requests / all requests, requests under 300 ms / all requests,
records fresher than 10 minutes / records read. Latency then becomes a ratio
with an error budget instead of a percentile, and one rule shape covers every
SLI. The SLI implementation decides what the alert can see: server logs miss
requests that never arrive, load balancer metrics see more, client
instrumentation and probers see the most. Count the final outcome of the user
operation, not each retry attempt, or retries will hide failures. Decide
explicitly how client errors, rate-limit rejections, degraded fallbacks and
timeouts count, and write it down.

The error budget is 1 - SLO of the events in the SLO window. Burn rate is the
observed error ratio divided by that budget ratio: burn rate 1 spends exactly
the budget by the end of the window, burn rate 10 spends it in a tenth of the
window. An alert that fires when burn rate exceeds b over window w has fired
only after b x w / window of the budget is gone, so choose the budget fraction
worth a page and derive b. Four properties are traded against each other:
precision (fired alerts that mattered), recall (significant events that
alerted), detection time and reset time (how long it keeps firing after the
problem stops).

Simpler rules fail in known ways. Alerting when the error ratio over 10
minutes exceeds the budget ratio pages on events that cost 0.02% of a monthly
budget, up to 144 times a day while the SLO is still met. A long window (36 h)
gains precision but keeps firing for a day and a half after recovery. A
duration clause (`for: 1h`) pages a total outage after the same hour as a 0.2%
blip, and an error ratio oscillating around the threshold resets the timer and
never fires; the SRE Workbook shows 5-minute 100% spikes every 10 minutes
spending 35% of the budget without an alert. A single burn-rate rule (36x over
1 h) misses a 35x burn that empties the budget in under a day.

Google's recommended starting point for a 99.9% SLO over 30 days is
multiwindow, multi-burn-rate: page when burn rate exceeds 14.4 over both 1 h
and 5 min (2% of budget), or 6 over both 6 h and 30 min (5%); ticket when it
exceeds 3 over both 24 h and 2 h, or 1 over both 3 days and 6 h (10%). The long
window gives significance, the short window (about 1/12 of the long) proves
the burn is still happening, so the alert resets minutes after recovery
instead of hours. The same parameters should apply to every service, grouped
into a few request classes with shared targets (critical, high-fast,
high-slow, low, no SLO) rather than tuned per endpoint.

Low traffic breaks ratios. At 10 requests per hour one failure is a 10% error
ratio, a 1,000x burn for a 99.9% SLO and 13.9% of the monthly budget. Fixes are
synthetic traffic from probers, aggregating related low-volume services that
share a failure domain, client-side retries or store-and-forward so one failure
hurts less, a lower SLO or longer window, or a minimum event count on the page
rule; each trades away some recall and must be stated. Extreme targets break
the arithmetic too: at a 90% SLO the maximum possible burn rate is 10, so a
14.4x rule can never fire; at 99.999% a full outage empties a month's budget in
26 seconds, faster than collection and notification, so only design (staged
rollouts, redundancy) can defend it.

Missing data is silent. A ratio with no denominator is empty, not zero, so a
crashed service, a renamed metric, a broken scrape or traffic routed elsewhere
produces no burn and no page. Error counters that only appear after the first
error behave the same way. Pair burn-rate rules with an absent-metric or
traffic-drop rule, or a black-box prober whose failures count in the SLI.

The worked math, a burn-rate table for other SLO targets, detection-time
formulas, the low-traffic cut-off and a rule-shape checklist are in
[burn-rate math](burn-rate-math.md). Read it when choosing
parameters for a target other than 99.9%, checking a generated rule's
comments, or sizing a minimum-traffic guard.

## Method

1. List the critical user journeys and request classes, and for each the
   users, what failure looks like to them and where it can be measured. Pick
   five or fewer SLI types (availability, latency, freshness, correctness,
   durability) for the journeys that matter most.
2. Write each SLI as a specification (what counts as good, out of what) and an
   implementation (which metric, measured where, what it misses). Fix the
   counting rules for client errors, rejections, fallbacks, timeouts and
   retries. For latency, put the threshold on an exact histogram bucket
   boundary or count slow requests directly.
3. Set the SLO target and window with the owner who can trade reliability for
   velocity. Start from measured performance rounded down if nothing better
   exists, and record that it was observational. Prefer a rolling window of
   whole weeks. Agree an error budget policy for what happens when it runs
   out; an SLO without one is a report, not a decision tool.
4. Build the ratios from counters: sum the good and total rates across
   instances first, then divide. Never average per-instance ratios or average
   short-window ratios into long ones when traffic varies; use recording rules
   for the windows the alerts need.
5. Derive the rules from budget fractions: page at 2% in 1 h and 5% in 6 h,
   ticket at 10% in 3 days (with the 24 h / 2 h pair for faster tickets), each
   paired with a short window of about 1/12. Recompute burn rates for the
   actual window length and check the target leaves room for them. Keep any
   duration clause to a minute or two of debounce, or drop it.
6. Add guards: a minimum event count or synthetic traffic for low-volume
   classes, an absent-data or traffic-drop rule per SLI, and inhibition so a
   fast burn does not also raise the slow-burn page and the ticket.
7. Attach to every page the SLI, current burn rate, budget left, a dashboard
   link and a runbook with the first mitigation (roll back, drain, shed). Check
   each page against the urgent, actionable, user-visible, novel and
   needs-judgment test.
8. Audit the existing alerts. Delete or demote to dashboards the cause alerts
   the new rules cover, keep definite imminent-cause alerts, and route
   anything not urgent to tickets for the next working day.
9. Verify before trusting: unit-test rules with synthetic series (for example
   with the monitoring system's rule test tool), replay the last months of
   SLI data and compare fired alerts against known incidents and support-ticket
   spikes, inject errors in staging, and confirm the alert reaches a human.
   Review page counts per shift regularly and tune by changing the SLO or SLI,
   not by special-casing one service.

## Boundaries and failure modes

Common failures are paging on raw error-rate or percentile thresholds,
paging on causes like CPU or one dead instance, a single window that is either
noisy or slow to reset, long duration clauses that hide flapping outages,
latency alerts on percentiles instead of good/total ratios, averaging
per-instance or per-window ratios, SLIs measured at the server that miss
requests never reaching it, counting retries instead of operations, ratios
that go empty when the service dies, low-traffic classes paging on single
errors, burn rates the SLO target makes impossible, page and ticket rules
firing together for one event, pages without a runbook, per-service tuned
thresholds nobody can maintain, and copied rule templates whose comments
misstate the arithmetic (14.4x over 1 h spends 2% of a 30-day budget and
empties it in about 50 hours, not 5% or 2 hours). Treat generated alert rules
as drafts until the math and a backtest agree.

Canarying a change and judging it against a baseline belongs to the
progressive-rollout skill, which also consumes the error budget this skill
defines. Finding why latency rose once an alert fires belongs to the
performance-profiling skill. Retry, timeout and load-shedding behaviour that
changes how failures appear in the SLI belongs to the backoff and rate-limit
skills. Contractual SLAs and customer credits are out of scope.

Completion means every critical journey has a good/total SLI with a written
implementation and its blind spots; the SLO, window and error budget policy
have an owner; page and ticket rules use multiwindow burn rates whose budget
fractions were checked against the target; low-traffic, missing-data and
duplicate-alert cases are handled; every page has a runbook; replaced alerts
are removed or demoted; and a backtest or injected failure showed the rules
fire for real incidents and stay quiet otherwise.
