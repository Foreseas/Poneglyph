# Rollout math, pseudocode and checklists

Numbers below are worked examples to check a plan, not recommended
thresholds. Replace them with the service's own SLO, traffic and history.

## Blast radius and error budget

Impact of a bad release is roughly:

```text
bad requests = traffic share exposed x failure rate of the change x minutes until reverted
```

Example: SLO 99.9% of requests over 30 days. The budget is 0.1% of requests,
equivalent to 43,200 min x 0.001 = 43.2 minutes of total outage.

- Release fully broken (100% failure), shipped everywhere, 30 minutes to
  detect and revert: 30 full-outage minutes, about 69% of the monthly budget.
- Same release as a 5% canary, same 30 minutes: 0.05 x 30 = 1.5 minutes,
  about 3.5% of the budget.
- Same release as a 5% canary that fails 20% of its requests: overall error
  rate 1%, which a whole-service dashboard may not distinguish from normal
  noise. Split every metric by version or cohort.

Detection and revert time usually dominates. Halving time to revert helps as
much as halving the canary size, and an automated gate with a hard trigger
shortens both.

## How much traffic a stage needs

Seeing a rare failure at all (rule of three): if a defect hits a fraction `p`
of requests, the chance of seeing zero failures in `n` requests is `(1-p)^n`.
For a 95% chance of at least one failure, `n >= ln(0.05) / ln(1-p)`, about
`3 / p`.

- `p = 1%`: 299 requests.
- `p = 0.1%`: 2,995 requests.

Seeing one failure is the lower bound. Telling an increase apart from a
non-zero baseline needs far more. Example: baseline error ratio 0.5%, canary
1.0%, two-sided alpha 0.05 and 80% power with a two-proportion z-test needs
about 4,700 requests in each of canary and baseline. If a stage cannot reach
its required volume within its window, extend the window or enlarge the
stage; do not promote on "nothing bad seen yet". Defects that only fire for a
rare input class (one locale, one client version, one tenant size) need that
class present in the cohort, not just raw volume.

## Metric windows

A canary starts at 12:00 and runs 30 minutes. An unrelated burst of errors
happened at 11:40. A metric computed as errors-per-hour, read at 12:30,
includes the 11:40 burst for the canary population if those hosts or users
existed before, and the canary is judged bad for something it did not do.
Aggregation windows must be equal to or shorter than the stage, and the
judge should query exactly the stage interval for both canary and baseline.

## Stage plan template

```text
change:          <what and why, linked diff or config>
mechanism:       traffic split for binary / flag for behaviour / both
unit:            user | account | tenant | session | work unit (state boundary)
baseline:        fresh baseline on old version, same size as canary
rollback:        flag off | traffic back to old version; measured time: <n> s
data safety:     old version reads everything new version writes: yes/how

stage  exposure          min duration   min volume   metrics (judged)                    gate
0      binary, flag off  30 min         5,000 req    crashes, 5xx ratio, p99, memory     auto
1      internal users    1 business hr  n/a          5xx ratio, key journey success      auto + owner
2      1% random         60 min, peak   5,000 req    + p50/p99 latency, journey success  auto
3      10% random        1 day incl.    50,000 req   + resource per request, business   auto + owner
                         peak                         guardrail
4      50%, then 100%    1 day          n/a          absolute SLO checks                 auto

hard rollback triggers:  canary 5xx ratio > baseline + 0.5 pp for 10 min; any crash loop;
                         journey success < baseline - 1 pp; NODATA on a required metric
hold conditions:         volume below minimum; contradictory metrics; baseline unhealthy
decision owner:          <name/role>, reachable during every stage
flag owner / removal:    <name>, remove by <date>
```

## Deterministic sticky bucketing

```text
bucket(flag_salt, unit_id):
    h = hash32(flag_salt + ":" + unit_id)        # MurmurHash3 or another stable, well-mixed hash
    return h mod 10000                           # 0..9999 gives 0.01% resolution

enabled(flag, unit_id):
    if unit_id is missing: return flag.default   # never random per request
    if unit_id in flag.forced_on:  return true   # internal users, test accounts
    if unit_id in flag.forced_off: return false
    return bucket(flag.salt, unit_id) < flag.percent * 100
```

Properties to test:

- Same unit and salt always give the same answer, across processes,
  languages and SDK versions (pin the hash and the string encoding).
- Raising `percent` never removes a unit that was enabled; lowering and
  raising again restores the same units.
- Two flags with different salts are independent; reusing a salt makes them
  enable the same users, which is only right when deliberate.
- The observed enabled share converges on `percent` for a large sample.
- Use a modulo over a well-mixed hash; `user_id mod 100` on sequential ids
  puts all new users or all one-region users in the same buckets.

## Judge pseudocode

```text
judge(stage):
    for metric in stage.metrics:
        c = query(metric, cohort=canary,   interval=stage.interval)
        b = query(metric, cohort=baseline, interval=stage.interval)
        if empty(c) or empty(b): result[metric] = NODATA; continue
        c, b = clean(metric, c, b)        # errors: missing -> 0; latency: drop missing
        lo, hi = confidence_interval_of_difference(c, b)   # Kayenta: Mann-Whitney U
        if lo > metric.tolerance_high: result[metric] = HIGH
        elif hi < -metric.tolerance_low: result[metric] = LOW
        else: result[metric] = PASS

    if any(result[m] == NODATA for m in required): return HOLD
    if any(hard_trigger(m, result[m]) for m in metrics): return ROLLBACK
    score = count(PASS) / count(metrics with data)
    if score >= stage.promote_score and volume_ok and window_complete: return PROMOTE
    if score <  stage.abort_score: return ROLLBACK
    return HOLD
```

Direction matters per metric: higher latency or errors is bad, lower
throughput may be bad, lower memory is usually fine. Classify "Low" as a
failure only for metrics where lower is worse. Also check absolute SLO
compliance of baseline and canary; if the baseline itself is unhealthy, the
comparison is void and the result is HOLD.

## Flag test matrix

With the convention off = existing behaviour, on = new behaviour:

| Configuration | Why |
| --- | --- |
| Current production flags, plus flags in this release on | What will be live after release |
| Current production flags, flags in this release off | The fallback and the kill-switch state |
| All flags on | Catches surprises for future releases |
| Each kill switch flipped while traffic flows | Proves it works without a deploy and degrades gracefully |

Do not attempt every combination. Add specific pairs only where two flags
touch the same code path or data.

## Flag hygiene checklist

- Name and description say what on means; never reuse an old name or bit.
- Category recorded (release, experiment, ops, permission), owner, created
  date, and expiry or "permanent kill switch" with a reason.
- Toggle point calls a named decision function, not a raw flag lookup with a
  magic string scattered through the code.
- Live flag state is visible through an endpoint or console, including which
  version each instance runs.
- A failing test or startup check fires when a release flag passes its
  expiry; a cap on the number of live flags forces cleanup.
- Removing a flag removes the dead branch, its tests and its configuration.

## Knight Capital, 1 August 2012 (SEC order 34-70694)

| Step | What happened | Control that would have stopped it |
| --- | --- | --- |
| 2003-2005 | Retired "Power Peg" code left callable; a 2005 change moved its cumulative fill tracking so it no longer stopped | Delete dead code paths |
| Late July 2012 | New Retail Liquidity Program code repurposed the flag that had activated Power Peg | Never reuse a flag |
| 27 July onward | Manual staged deploy; one of eight servers never got the new code; no second reviewer, no written procedure | Automated deploy with fleet-wide version verification |
| Before open, 1 August | 97 automated emails referenced the error but were not designed as alerts | Page on deploy or version inconsistency |
| Market open | Orders with the repurposed flag hit the eighth server and ran Power Peg without fill tracking | Gate flag-on on verified fleet version |
| Response | New code was uninstalled from the seven correct servers, so the flag activated Power Peg there too | Understand what rollback does to flag meaning; have a kill switch that stops the action itself |
| Result | About 4 million executions in 154 stocks (more than 397 million shares) within about 45 minutes while filling 212 customer orders; loss over $460 million | Pre-set risk limits wired to automatically stop order entry |
