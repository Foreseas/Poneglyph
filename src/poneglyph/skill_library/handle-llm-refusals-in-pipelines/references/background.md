# Handle LLM refusals in pipelines: background

## Notes
Refusals in multi-stage pipelines often come from inconsistent context across stages, not from the task itself. Structured status and finish-reason logging distinguishes policy refusals from genuine empty results or parse errors without storing sensitive full prompts by default.

## Result format
A per-stage table (calls | refusals | empty | parse errors), the shared context block, the retry policy, and before/after refusal rates.

## Failure cases
- Task genuinely outside the provider's policy: stop and choose another approach.
- Logs contain secrets: redact before storing; never log raw credentials.
- Refusal rate unchanged: test the stage in isolation with a minimal prompt.

## Sources (checked 2026-12-17)
- Model providers' usage policies and system-prompt documentation (vendor docs, accessed 2026-12-17)
- OWASP Logging Cheat Sheet (cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)
