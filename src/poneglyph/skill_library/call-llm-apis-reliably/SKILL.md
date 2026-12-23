---
name: call-llm-apis-reliably
description: "Use this when application code calls LLM APIs (hosted providers, chat-completions-compatible endpoints, local servers) in production. Covers timeouts and streaming, retries on 429/5xx with Retry-After, idempotency, token limits and truncation, finish reasons, cost control, fallbacks between models, and logging prompts safely."
metadata:
  version: "1.0.1"
  tags: "llm-api, retries, rate-limits, timeouts, streaming, token-limits, llm-ops"
  example-task: "Our summarization service calls an LLM API with no timeout, crashes on 429s, and silently returns cut-off summaries. Make the client robust."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Call llm apis reliably

## Decision table

| Situation | Do |
| --- | --- |
| 429 or 5xx/overloaded | exponential backoff with jitter, honor Retry-After, cap attempts |
| Long generations | stream responses and set both connect and overall timeouts |
| Output cut off | check finish/stop reason (length/max_tokens) and handle, do not treat as success |
| Inputs near context limit | count tokens before sending, chunk or summarize |

## Commands and code

```python
for attempt in range(5):
    try:
        r = client.chat.completions.create(model=M, messages=msgs, max_tokens=800, timeout=60)
        if r.choices[0].finish_reason == 'length': raise Truncated()
        break
    except RateLimitError as e:
        ra = e.response.headers.get('retry-after')  # seconds or an HTTP-date
        wait = float(ra) if ra and ra.isdigit() else 2 ** attempt
        time.sleep(wait + random.random())
else:
    raise RuntimeError('rate limited after 5 attempts')
```

## Pitfalls

- SDKs often retry internally (default 2 retries); stacking your own retries multiplies attempts.
- Temperature 0 is not fully deterministic; do not depend on exact output equality.
- Logging full prompts can store personal data and secrets; redact or sample.
- Rate limits are per tokens and per requests; batch small calls and track both.
