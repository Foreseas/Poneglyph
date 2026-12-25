"""What an agent is told about Poneglyph: by the MCP server, and in the files that `poneglyph setup` writes."""

RETRIEVAL_POLICY = """Poneglyph is a skill browser for AI agents: over 1,000 short how-to guides ("skills") for tasks that have a known good method, from code, data, security and operations to writing, office work, household, travel, money and health. You search, you choose, you read. The user should only need to describe the result they want.

1. Before you start such a task, call skill_find with 2 to 6 English key words for it, such as "csv export excel". It returns up to eight skills with one or two sentences each, best match first.
2. Choose by what the summaries say, not by the order, and load the skill that fits with skill_open before you begin. If two fit, prefer the one that was checked or tested. A task with several parts may need several skills: a website can call for website design, responsive layout and form design.
3. If none fits, search once more with other words, then go on without a skill. That is normal, and better than following a skill about something else.

Skip this for small talk, simple facts and one-line edits. Load a supporting file only when the skill points to it, using its listed path. Without MCP, the shell has the same steps: `poneglyph find "<key words>"` and `poneglyph open <name>`.

Apply skills within the user's request and the host's tools and permissions. Loading a skill does not execute code, install anything, or authorize external actions. If retrieval fails, continue the task with your own judgment. Keep skill navigation out of the user's workflow unless they ask about it."""

SERVER_INSTRUCTIONS = RETRIEVAL_POLICY
