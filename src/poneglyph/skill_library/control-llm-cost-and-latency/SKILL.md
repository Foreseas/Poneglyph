---
name: control-llm-cost-and-latency
description: "Use this when an LLM feature is too slow or expensive. Covers measuring tokens per request, prompt caching (provider prefix caching), response caching, smaller models with routing, trimming context, streaming for perceived latency, batch APIs for offline work, and max token caps."
metadata:
  version: "1.0.1"
  tags: "llm-cost, latency, prompt-caching, model-routing, batch-api, tokens, llm-ops"
  example-task: "Our RAG assistant costs 4x the budget and p95 latency is 12s. Reduce both without hurting answer quality."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Control llm cost and latency

## Decision table

| Situation | Do |
| --- | --- |
| Same long system prompt or documents each call | put stable content first to benefit from provider prompt caching |
| Repeated identical questions | cache responses keyed on normalized input + model + prompt version, scoped per tenant and permissions |
| Easy vs hard requests | route to a small model first, escalate on low confidence |
| Offline jobs | provider batch APIs (often ~50% cheaper, hours latency) |

## Commands and code

```python
usage = r.usage  # log input, cached and output tokens per feature
metrics.observe('llm_input_tokens', usage.prompt_tokens, tags={'feature': 'rag'})
# order messages: [static system prompt][static docs][conversation][new question]
# cap: max_tokens sized to the answer format, not the model maximum
```

## Pitfalls

- Prompt caching only matches identical prefixes; putting timestamps or user ids at the top defeats it.
- Cutting context blindly lowers quality; measure with an eval set before and after.
- Output tokens are usually more expensive and slower than input tokens; ask for concise formats.
- Streaming improves time-to-first-token, not total cost.
