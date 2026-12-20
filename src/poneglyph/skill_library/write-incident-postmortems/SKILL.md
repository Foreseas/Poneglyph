---
name: write-incident-postmortems
description: "use this when a team writes a postmortem or incident review after an outage, data problem or security event: blameless tone, impact, timeline, root causes and contributing factors, what went well, action items with owners and dates, and sharing the learning. Not for live incident response or status pages."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "operations, postmortem, incident-review, blameless, root-cause, reliability"
  example-task: "Write the postmortem for a 47-minute checkout outage caused by an expired certificate."
---
# Write incident postmortems

## When to use / not
- Use after the incident is resolved.
- Not for real-time communication (see set-up-uptime-monitoring for status pages).

## When to write one
- User-visible downtime or degradation beyond an agreed threshold, data loss, security incidents, on-call intervention, or a near miss others can learn from.

## Template
1. **Summary**: 3–4 sentences: what happened, impact, duration, cause, fix.
2. **Impact**: users and requests affected, duration, revenue or data effect, SLO budget used.
3. **Timeline** (with time zone): detection, escalation, key decisions, mitigation, resolution.
4. **Root causes and contributing factors**: technical and process; use "5 whys" or a causal diagram; usually several factors.
5. **Detection**: how it was found and how it could be found sooner.
6. **What went well / what went poorly / where we got lucky.**
7. **Action items**: specific, owner, due date, priority; prevent, detect, mitigate.
8. **Appendix**: graphs, logs, links.

## Rules
- Blameless: describe actions and the system that made them possible, not who to blame.
- Draft within a few days while memory is fresh; review in a meeting; publish widely.
- Track action items to completion like any other work.

## Pitfalls
- "Human error" as root cause stops learning; ask why the error was possible.
- Too many vague action items ("be more careful").

Background, result format, failure cases and sources: [references/background.md](references/background.md).
