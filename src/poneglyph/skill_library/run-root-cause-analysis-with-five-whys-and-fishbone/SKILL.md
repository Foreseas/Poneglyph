---
name: run-root-cause-analysis-with-five-whys-and-fishbone
description: "use this when diagnosing recurring operational defects, missed deadlines, billing errors, safety near-misses or workflow breakdowns without stopping at superficial blame: writing a precise problem statement, mapping multi-factor causes on a Fishbone (Ishikawa) diagram, drilling evidence-backed 5-Whys branches (avoiding 'human error' dead ends) and defining verifiable preventive actions. Not for software postmortems alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "productivity, root-cause-analysis, quality, operations, problem-solving, processes"
  example-task: "Run a Fishbone + 5-Whys root-cause analysis on why 14 % of monthly customer invoices went out with wrong billing addresses."
---
# Run root cause analysis with Five Whys and Fishbone

## When to use / not
- Use for finding systemic, fixable root causes behind recurring operational, quality or service failures.
- Not for quick one-off typos or assigning individual disciplinary blame.

## Steps
1. **Write a sharp, factual Problem Statement first**: state WHAT happened, WHERE, WHEN, HOW OFTEN and MEASURABLE IMPACT — zero assumptions about cause ('14 % of Nov invoices failed postal delivery due to outdated addresses', NOT 'Billing team was careless').
2. **Assemble people who actually do the work** (plus 1–2 adjacent handoff owners) and set a **blameless, system-focused** frame: ask 'how did our process allow this error to happen?' rather than 'who messed up?'.
3. **Map contributing factors broadly with a Fishbone (Ishikawa) diagram**: brainstorm potential causes across 6 standard buckets — **Process/Method**, **Tools/Systems**, **Data/Inputs**, **People/Training**, **Environment/Workload**, **Policies/Suppliers** — so you don't tunnel-vision on a single linear guess.
4. **Verify candidate causes with real evidence**: pull logs, sample 10–20 failed cases and confirm which Fishbone branches actually occurred before drilling deeper.
5. **Drill the top 1–3 verified causes using branching 5-Whys**: ask 'Why did that happen?' iteratively (sometimes 3 Whys, sometimes 6; branch when two causes combine) and test every link backward with 'Therefore…' to verify logical causality.
6. **NEVER stop at 'human error' or 'forgot to check'**: human error is always a symptom — ask 'Why was a manual memory check required with no validation, checklist or system sync?'.
7. **Define concrete Corrective & Preventive Actions (CAPA)**: prefer structural poka-yoke fixes (system validation, automation, single source of truth) over weak 'remind staff to be careful' memos; assign one owner, due date and a 30-day verification metric confirming the defect rate actually dropped.

## Pitfalls
- Stopping at 'Employee forgot to update the spreadsheet' and prescribing 're-train employee' as the sole fix.
- Treating 5-Whys as a strict single straight line when real operational failures have 2–3 interacting causes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
