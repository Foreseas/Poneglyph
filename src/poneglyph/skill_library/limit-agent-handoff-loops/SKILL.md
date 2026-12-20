---
name: limit-agent-handoff-loops
description: "use this when several AI agents or bots can wake, message or assign work to each other: setting hard budgets per task, direct handoffs with a check by the requester, stop conditions, deduplication and human escalation, so chains do not loop or flood people. Not for prompt-injection defence."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "ai-agents, multi-agent, orchestration, loops, budgets, handoff"
  example-task: "Two agents keep re-assigning a task to each other; design rules that stop this."
---
# Limit agent handoff loops

## When to use / not
- Use when designing or debugging multi-agent workflows.
- Not for untrusted input handling (see contain-prompt-injection-in-agents).

## Rules
1. **Shared budget per task**: enforce a single shared wake-up/hop budget per task ID across all parallel branches (debiting it centrally rather than copying the full remaining budget to each branch) plus a maximum chain depth (2–3).
2. **Message only with content**: no "ok/thanks/ping" replies; an acknowledgement is not a handoff.
3. **Direct handoff for sequential steps**: agent A passes to B with the inputs; the original requester checks the final result, not every hop.
4. **Atomic ownership**: claim task ownership atomically (lock/lease/compare-and-swap on the task ID) so two agents cannot start the same task simultaneously; reassigning requires releasing the lock and stating why.
5. **Deduplicate**: skip or coalesce duplicate triggers for an already-claimed task ID.
6. **Stop conditions**: budget used up, no progress after N steps, same state seen twice → stop and report to a human.
7. **Priority flags only when the receiver must act**; otherwise normal priority.
8. **Log the chain** (who woke whom, when, why) for later review.
9. **Humans approve irreversible actions** regardless of which agent proposed them.

## Pitfalls
- Agents that treat every incoming message as a new task.
- "Ask another agent" as default when stuck, creating fan-out.
- Status messages to people for every hop.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
