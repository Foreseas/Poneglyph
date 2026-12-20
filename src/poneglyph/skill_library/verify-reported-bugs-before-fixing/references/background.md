# Verify reported bugs before fixing: background

## Notes
Symptoms are reliable; diagnoses from reporters often are not. A short evidence table prevents fixes based on assumptions and documents what was actually checked.

## Result format
Evidence table (statement | status | evidence), reproduction steps, failing test, and the fix or the reason for no change.

## Failure cases
- Cannot reproduce: record environment differences and ask for logs.
- Partly confirmed: fix the confirmed part, open a follow-up for the rest.
- Production-only bug: add logging before guessing.

## Sources (checked 2026-12-17)
- Andreas Zeller, Why Programs Fail (debugging method), and the Debugging Book (debuggingbook.org)
- General operational and practitioner experience
