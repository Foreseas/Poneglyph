---
name: contain-prompt-injection-in-agents
description: "Design, build or review an LLM agent so that instructions hidden in web pages, emails, documents or tool output cannot exfiltrate data or trigger actions, why detectors fail under adaptive attacks, how to clean up unsafe tool use and how to test this."
metadata:
  version: "1.0.0"
  tags: "prompt-injection, llm-security, agents, exfiltration"
  example-task: "Our support copilot reads customer emails and web pages; design the boundaries and the test suite."
---

# Contain prompt injection in agents

Treat every retrieved page as untrusted. Injection tests fail intermittently in CI when the model changes, so test the architecture, not the prompt.
