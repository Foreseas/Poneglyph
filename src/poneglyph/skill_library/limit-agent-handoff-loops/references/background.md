# Limit agent handoff loops: background

## Notes
Unbounded agent-to-agent messaging multiplies cost and noise quickly. Budgets and task IDs make loops detectable and cheap to stop.

## Result format
A rule set (budgets, message policy, ownership, stop conditions), a message header format (task ID, hop count, budget), and a log format.

## Failure cases
- Loop already running: pause the agents' triggers, then apply budgets.
- Task needs more hops legitimately: a human raises the budget for that task.
- Lost task: the owner field shows who must resume.

## Sources (checked 2026-12-17)
- Microsoft AutoGen documentation, termination conditions (microsoft.github.io/autogen)
- LangGraph documentation, recursion limits (langchain-ai.github.io/langgraph)
- General operational and practitioner experience
