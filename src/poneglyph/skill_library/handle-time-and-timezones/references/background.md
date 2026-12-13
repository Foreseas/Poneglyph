# Background, evidence and failure modes

Use when code stores, transmits, compares, schedules or does arithmetic on
dates and times: appointment and calendar systems, reminders and countdowns,
subscription expiry and trial ends, daily quotas, streaks and reports, cron
and scheduled jobs, audit and log timestamps, timeouts and latency
measurement, and any API or database field that holds a date. Also use when
reviewing such code, when a bug is "one hour off", "a day early", "only in
March and October" or "only for users in another country", and when a
platform or tzdata upgrade changes results. Inputs are every temporal field
and computation (schema columns, API fields, log formats, scheduler entries,
calls that read the current time), what each value means to the user or
system that produced it, which zones the users and servers are in, which
copies of tzdata the fleet uses, and the libraries in play. Produce a
classification of every temporal value, the representation and storage for
each, an explicit gap and fold policy for every local-to-instant conversion,
the timeline chosen for every piece of arithmetic, the clock used for every
measurement, a tzdata update procedure, a scheduler policy for transitions,
and tests that pin transitions, odd offsets and rule changes.

## Knowledge

Time values come in kinds that look alike and are not interchangeable. An
instant is a point on the global timeline (epoch seconds, Java and Temporal
`Instant`, Postgres `timestamptz`). A zoned civil time is a wall-clock date
and time in a named place, "09:00 on 10 July in Amsterdam", whose instant is
derived from the place's current rules. Floating values have no zone at all:
a calendar date (birthday, invoice date, holiday), a time of day ("opens at
08:00") or a local date-time ("wake me at 07:00 wherever I am"). Durations
are either exact elapsed time or calendar periods such as months and days,
which have no fixed length. TC39 Temporal encodes this split as `Instant`,
`ZonedDateTime` and the `Plain*` types; RFC 9557 states the key difference:
an offset says nothing about other timestamps, so "one day later in San
Francisco" needs a time zone, not an offset. Most time bugs use one kind
where another is meant.

"Store UTC" is right for instants and wrong as a universal rule. Jon Skeet's
"Storing UTC is not a silver bullet" shows the failure: a conference at 09:00
Amsterdam is converted to UTC with today's tzdata; the rules change before
the date; the stored instant is now an hour off and the countdown reaches
zero an hour early. Rule changes are the normal case (several tzdb releases
a year, sometimes with days of notice), so for future civil times store what
the user said, local date-time plus IANA zone ID, as the source of truth, and
keep any UTC value only as a derived cache stamped with the tzdb version used
to compute it and recomputed when tzdata changes. Machine-observed events
are instants and belong in UTC. Even recent past user-entered local times
can have been converted with stale rules. The zone itself can be derived
data when the real input is an address, because boundaries split. Recurring
events are a rule plus a local start in one coordinating zone, expanded per
occurrence; a rule change moves some occurrences and not others.

An offset is not a zone. A zone is a function from instant to offset; an
offset is one value of it. RFC 9557 forbids copying a timestamp's offset into
an offset time zone to satisfy a parser, because six months later the math is
an hour off. Go's serialized `Time` keeps the offset and drops the location,
and Postgres `timestamptz` converts input to UTC and does not retain the
zone, so the zone needs its own column. Abbreviations are ambiguous (CST is
UTC-6 in North America and UTC+8 in China). RFC 9557 also redefines `Z`: it
now means "UTC known, local offset unknown", while `+00:00` asserts a local
time that is UTC+0. Zone IDs have aliases and renames (`Europe/Kiev` to
`Europe/Kyiv`); Temporal returns the caller's ID unchanged, so string
equality of IDs is not zone equality, and whether legacy aliases load at all
depends on host packaging: on a Debian 13 host with tzdata 2026c,
`Europe/Kiev`, `Asia/Calcutta` and `US/*` were absent while the canonical
IDs loaded.

Instant to local is a function; local to instant is not. At a forward
transition some local times do not exist (a gap); at a backward transition
some occur twice (a fold). Every library resolves this with a silent
default: Temporal's `compatible` takes the later instant in a gap and the
earlier in a fold, Java `ZonedDateTime.of` keeps the earlier offset in an
overlap and shifts a gap time forward by the gap length, Python's `fold=0`
uses the pre-transition offset (the earlier instant in a fold but the later
one in a gap), and Go's `time.Date` does not guarantee which side it picks.
Python ignores `fold` in naive and same-zone comparisons, so the two 02:30s
compare equal; compare in UTC. A previously valid local time can fall into a
gap after a rule change, so resolution must run again on every recompute.
Midnight itself can be missing (America/Sao_Paulo on 2018-11-04 jumped from
23:59:59 to 01:00), so start of day is a zone computation, not `00:00`.

Arithmetic happens on two timelines. Exact units (hours, minutes, seconds)
move along the instant line; calendar units (days, weeks, months, years) move
along the local line and are resolved back through the zone. Java documents
this split: `plusDays(1)` keeps the wall time, `plusHours(24)` keeps 24 real
hours, and `until` counts local days but 23, 24 or 25 hours. Go has no day
duration on purpose and its `AddDate` across a DST change in Zurich spans
23 hours; Postgres `interval` keeps months, days and microseconds separate
because a day can have 23 or 25 hours. Python needs care in both directions: arithmetic on aware datetimes
that share a `tzinfo` (including `zoneinfo` zones) is wall-clock arithmetic;
the datetime docs say the result keeps the same `tzinfo` and "no time zone
adjustments are done even if the input is an aware object", and
subtraction of same-`tzinfo` values ignores the zone. Measured on Python
3.13: 12:00 on 24 October 2026 in Europe/Berlin plus `timedelta(days=1)`
and plus `timedelta(hours=24)` both gave 12:00 on 25 October, which is 25
real hours later (the same-zone difference reports 1 day, the UTC difference
1 day 1 hour). That is the right tool for "same local wall time tomorrow"
(a weekly meeting, a daily reminder), because it preserves what people see
on the clock; it is the wrong tool for elapsed time ("expires in 24 hours"),
where you convert to UTC, add, and convert back (giving 11:00 on 25 October).
Name the intent in the code. After wall-clock addition the result can land
in a gap or fold: 02:30 on 28 March 2026 in Berlin plus one day gives
02:30 on 29 March, a time that does not exist (`utcoffset` +01:00, the
pre-transition offset, which converts to 03:30 local), so normalize by a
UTC round trip, compare, and apply the gap policy. Do not rule out
`timedelta`: use it for wall-clock moves and elapsed time through UTC, but
never assume either one does the other's job.

Month arithmetic differs by library (Go normalises
31 October plus one month to 1 December, Java clamps to the last valid day)
and is not reversible under clamping. Adding 86400 seconds is not "tomorrow",
and every daily boundary (reports, streaks, quotas, expiry) needs an answer
to "whose midnight?".

Wall clocks tell time; monotonic clocks measure it (Go's rule). Linux
`CLOCK_REALTIME` can be set, jumps when an administrator or NTP steps it, is
slewed by NTP, ignores leap seconds, and moves absolute timers but not
relative ones. `CLOCK_MONOTONIC` never jumps but is slewed and stops during
suspend; `CLOCK_BOOTTIME` counts suspend; `CLOCK_MONOTONIC_RAW` is not
slewed. A monotonic reading means nothing outside its process, which is why
Go strips it on serialization and why cross-process deadlines and leases
need instants plus skew tolerance. Go's `==` compares location and
monotonic reading, so equal instants can be unequal keys. Client and server
clocks can disagree by any amount, including decades, and timestamps are
not unique, so never use client time for expiry, authorization or ordering.

POSIX time pretends every day has 86400 seconds. Google and AWS hide leap
seconds with a 24-hour linear smear from noon to noon UTC (about 11.6 ppm,
up to about half a second away from UTC), and RFC 8633 warns that smearing
is unsuitable where accurate UTC matters and belongs in a single
well-controlled environment, so mixing smeared and stepped sources in one
fleet yields disagreeing clocks. Go cannot parse second 60; RFC 3339 allows
it. The CGPM decided in 2022 to discontinue leap seconds; its 2026 resolution
makes UTC continuous from 20 May 2027 with a maximum |UT1-UTC| of 3600 s, but stored
data and external feeds still contain past leap seconds.

tzdata is versioned data, not a constant. Releases have no fixed schedule,
typically every few months; governments sometimes change rules with little
notice; updates reach users through OS, runtime, ICU and package updates
with delays, and old devices may never update. The same string can resolve
differently on two hosts. ECMAScript keeps rules constant for a program's
lifetime and Postgres assumes the latest known rules continue forever. When a
stored zoned string's offset no longer matches its zone, a policy decides:
Temporal's `offset` option names the choices; a calendar wants the zone to
win (`ignore`), "run in exactly 3 hours" wants the offset to win (`use`), and
`reject` surfaces the conflict for a human.

Schedulers resolve gaps and folds too. Vixie cron as shipped by Debian runs
jobs scheduled in a skipped interval soon after a forward change of less
than three hours, does not re-run jobs in a repeated interval, applies
wildcard hour or minute jobs to the new time immediately, and treats larger
changes as corrections; other schedulers differ, and one daemon handles a
single zone. A job at 02:30 local in a DST zone therefore needs a stated
policy and idempotency.

Decision tables for storage, gap and fold resolution per library, arithmetic
semantics, offset-versus-zone conflicts, clock choice, scheduler behaviour
and the test catalog are in
[time decision tables](time-decision-tables.md). Read it when
choosing a column type or wire format, writing a conversion, or building the
test matrix.

### One event, several dates

An instant has no date. Each viewer's calendar date comes from the viewer's
zone, so two participants legitimately see different dates and different
times for the same event, and that is not a bug. Measured on 29 March 2026
11:00 UTC: Pacific/Kiritimati (UTC+14) shows 30 March 01:00, Berlin 29 March
13:00, Los Angeles 29 March 04:00, Pago Pago (UTC-11) 29 March 00:00 and
`Etc/GMT+12` (UTC-12, nobody lives there but the ID exists) 28 March 23:00.
The extremes UTC+14 and UTC-12 are 26 hours apart, so the same instant can
fall on calendar dates two days apart (28 and 30 March). Decide per field:
- A meeting, call or deadline with a time is an instant (or a zoned civil
  time for recurring ones): store it once, show it in each viewer's zone,
  and show the zone name or offset next to times in invitations.
- "Which date is it?" for an all-day event, birthday, holiday or invoice
  date is a floating calendar date: store a date, show the same date to
  everyone, never convert it through midnight UTC.
- A business deadline ("end of the 30th") names whose midnight: store the
  zone it is evaluated in and show the instant to others.
- Group scheduling: pick candidate slots as instants and display them per
  viewer; test with viewers at UTC+14, UTC-12 and a half-hour zone.

## Method

1. Inventory every temporal field and computation: columns, API and event
   fields, log formats, scheduler entries, calls that read the current time
   or the process zone, and arithmetic on dates. Classify each value as
   instant, zoned civil time, floating date or time, or duration, and mark
   source versus derived. A value whose kind nobody can state is a finding.
2. Pick the representation per kind from the decision table. Persist IANA
   zone IDs, never offsets or abbreviations, wherever local rules matter.
   For future civil times keep local date-time plus zone as the source and
   UTC plus tzdb version as a recomputable cache. Use date-only types for
   calendar dates.
3. Make every conversion explicit. Pass zones as arguments instead of
   relying on the process or session zone, set the service and test zone
   deliberately, and route "now" through an injected clock so tests control
   it.
4. Write a gap and fold policy for each local-to-instant path and implement
   it with the library's explicit option: reject and ask for user-entered
   schedules, earlier or later where a rule exists, shift forward only where
   that is acceptable. Never rely on the default silently.
5. Choose the timeline for each operation. "Same time tomorrow" and "monthly
   on the 31st" are calendar arithmetic in the zone with a stated month-end
   rule; "valid for 24 hours", rate windows and token lifetimes are exact
   arithmetic on instants; latency, timeouts and elapsed time use a
   monotonic clock. State whose midnight every daily boundary uses and
   compute start of day through the zone.
6. Fix wire formats: RFC 3339 with `Z` for instants, RFC 9557 with a zone
   suffix for zoned values, plain `YYYY-MM-DD` for dates. Reject zone-less
   date-times at boundaries unless the field is floating by definition, and
   choose the offset-versus-zone policy for parsing stored strings.
7. Treat tzdata as a dependency: list every copy (OS, JVM, ICU or browser,
   language packages, database), monitor versions, and after an update
   recompute derived instants for future zoned values, re-run gap and fold
   resolution and flag times that became invalid or moved.
8. Run interval jobs on UTC or elapsed time and civil-time jobs on a
   zone-aware scheduler with an explicit zone; document what happens on
   transition days and make the job idempotent.
9. Test the catalog in the reference: both transitions in a northern and a
   southern zone, half-hour and 45-minute offsets, a 30-minute DST shift, a
   skipped day, a missing midnight, leap days, month ends, ISO week years, a
   leap-second string, a backward wall-clock jump during a timed operation,
   a simulated rule change, and CI running under a non-UTC process zone.
   Add round-trip properties: instant to zoned to instant always holds;
   local to instant to local holds except in gaps.

## Boundaries and failure modes

Common failures are converting future civil times to UTC and discarding the
zone; storing offsets or abbreviations instead of zone IDs; copying an
offset into a zone to please a parser; `timestamptz` assumed to keep the
zone; calendar dates stored as midnight UTC and shown a day early west of
Greenwich (JavaScript parses `"2026-05-04"` as UTC midnight but
`"2026-05-04T00:00"` as local time); relying on the server, container or
session zone; silent gap and fold defaults; comparing ambiguous local times
without converting; adding 86400 seconds for "tomorrow"; `timedelta(hours=24)` used
where 24 elapsed hours were meant (on a same-zone Python datetime it moves the
wall clock, as `timedelta(days=1)` does, which is right only for "same local time
tomorrow"); same-zone Python subtraction used as elapsed time; assuming
start of day is 00:00; month arithmetic without a month-end rule; measuring
durations with the wall clock; using monotonic readings across processes;
trusting client clocks; mixing smeared and unsmeared time sources; parsers
that reject second 60; legacy pytz zones attached with `tzinfo=` (New York
becomes -04:56 local mean time); never updating tzdata or never recomputing
after it updates; zone IDs that load on a laptop and not in a slim
container; cron jobs in the repeated or skipped hour without a policy; and
tests that only ever run in UTC on whole-hour northern offsets.

Clock skew, leases and fencing across machines belong to the
distributed-locks skill; deadline and timeout budgets to the backoff and
timeout skill; time-dependent flaky tests to the flaky-test skill;
generators and round-trip properties to the property-based-testing skill;
changing a column from `timestamp` to `timestamptz` under traffic to the
live-schema-migration skill; changing a timestamp's format or precision in a
public API to the API-contract skill; and making a job safe to run twice to
the idempotency keys skill. Non-Gregorian calendar systems,
astronomical time scales, locale-specific display formatting and
natural-language date parsing are out of scope.

Completion means every temporal value is classified with source and derived
marked; storage and wire formats match the kind; zone IDs are stored where
rules matter and future civil times keep local time plus zone; every
local-to-instant conversion has an explicit gap and fold policy; every
arithmetic operation names its timeline and every daily boundary names its
zone; intervals use a monotonic clock; tzdata copies are inventoried with a
recompute procedure; scheduled jobs have a transition policy and are
idempotent; and the transition and offset test catalog runs in CI under a
non-UTC zone with an injected clock.
