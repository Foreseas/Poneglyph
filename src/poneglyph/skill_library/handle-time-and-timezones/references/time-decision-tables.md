# Time decision tables

Use these tables while classifying temporal values, choosing storage and
wire formats, writing conversions and building the test matrix. Library
behaviour quoted here is taken from the cited documentation; check the
version you run when a row matters, and pin it with a test.

## 1. What to store

| Use case | Kind | Source of truth | Derived / cache | Notes |
| --- | --- | --- | --- | --- |
| Log line, audit record, `created_at`, payment captured | instant | UTC instant (epoch, `timestamptz`, RFC 3339 with `Z`) | none | Add a zone or offset column only if where it happened matters for display. |
| Future meeting, appointment, flight, conference start | zoned civil time | local date-time + IANA zone ID (or the address, if the zone may be re-derived) | UTC instant + tzdb version used | Recompute the cache on every tzdata update; re-run gap and fold resolution. |
| Recurring meeting, opening hours, "every Monday 09:00" | rule | RFC 5545 RRULE or equivalent + local start + one coordinating zone + exceptions | expanded occurrences for a bounded window | Rule changes move only some occurrences; never store an infinite expansion. |
| Birthday, invoice date, holiday, due date "by 2026-08-01" | calendar date | date-only type / `YYYY-MM-DD` | instant boundaries computed per viewer or per business zone | Storing midnight UTC shifts the date for everyone west of Greenwich. |
| Store opens 08:00, daily alarm at 07:00 | time of day | local time + zone of the place (or floating, if it follows the user) | next occurrence as instant | Decide whether it follows the place or the person. |
| "Expires in 24 h", token lifetime, rate-limit window | instant + exact duration | start instant + seconds | end instant | Exact arithmetic; not affected by DST. |
| "Trial ends in 30 days", "renews monthly" | instant + calendar period | start in a named zone + period + month-end rule | end instant | Calendar arithmetic in the zone that defines the business day. |
| Latency, timeout, retry budget, benchmark | elapsed time | monotonic readings within one process | duration | Never wall-clock subtraction; never serialize monotonic readings. |
| Cross-process deadline or lease | instant | wall-clock instant from the issuer + allowed skew | local monotonic countdown from receipt | See the distributed-locks skill for safety. |
| Recent past event entered as local time by a person | zoned civil time | local date-time + zone | UTC instant | Rules in the client may have been stale when it was entered. |

Never store: a numeric offset in place of a zone, a zone abbreviation, a
zone-less date-time for an instant, or an offset copied into an offset zone
(`+01:00[+01:00]`). Postgres `timestamp with time zone` stores UTC and drops
the input zone; `timestamp without time zone` silently ignores an offset in
the literal.

## 2. Gap and fold resolution

Gap: local time skipped at a forward transition. Fold: local time repeated
at a backward transition.

| Library / API | Fold default | Gap default | Explicit control |
| --- | --- | --- | --- |
| TC39 Temporal `ZonedDateTime.from`, `toZonedDateTime` | `compatible`: earlier instant | `compatible`: later (moves forward by gap) | `disambiguation`: `earlier`, `later`, `compatible`, `reject` |
| Java `ZonedDateTime.of` / `ofLocal` | earlier offset (typically summer) | shifted later by the gap length | `withEarlierOffsetAtOverlap`, `withLaterOffsetAtOverlap`, `ofStrict` (throws on invalid offset), `ofLocal` preferred offset |
| Java `plusDays`, `withHour` and other local-line updates | keeps previous offset if still valid | shifted later by the gap length | same as above |
| Python `zoneinfo` + PEP 495 | `fold=0` earlier instant, `fold=1` later | `fold=0` uses the pre-transition offset, giving the later instant; `fold=1` the earlier | set `fold`; no validation, a gap time is accepted as-is until converted |
| Go `time.Date` | unspecified which side | unspecified which side | converting back detects gaps but not which fold occurrence was meant: enumerate the valid offsets and choose or reject explicitly |
| Noda Time `InZoneLeniently` | lenient resolver | lenient resolver | choose or write a resolver; Skeet advises testing it explicitly |

Policy by use case:

| Situation | Policy |
| --- | --- |
| Person entering a one-off appointment | Reject gap and ask; on fold ask which occurrence, or show both offsets. |
| Recomputing stored future events after a tzdata update | Re-resolve; if a time became a gap or fold, flag for review rather than silently shift. |
| Daily job at a local time that can fall in a gap | Run once at the first valid instant after the gap (state it). |
| Daily job at a local time that can fall in a fold | Run once, at the earlier occurrence (state it); make the job idempotent anyway. |
| Converting historical local logs | Use recorded offsets if present; otherwise mark folded entries ambiguous. |

Python note: naive and same-zone comparisons ignore `fold`, so the two
02:30 occurrences compare equal; convert both to UTC before comparing or
deduplicating.

## 3. Arithmetic semantics

| Intent | Timeline | Example result in Europe/Berlin |
| --- | --- | --- |
| "Same wall time tomorrow" | local (calendar days) | 2026-10-24 12:00+02:00 plus 1 day = 2026-10-25 12:00+01:00, 25 h elapsed |
| "24 hours from now" | instant (exact) | 2026-10-24 12:00+02:00 plus 24 h = 2026-10-25 11:00+01:00 |
| "One month later" from 31st | local, with month-end rule | Go `AddDate` normalises Oct 31 + 1 month to Dec 1; Java clamps to the last valid day |
| Elapsed time between two zoned values | instant | Convert to UTC or instants first; Python same-zone subtraction returns wall-clock difference (1 day for the 25 h case above) |
| Python aware datetime plus `timedelta(days=1)` or `timedelta(hours=24)` (same `zoneinfo` tzinfo) | local (wall clock) | 2026-10-24 12:00 Berlin becomes 2026-10-25 12:00, 25 h elapsed: correct for "same wall time", wrong for elapsed time; resolve gaps and folds afterwards |
| Python elapsed 24 h | instant | `(dt.astimezone(timezone.utc) + timedelta(hours=24)).astimezone(zone)` gives 11:00 on 2026-10-25 |
| Days between two dates | local | Count calendar dates, not seconds / 86400 |
| Start of a user's day | local, resolved through zone | Use a start-of-day function; midnight may not exist |

Java: date units (days, weeks, months, years) operate on the local
time-line, time units on the instant time-line; `until(..., DAYS)` counts
local days, `until(..., HOURS)` counts 23, 24 or 25. Go: no `Day` duration
constant; `Add` is exact, `AddDate` is calendar. Postgres: `interval` keeps
months, days and microseconds separately. Clamping makes month arithmetic
non-reversible: Jan 31 plus one month minus one month is not Jan 31.

## 4. Offset versus zone conflicts in stored strings

A stored `2019-12-23T12:00-02:00[America/Sao_Paulo]` became inconsistent
when Brazil abolished DST. Choose per field (names from Temporal's `offset`
option):

| Choice | Meaning | Fits |
| --- | --- | --- |
| `ignore` | zone wins, keep local wall time | calendar entries, reminders at a local time |
| `use` | offset wins, keep the exact instant | "run exactly 3 h after X", already-elapsed events |
| `prefer` | use offset if still valid, else zone | edits of existing values |
| `reject` | surface the conflict | anything a human promised, when unsure |

RFC 9557: a time zone suffix marked critical (`[!Europe/Paris]`) obliges the
receiver to act on an inconsistency; an elective one may be ignored. `Z`
with a zone suffix is never inconsistent, because `Z` asserts no local
offset.

## 5. Which clock

| Need | Clock | Pitfall |
| --- | --- | --- |
| Timestamp for an event | wall clock (`CLOCK_REALTIME`, `Instant.now`, `time.Now` wall reading) | can jump backwards or forwards; not unique; not comparable across hosts without skew bounds |
| Elapsed time, timeout, rate limiter, benchmark | monotonic (`CLOCK_MONOTONIC`, Go monotonic reading, `time.monotonic`, `performance.now`) | stops during suspend on Linux and some other systems; meaningless outside the process |
| Elapsed time including suspend | `CLOCK_BOOTTIME` | Linux-specific |
| Hardware frequency without NTP slew | `CLOCK_MONOTONIC_RAW` | not slewed, drifts from real seconds |
| Timer that must fire at a calendar time | absolute timer on the wall clock | moves when the clock is set; re-check after wake-up |

Go: `==` compares location and monotonic reading; use `Equal`, and strip the
monotonic reading with `Round(0)` and normalise the location before using a
`Time` as a map or database key.

## 6. Schedulers at transitions

| Scheduler behaviour (Vixie cron on Debian) | Effect |
| --- | --- |
| Clock moves forward by less than 3 h | jobs scheduled in the skipped interval run soon after the change |
| Clock moves back by less than 3 h | jobs in the repeated interval are not re-run |
| Wildcard hour or minute fields, `@hourly` | follow the new time immediately |
| Change of 3 h or more | treated as a correction; new time used immediately |
| Zones | one daemon handles tasks in a single time zone |

Other schedulers make other choices (skip, run twice, run in UTC). Read the
documentation of the one you use, write the transition behaviour next to
the job, keep interval jobs on UTC or elapsed time, and make every job
idempotent.

## 7. Test cases to always include

Run the suite with the process zone set to something other than UTC, and
with a fixed, injected clock.

| Case | Concrete value |
| --- | --- |
| Spring gap, northern zone | Europe/Berlin 2026-03-29 02:30 does not exist (02:00 to 03:00 skipped) |
| Autumn fold, northern zone | Europe/Berlin 2026-10-25 02:30 occurs at +02:00 and +01:00 |
| US transitions | America/New_York 2024-03-10 02:00-02:59 missing; 2024-11-03 01:00-01:59 twice |
| Southern hemisphere DST | Australia/Sydney or America/Santiago: DST in January, standard time in July |
| 30-minute DST shift | Australia/Lord_Howe: +10:30 standard, +11:00 summer |
| Non-whole-hour offsets | Asia/Kolkata +05:30, Asia/Kathmandu +05:45, Pacific/Chatham +12:45 / +13:45 |
| Skipped calendar day | Pacific/Apia: 2011-12-30 did not exist (23:30 on Dec 29 plus 1 h is 00:30 on Dec 31) |
| Missing midnight | America/Sao_Paulo 2018-11-04 00:00 resolves to 01:00 |
| Calendar arithmetic across DST | +1 day vs +24 h on 2026-10-24 12:00 Europe/Berlin |
| Month ends and leap day | Jan 31 + 1 month; Feb 29 + 1 year; Mar 31 - 1 month |
| ISO week year | Dec 29-31 can be week 1 of the next year; Jan 1-3 can be week 52/53 of the previous |
| One instant, different dates | 2026-03-29 11:00 UTC is 30 March in Pacific/Kiritimati (+14) and 28 March in Etc/GMT+12 (-12); viewers see different dates and the model must allow it |
| All-day event across the date line | a floating date shows the same date to UTC+14 and UTC-12 viewers; a midnight-UTC timestamp does not |
| Python wall-clock add into a gap | Berlin 2026-03-28 02:30 + 1 day gives 02:30 on 03-29, which does not exist; the policy normalizes it |
| Date-only parsing | JavaScript `new Date("2026-05-04")` in America/New_York is May 3, 20:00 local |
| Leap second string | `2016-12-31T23:59:60Z` accepted or rejected by policy, never crashing |
| Range limits | 32-bit `time_t` overflows after 2038-01-19 03:14:07 UTC; Go `UnixNano` undefined outside 1678-2262 |
| Wall clock jumps back | a timeout measured during a backward clock step still fires on time |
| Rule change | load two tzdata versions or override a zone's rules; stored future events keep their local time and their cached instants are recomputed |
| Zone alias | `Europe/Kiev` vs `Europe/Kyiv`, and the alias missing on the deploy image |
| Round-trip properties | instant to zoned to instant always equal; local to instant to local equal except in gaps |

## Sources

- Jon Skeet, "Storing UTC is not a silver bullet" (2019): future local
  times, rule changes, preserving source data, derived UTC with rules
  version, recurrence, zone boundary changes, recent-past caveat.
- RFC 9557 (2024), Internet Extended Date/Time Format: zone suffix, critical
  flag, offset-versus-zone inconsistency, `Z` versus `+00:00`, ban on copying
  offsets into offset zones.
- MDN, `Temporal` and `Temporal.ZonedDateTime`: type split, disambiguation
  and offset options, zone ID aliases and renames.
- PEP 495 and the Python `zoneinfo` documentation: `fold`, gap and fold
  rules, comparison and arithmetic semantics.
- Java SE `ZonedDateTime` API documentation: gap and overlap strategy,
  local versus instant time-line arithmetic.
- Go `time` package documentation: wall versus monotonic clocks, `==` versus
  `Equal`, `AddDate`, `Date` at transitions, serialization dropping
  locations, leap second parsing.
- Linux `clock_gettime(2)`: clock semantics, suspend, slewing, timers.
- Google Public NTP, "Leap Smear"; IANA tz-link page (tzdb release cadence,
  propagation, RFC 8633 caveat, CGPM 2022 decision).
- PostgreSQL date/time types documentation: `timestamptz` storage,
  `interval` fields, future-rule assumption.
- Debian `cron(8)`: behaviour on clock changes.
- Paul Ganssle, "pytz: The Fastest Footgun in the West".
- Noah Sussman, "Falsehoods programmers believe about time"; sriptcollector
  `timezone-review` SKILL.md (instant / date / wall-time classification,
  whose-midnight review, non-UTC test zones).
