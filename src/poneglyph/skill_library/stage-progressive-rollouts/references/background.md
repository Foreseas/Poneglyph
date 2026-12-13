# Stage progressive rollouts: background

Longer explanation kept from the previous version of this skill (1.0.1). The SKILL.md rules take precedence where they differ.

Use when a change is risky enough that shipping it to everyone at once could
cause an outage, wrong data or lost revenue: a rewritten critical path, a new
dependency or cache, a config or flag change with wide reach, a performance
change with unclear load behaviour, or any release where tests cannot cover
real traffic. Inputs are what changes (binary, config, feature, data), which
users or work units it touches, how the service is deployed and routed, the
SLIs and SLO, existing flag tooling, and whether the change writes data or
state the old version must still read. Produce a rollout plan: the release
mechanism (flag, traffic split, or both), cohort unit and assignment, stages
with size, duration and metric set, the baseline to compare against, the
promote/hold/rollback contract with thresholds, the tested rollback path,
and the flag's owner, category and removal date.

**Cross-skill ownership.** Feature-flag *taxonomy*, toggle point vs toggle router decoupling, kill-switch inverted defaults and local evaluation / availability-over-consistency, sticky hash *machinery*, and flag lifecycle/debt are `design-feature-flags`. This skill owns canary/stage sizing, concurrent baseline comparison, promote/hold/rollback contracts, and blast-radius arithmetic that *uses* flags or traffic splits as the release mechanism.

## Knowledge

Deploying code and releasing behaviour are separate events. Google's SRE
postmortem analysis found that a majority of incidents are triggered by
binary or configuration pushes. A feature flag lets one binary carry several
changes that are enabled one at a time and disabled individually without a
new deploy; a traffic split exposes a new binary to part of the fleet. Most
risky releases need both: the binary canaried with the flag off (proving the
deploy itself is harmless), then the flag ramped.

A canary is a partial, time-limited exposure plus an evaluation against a
control. Its cost is roughly fraction exposed x failure rate x time to detect
and revert; a 5% canary of a release that fails 20% of requests produces a
1% overall error rate. The same arithmetic hides the canary in whole-service
dashboards, so every metric must be split by version or cohort. A canary
that cannot detect a defect at its size and duration is ceremony; the rule
of three gives the volume needed to see a rare failure at all (see the
reference).

The comparison decides whether the verdict means anything. Before/after
evaluation (replace everything, compare to last hour or last week) confounds
the change with time of day, weekday versus weekend and unrelated incidents;
a blue/green cutover is a before/after canary unless traffic is split
gradually between both colours. Prefer a concurrent control. Netflix runs
three clusters on the same traffic: production, a fresh baseline on the old
version, and the canary, about three instances each, because comparing a new
canary against long-lived production picks up effects of process age (warm
caches, memory growth, JIT state) rather than of the change. Canary and
control share backends, caches and clients, so a bad canary can degrade the
control and an unrelated problem can fail a good canary; keep absolute SLO
checks next to the relative comparison and treat a failed canary as "stop
and look", not proof the change is guilty.

Metrics must indicate user-visible problems and be attributable to the
change. Start from SLIs (success ratio, latency), stack-rank, and keep about
a dozen at most; too strict thresholds produce false alarms until operators
ignore or disable the canary. Exclude noise the change cannot cause, such as
404s from a broken shared link, and cover those paths with black-box probes
instead. Prefer per-process or per-request resource metrics over host-wide
ones that other tenants move. Metric aggregation windows must be no longer
than the canary: an errors-per-hour series judged over a 30-minute canary
includes errors from before it started. Pipelines need a canary at least as
long as one work unit, and each work unit processed entirely by canary or
entirely by control workers.

Stages trade confidence against exposure. The first stage is small and
judged on unambiguous signals (crashes, error ratio); later, larger stages
make noisier signals (tail latency, memory, queue depth) readable. Run one
canary at a time; overlapping canaries contaminate each other's signal and
make the system state hard to reason about during an incident. Include peak
load in at least one stage, because contention and capacity defects only
appear under it, and size duration to deploy cadence: a team shipping twenty
times a day cannot run week-long canaries.

Automated judgment beats staring at graphs. Kayenta's judge first validates
data (a metric with no baseline or canary data is marked NODATA instead of
passing), cleans it (missing error counts become zero, missing latency
samples are dropped), classifies each metric as Pass, High or Low using
Mann-Whitney U confidence intervals, and scores the canary as the share of
metrics that passed, which the pipeline compares with promote and abort
thresholds. Missing data, a metric query that silently returns nothing, or a
cohort that received no traffic must never count as healthy.

Cohort assignment must be deterministic and sticky. Hash a stable unit id
together with a per-flag salt into a bucket (Unleash hashes the context field
with the strategy's group id, by default the flag name, into 0..100 with
MurmurHash) and enable the flag when the bucket is under the rollout
percentage. Raising the percentage keeps everyone already in and adds new
users; returning to an earlier percentage brings back the same users; a
shared salt deliberately correlates flags, and changing the salt reshuffles
everyone. Without a stable id the decision becomes random per request and
users flicker between versions. Choose the unit at the boundary of state:
a multi-step flow, a session with server state, or a tenant whose data both
versions write must stay on one side, or a response from the canary can
alter the next request that lands on the control.

Flags differ by how long they live and how dynamic the decision is, and
each kind needs different handling (Hodgson). Release toggles hide unfinished
code for days or weeks and can be static. Experiment toggles route per user
and must keep their configuration fixed for the experiment's duration, or the
result is invalid. Ops toggles and kill switches must flip in seconds without
a deploy and a few stay forever. Permission toggles live for years and route
per request. Keep the toggle point (where code branches) separate from the
decision logic, inject the decision rather than calling a global flag
client deep in the core, use a strategy object for long-lived toggles, and
keep the convention that off means the existing behaviour. Test the
production configuration with the toggles about to ship on, the fallback
with them off, and all toggles on; do not try every combination. Expose the
live flag state, give every flag a description, owner and expiry, and treat
flags as inventory with a carrying cost: time-bomb tests or a flag count cap
force removal.

Rollback has to be a known, rehearsed state, not a hope. Knight Capital's
2012 loss (per the SEC order) combined every flag failure at once: new code
repurposed a flag that once activated a retired "Power Peg" function still
present and callable, a technician did not copy the new code to one of eight
servers and no second person reviewed the deploy, 97 automated emails before
market open flagged the error but were not designed as alerts, and the team
then uninstalled the new code from the seven correct servers, which made the
flag activate the dead code there too. More than 4 million orders went out in
45 minutes while trying to fill 212 customer orders, for a loss of more than
$460 million. Never reuse a flag name or bit, delete dead code paths, verify
version consistency across the whole fleet before turning a flag on, and know
what each rollback step does to flag semantics.

Rolling back code does not roll back data. If the new version writes rows,
messages, cache entries or files that the old version cannot read, rollback
breaks the old version; keep writes readable by both versions for the whole
rollout, which is the expand/contract discipline of the live-schema skill.

Worked blast-radius and error-budget numbers, detection volume, bucketing and
judge pseudocode, a stage plan template, the metric-window trap and a flag
test matrix are in [rollout math](rollout-math.md). Read it when
sizing stages, implementing assignment or an automated gate, or reviewing a
rollout plan.

## Method

1. Classify the change: binary, configuration, feature behaviour, data or
   schema, dependency. Decide the release mechanism: traffic split for the
   binary, a flag for behaviour, both for risky features. Check whether it
   writes state the old version must read and fix that first.
2. Write the contract before any traffic moves: cohort unit and assignment,
   stages (size, minimum duration, required traffic volume, metric set),
   baseline, hard rollback triggers, hold conditions, who decides, and how
   long rollback takes. Hard triggers roll back automatically or at once.
3. Instrument the split: every metric tagged by version or cohort, windows no
   longer than the stage, absolute SLO checks, black-box probes for paths with
   noisy organic errors, and a check that each cohort actually receives
   traffic.
4. Prepare rollback and kill switch: flip the flag off or shift traffic back
   in a staging rehearsal, confirm the old version still reads data the new
   one wrote, and confirm the whole fleet runs the expected version before the
   flag turns on anywhere.
5. Stage 0: deploy the binary with the flag off to a canary slice with a fresh
   baseline; judge on crashes, errors, latency and resource use. This isolates
   deploy risk from feature risk.
6. Ramp the flag through stages (internal users, then small random cohort,
   then larger cohorts including a peak period), one rollout at a time, with
   deterministic per-flag bucketing so ramping only adds users.
7. At each stage end, judge: PROMOTE only after the full window with every
   required metric present and passing; HOLD when data is missing, noisy or
   contradictory, or when volume is below what the stage needed; ROLLBACK when
   a hard trigger fires or user impact is plausible. Contain first, diagnose
   after.
8. After 100%, keep the kill switch for a stated period, then remove the
   flag, the dead branch and its tests, and record what the canary caught or
   missed to tune metrics and thresholds for the next rollout.

## Boundaries and failure modes

Common failures are judging a canary on whole-service dashboards, comparing
before and after instead of against a concurrent baseline, comparing a fresh
canary with long-lived production, metric windows longer than the stage,
treating NODATA as a pass, canaries too small or too short to see the defect,
off-peak-only stages, overlapping canaries, thresholds so strict the canary
gets ignored, random per-request assignment that makes users flicker or
splits a stateful flow across versions, percentage rollouts without a
per-flag salt, changing experiment configuration mid-run, flags reused for
new meaning, dead code left callable behind old flags, partial fleet
deploys, alerts nobody is paged for, untested rollback, new writes the old
version cannot read, and flags that never get removed.

Feature-flag categories, kill-switch conventions, local eval defaults, and router decoupling belong to the `design-feature-flags` skill.

Making the schema or data format compatible with both versions belongs to the
live-schema migration skill. Shadow-launching new rate limits belongs to the
rate-limit skill. Finding why the canary is slower belongs to the
performance-profiling skill, and isolating which commit in a bad release
caused a regression belongs to the bisection skill. Statistical design of
product A/B experiments (power, multiple comparisons, novelty effects) is out
of scope; this skill guards safety, not uplift.

Completion means the change has a written contract with stages, metrics,
baseline, thresholds and decision owner; metrics are split by cohort with
windows that fit the stages; assignment is deterministic and sticky at a
state-safe unit; rollback and kill switch were rehearsed and are data-safe;
the whole fleet was verified on the expected version before release; every
stage ended in an explicit PROMOTE, HOLD or ROLLBACK; and the flag has an
owner and a removal date or has already been removed.
