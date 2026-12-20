---
name: handle-llm-refusals-in-pipelines
description: "use this when an automated pipeline calls a language model and some calls come back refused, empty or off-format for legitimate tasks such as authorised security review, medical or legal text: making refusals visible in logs, framing the task with context and authorisation consistently across all stages, and parsing safely. Not for prompt-injection defence."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "llm, refusals, prompt-framing, pipelines, logging, ai-agents"
  example-task: "A three-stage code-audit pipeline gets refusals in stage two only; find and fix the cause."
---
# Handle LLM refusals in pipelines

## When to use / not
- Use when legitimate requests fail because the model declines or answers off-format.
- Not for stopping malicious input (see contain-prompt-injection-in-agents) or JSON schema work (get-structured-output-from-llms).

## Steps
1. **Make refusals visible safely**: by default log redacted structured metadata (request ID, model, stage, finish reason/status, token counts and error category) rather than raw full prompts or user content; enable short-lived, access-controlled, PII/secret-redacted debug captures only when diagnosing a specific failure.
2. **Separate failure modes explicitly**: classify and count policy refusals, empty responses and schema/parse errors separately per stage — never let any of them pass silently as "no findings".
3. **Find the stage**: compare framing across stages. A common cause is that one stage has the context ("authorised review of our own code, defensive purpose") and another stage gets a bare, alarming instruction.
4. **Frame consistently**: every stage gets the same short context block: who asks, the legitimate purpose, scope limits, what output is expected. Prefer neutral, defensive wording ("identify weaknesses so they can be fixed") over offensive verbs.
5. **Check how the answer is parsed before changing the prompt**: a prompt change can break a parser that expects a fixed heading or format.
6. **Stop on policy refusals**: if the provider returns a genuine policy refusal, stop retrying that item, mark it as "refused" and escalate or change workflow — do not loop or try to bypass safety filters (reserve one retry only for transient empty or parse errors).
7. **Surface child-process errors**: when the model is reached through a CLI or wrapper, log its stderr and exit code; a bare non-zero exit hides the real reason.
8. **Re-measure** refusal rate per stage after each change.

## Pitfalls
- Hiding the real task with misleading framing violates provider policies; describe it honestly.
- Fixing only the visible stage leaves silent refusals elsewhere.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
