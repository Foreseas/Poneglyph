---
name: ship-mobile-app-releases-safely
description: "Use this when releasing iOS and Android apps where you cannot roll back installed versions. Covers staged rollouts and halting, minimum supported version and forced updates, backend compatibility with old app versions, feature flags, crash monitoring gates, and store review timing."
metadata:
  version: "1.0.1"
  tags: "mobile-release, staged-rollout, forced-update, app-store, play-console, backward-compatibility, feature-flags"
  example-task: "A bad app release crashed on launch for 30% of Android users and we could not roll back. Design a safer release process."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Ship mobile app releases safely

## Decision table

| Situation | Do |
| --- | --- |
| Android | staged rollout (1% -> 5% -> 20% -> 100%), halt on crash-free rate drop |
| iOS | phased release over 7 days (pausable), TestFlight beta first |
| Old versions in the field | backend APIs stay compatible for N versions; minimum version endpoint triggers forced update when needed |
| Risky features | ship dark behind remote flags, enable gradually |

## Commands and code

`GET /app-config` answers:

```json
{"min_supported": {"ios": "5.2.0", "android": "5.2.0"},
 "recommended": "5.4.0",
 "flags": {"new_checkout": {"enabled": true, "percent": 10}}}
```

## Pitfalls

- There is no rollback: the fix is a new version with a higher version code, which still needs review on iOS.
- Halting a staged rollout does not remove the version from users who already got it.
- Forced updates on launch must not depend on the code that is crashing; check versions as early as possible.
- Crash monitoring (Crashlytics, Sentry) must be set up per release with symbol/mapping uploads to be readable.
