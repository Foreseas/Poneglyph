---
name: design-llm-tool-calling
description: "Use this when giving an LLM tools/functions (agents, assistants, MCP servers). Covers tool schema design, descriptions that steer selection, validating arguments, idempotent and confirmable side effects, error results the model can act on, limiting loops and permissions, and returning compact results."
metadata:
  version: "1.0.1"
  tags: "tool-calling, function-calling, llm-agents, mcp, tool-schemas, agent-design, llm"
  example-task: "Our agent has 40 tools with vague names; it calls the wrong ones, loops on errors and once deleted data it should not. Redesign the tools."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Design llm tool calling

## Decision table

| Situation | Do |
| --- | --- |
| Many overlapping tools | fewer, clearly separated tools with distinct verbs and descriptions stating when to use them |
| Arguments | strict JSON schema, enums, validate server side; never trust model-provided ids for authorization |
| Destructive or external actions | require explicit confirmation step or human approval |
| Errors | return structured, actionable messages (what was wrong, valid options), not stack traces |

## Commands and code

```json
{"name": "search_orders",
 "description": "Find a customer's orders by status or date range. Use before refund_order to get order ids.",
 "parameters": {"type": "object", "additionalProperties": false,
   "properties": {"status": {"type": ["string", "null"], "enum": ["open", "shipped", "refunded", null]},
                  "since": {"type": ["string", "null"], "format": "date"}},
   "required": ["status", "since"]}, "strict": true}
```

## Pitfalls

- Tool outputs re-enter the context; huge JSON results waste tokens and bury the answer. Summarize or paginate.
- Cap tool-call iterations per task to stop loops.
- Tool results containing untrusted text can carry prompt injection; keep privileges of the agent minimal.
- Run tools with the end user's permissions, not a superuser service account.
